import os
import logging
from pathlib import Path

import jwt
from dotenv import load_dotenv

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


logger = logging.getLogger("chat-service")


ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")


JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")


if not JWT_SECRET_KEY:
    logger.critical("JWT secret key configuration is missing")
    raise RuntimeError("JWT_SECRET_KEY is missing from .env")


security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    if credentials is None:
        logger.warning("Authentication failed | Reason: Missing credentials")

        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please provide an access token."
        )

    if credentials.scheme.lower() != "bearer":
        logger.warning("Authentication failed | Reason: Invalid authentication scheme")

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

        logger.debug("Authentication successful | User ID: %s", user_id)

        return {
            "user_id": user_id,
            "token": token
        }

    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):

        logger.warning("Authentication failed | Reason: Invalid or expired token")

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token."
        )
