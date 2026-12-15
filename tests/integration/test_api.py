import os
import time

from pathlib import Path
from types import SimpleNamespace

import jwt
import pytest

from cryptography.hazmat.primitives.asymmetric import rsa
from dotenv import load_dotenv
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def api():

    load_dotenv(ROOT / ".env")

    from backend.main import app

    client = TestClient(app)

    yield client

    client.close()


@pytest.fixture(scope="module")
def signing_key():

    return rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )


@pytest.fixture
def make_token(monkeypatch, signing_key, api):

    region = os.environ["COGNITO_REGION"]
    pool = os.environ["COGNITO_USER_POOL_ID"]
    client_id = os.environ["COGNITO_CLIENT_ID"]

    monkeypatch.setattr(
        jwt.PyJWKClient,
        "get_signing_key_from_jwt",
        lambda self, token: SimpleNamespace(
            key=signing_key.public_key()
        )
    )

    def create(overrides=None, remove=(), key=None):

        now = int(time.time())

        claims = {
            "sub": "00000000-0000-4000-8000-000000000001",
            "iss": (
                f"https://cognito-idp.{region}"
                f".amazonaws.com/{pool}"
            ),
            "client_id": client_id,
            "token_use": "access",
            "iat": now - 5,
            "exp": now + 300,
            "cognito:groups": ["engineering"],
            "username": "synthetic-test-user"
        }

        claims.update(overrides or {})

        for name in remove:
            claims.pop(name, None)

        return jwt.encode(
            claims,
            key or signing_key,
            algorithm="RS256",
            headers={"kid": "local-test-key"}
        )

    return create


def bearer(token):

    return {
        "Authorization": f"Bearer {token}"
    }


# TEST 1-2: Valid JWT tokens

@pytest.mark.parametrize(
    "department",
    ["engineering", "hr"]
)
def test_valid_token_me(api, make_token, department):

    token = make_token({
        "cognito:groups": [department]
    })

    response = api.get(
        "/me",
        headers=bearer(token)
    )

    assert response.status_code == 200, response.text

    assert response.json()["department"] == department


# TEST 3-5: Missing authentication

@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", "/me", None),
        ("GET", "/conversations", None),
        (
            "POST",
            "/chat",
            {"question": "What is our refund policy?"}
        )
    ]
)
def test_missing_token_rejected(api, method, path, body):

    response = api.request(
        method,
        path,
        json=body
    )

    assert response.status_code in (401, 403), response.text


# TEST 6: Malformed JWT token

def test_malformed_token_rejected(api, make_token):

    response = api.get(
        "/me",
        headers=bearer("not-a-jwt")
    )

    assert response.status_code in (401, 403), response.text


# TEST 7-16: Invalid JWT claims

@pytest.mark.parametrize(
    "overrides,remove",
    [
        ({"exp": 1}, ()),
        ({"iss": "https://invalid.example.test"}, ()),
        ({"client_id": "wrong-client"}, ()),
        ({"token_use": "id"}, ()),
        ({"cognito:groups": []}, ()),
        ({"cognito:groups": ["unknown"]}, ()),
        ({"cognito:groups": ["engineering", "hr"]}, ()),
        ({}, ("cognito:groups",)),
        ({}, ("sub",)),
        ({}, ("exp",))
    ]
)
def test_invalid_claims_rejected(
    api,
    make_token,
    overrides,
    remove
):

    token = make_token(overrides, remove)

    response = api.get(
        "/me",
        headers=bearer(token)
    )

    assert response.status_code in (401, 403), response.text


# TEST 17: Invalid JWT signature

def test_invalid_signature_rejected(api, make_token):

    other_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    token = make_token(key=other_key)

    response = api.get(
        "/me",
        headers=bearer(token)
    )

    assert response.status_code in (401, 403), response.text