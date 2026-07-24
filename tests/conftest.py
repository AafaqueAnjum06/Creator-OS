import base64
import hashlib
import os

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

from app.api.dependencies import get_current_user, get_db, require_admin
from app.main import app
from app.models.base import Base
from app.models.creator_experiment import (
    CreatorExperiment,
)
from app.models.creator_intelligence_summary import (
    CreatorIntelligenceSummary,
)
from app.models.creator_memory import CreatorMemory
from app.models.creator_profile import CreatorProfile
from app.models.creator_profile_intelligence import (
    CreatorProfileIntelligence,
)
from app.models.creator_recommendation import (
    CreatorRecommendation,
)
from app.models.evidence_record import (
    EvidenceCompletenessLog,
    EvidenceRecord,
)
from app.models.feature_store_record import (
    FeatureLineageRecord,
    FeatureStoreRecord,
)
from app.models.knowledge_graph_edge import (
    KnowledgeGraphEdge,
)
from app.models.pipeline_execution import (
    PipelineExecution,
)
from app.models.prediction_record import PredictionRecord
from app.models.user import User
from app.models.video_transcript_intelligence import (
    VideoTranscriptIntelligence,
)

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
