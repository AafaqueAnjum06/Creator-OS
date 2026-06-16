from app.services.google_token_service import GoogleTokenService

refresh_token = "1//0gSNZGDAUSXGECgYIARAAGBASNwF-L9IrzJGXYN_wNLPU1M5iEzuzhyE3igXEM9ELyDUC9uvmUiL5Axf3HeFmdwJtFWVWRnPd5b4"

print("Refresh token length:", len(refresh_token))

access_token = GoogleTokenService.refresh_access_token(
    refresh_token
)

print("Access token length:", len(access_token))
print(access_token)