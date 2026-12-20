import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.api import auth


class SettingsStub:
    api_keys = "alice:alice-secret,bob:bob-secret"


def test_authentication_returns_user_for_matching_token(monkeypatch):
    monkeypatch.setattr(auth, "get_settings", lambda: SettingsStub())
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="bob-secret")

    assert auth.authenticated_user(credentials) == "bob"


@pytest.mark.parametrize("credentials", [None, HTTPAuthorizationCredentials(scheme="Bearer", credentials="bad")])
def test_authentication_rejects_missing_or_invalid_token(monkeypatch, credentials):
    monkeypatch.setattr(auth, "get_settings", lambda: SettingsStub())

    with pytest.raises(HTTPException) as error:
        auth.authenticated_user(credentials)

    assert error.value.status_code == 401
