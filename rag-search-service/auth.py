import os
import logging
from pathlib import Path

import jwt
from dotenv import load_dotenv

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


logger = logging.getLogger("rag-search")


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")


if not JWT_SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY is missing from .env")


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    if credentials is None:
        logger.warning("Authentication failed | Missing credentials")

        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please provide an access token."
        )

    if credentials.scheme.lower() != "bearer":
        logger.warning("Authentication failed | Invalid authentication scheme")

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication scheme."
        )

    token = credentials.credentials

    try:

        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM]
        )

        user_id = int(payload["sub"])

        if user_id <= 0:
            raise ValueError("Invalid user ID")

        return user_id

    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):

        logger.warning("Authentication failed | Invalid or expired token")

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token."
        )