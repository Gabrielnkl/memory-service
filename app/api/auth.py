"""Bearer-token authentication for REST callers."""
import hmac

from fastapi import HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings

bearer = HTTPBearer(auto_error=False)


def _configured_tokens() -> list[tuple[str, str]]:
    """Parse API_KEYS as comma-separated user_id:token pairs."""
    pairs = []
    for entry in get_settings().api_keys.split(","):
        if not entry.strip():
            continue
        user_id, separator, token = entry.strip().partition(":")
        if not separator or not user_id.strip() or not token:
            raise RuntimeError("API_KEYS entries must use user_id:token format")
        pairs.append((user_id.strip(), token))
    return pairs


def authenticated_user(
    credentials: HTTPAuthorizationCredentials | None = Security(bearer),
) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required")
    for user_id, token in _configured_tokens():
        if hmac.compare_digest(credentials.credentials, token):
            return user_id
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid bearer token")
