import os
import jwt

from dataclasses import dataclass
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


load_dotenv()

REGION = os.environ["COGNITO_REGION"]
POOL_ID = os.environ["COGNITO_USER_POOL_ID"]
CLIENT_ID = os.environ["COGNITO_CLIENT_ID"]

ISSUER = (
    f"https://cognito-idp.{REGION}.amazonaws.com/{POOL_ID}"
)

jwks_client = jwt.PyJWKClient(
    f"{ISSUER}/.well-known/jwks.json",
    timeout=5
)

bearer = HTTPBearer(auto_error=False)

DEPARTMENTS = {
    "hr",
    "it",
    "operations",
    "support",
    "engineering"
}


@dataclass
class Employee:

    user_id: str
    department: str

    @property
    def owner_id(self):
        return f"{self.user_id}:{self.department}"


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer)
):

    if credentials is None:
        raise HTTPException(401, "Authentication required")

    token = credentials.credentials

    try:

        signing_key = jwks_client.get_signing_key_from_jwt(token)

        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=ISSUER,
            options={
                "verify_aud": False,
                "require": [
                    "exp", "iss", "sub",
                    "token_use", "client_id"
                ]
            }
        )

        if claims["token_use"] != "access":
            raise jwt.InvalidTokenError()

        if claims["client_id"] != CLIENT_ID:
            raise jwt.InvalidTokenError()

    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")

    groups = claims.get("cognito:groups", [])

    departments = DEPARTMENTS.intersection(groups)

    if len(departments) != 1:
        raise HTTPException(403, "Invalid department permissions")

    return Employee(
        user_id=claims["sub"],
        department=next(iter(departments))
    )