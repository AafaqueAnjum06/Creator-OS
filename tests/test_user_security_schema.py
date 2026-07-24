from app.schemas.user import CurrentUser
from app.repositories.user_repository import UserRepository
from app.utils.encryption import encrypt_token


def test_current_user_does_not_expose_refresh_token(db):
    user = UserRepository.create(
        db,
        google_id="schema_test_001",
        email="schema_test@example.com",
        name="Schema Test",
    )
    UserRepository.update_refresh_token(
        db, user, "ya29.a0AfH6SMC6SecretToken"
    )
    db.commit()

    schema = CurrentUser.model_validate(user)

    assert schema.id == user.id
    assert schema.email == "schema_test@example.com"
    assert not hasattr(schema, "google_refresh_token")


def test_user_schema_contains_safe_fields_only(db):
    user = UserRepository.create(
        db,
        google_id="schema_test_002",
        email="schema_test2@example.com",
        name="Schema Test 2",
    )
    db.commit()

    schema = CurrentUser.model_validate(user)

    assert hasattr(schema, "id")
    assert hasattr(schema, "email")
    assert hasattr(schema, "name")
    assert hasattr(schema, "picture")
    assert hasattr(schema, "created_at")
    assert hasattr(schema, "updated_at")
    assert not hasattr(schema, "google_refresh_token")
    assert not hasattr(schema, "google_id")


def test_existing_auth_flow_still_works(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "id" in data["data"]
    assert "email" in data["data"]
    assert "name" in data["data"]


def test_user_id_available_to_existing_routes(client, sample_user):
    response = client.get("/api/v1/dashboard/overview")

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
