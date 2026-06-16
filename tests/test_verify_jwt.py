from app.core.security import create_access_token
from app.core.security import verify_token

token = create_access_token(
    {"sub": "123"}
)

payload = verify_token(token)

print(payload)