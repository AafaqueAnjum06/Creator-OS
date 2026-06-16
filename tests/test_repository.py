from app.db.session import SessionLocal
from app.repositories.user_repository import UserRepository

db = SessionLocal()

user = UserRepository.get_by_email(
    db,
    "test@example.com"
)

print(user)