import os
import hashlib
import base64

# Set required env vars for testing BEFORE importing app modules
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
os.environ.setdefault("SESSION_SECRET_KEY", "test-session-secret-key-for-testing")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("GOOGLE_CLIENT_ID", "test-client-id")
os.environ.setdefault("GOOGLE_CLIENT_SECRET", "test-client-secret")
os.environ.setdefault("FRONTEND_URL", "http://localhost:3000")
os.environ.setdefault("BACKEND_URL", "http://localhost:8000")
os.environ.setdefault("TESTING", "1")
# Set a valid Fernet key for tests
_test_fernet_key = base64.urlsafe_b64encode(
    hashlib.sha256(b"test-fernet-key-for-testing").digest()
).decode()
os.environ.setdefault("GOOGLE_TOKEN_ENCRYPTION_KEY", _test_fernet_key)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.api.dependencies import get_db, get_current_user, require_admin
from app.models.base import Base
from app.models.user import User
from app.models.creator_memory import CreatorMemory  # noqa: F401 - register table
from app.models.creator_profile import CreatorProfile  # noqa: F401 - register table
from app.models.creator_profile_intelligence import CreatorProfileIntelligence  # noqa: F401 - register table
from app.models.creator_intelligence_summary import CreatorIntelligenceSummary  # noqa: F401 - register table
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence  # noqa: F401 - register table
from app.models.creator_experiment import CreatorExperiment  # noqa: F401 - register table
from app.models.creator_recommendation import CreatorRecommendation  # noqa: F401 - register table
from app.models.feature_store_record import FeatureStoreRecord, FeatureLineageRecord  # noqa: F401 - register table
from app.models.prediction_record import PredictionRecord  # noqa: F401 - register table
from app.models.evidence_record import EvidenceRecord, EvidenceCompletenessLog  # noqa: F401 - register table
from app.models.pipeline_execution import PipelineExecution  # noqa: F401 - register table
from app.models.knowledge_graph_edge import KnowledgeGraphEdge  # noqa: F401 - register table

# Determine test database URL, fallback to in-memory SQLite
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")


@pytest.fixture(scope="session")
def engine():
    if TEST_DATABASE_URL.startswith("sqlite"):
        engine = create_engine(
            TEST_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        # PostgreSQL or other database settings
        engine = create_engine(
            TEST_DATABASE_URL,
            pool_pre_ping=True
        )
    
    # Create all tables for testing
    Base.metadata.create_all(bind=engine)
    
    yield engine
    
    # Clean up tables
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="session")
def SessionTesting(engine):
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db(SessionTesting):
    # Establish a connection and begin a transaction, then roll it back at the end of the test.
    # This keeps test cases completely isolated and doesn't write to disk.
    connection = SessionTesting.kw["bind"].connect()
    transaction = connection.begin()
    session = SessionTesting(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def sample_user(db):
    """Create a sample user in the test database."""
    user = User(
        google_id="test_google_123",
        email="test@example.com",
        name="Test User",
        picture=None,
        google_refresh_token=None,
    )
    db.add(user)
    db.flush()
    db.refresh(user)
    return user


@pytest.fixture
def auth_headers(sample_user):
    """Generate authorization headers for the sample user."""
    from app.core.security import create_access_token

    token = create_access_token({"sub": str(sample_user.id)})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client(db, sample_user):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    def override_get_current_user():
        return sample_user

    def override_require_admin():
        return sample_user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    app.dependency_overrides[require_admin] = override_require_admin

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(require_admin, None)


@pytest.fixture
def client_no_auth(db):
    """Client without authenticated user override."""
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)
