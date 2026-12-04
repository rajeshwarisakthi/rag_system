from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field

from services.auth_service import register_user, login_user
from utils.jwt_handler import verify_access_token
import logging

logger = logging.getLogger("auth-service")

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

security = HTTPBearer()


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class RegisterRequest(BaseModel):

    username: str = Field(min_length=3, max_length=100)

    email: EmailStr

    password: str = Field(min_length=8)


class LoginRequest(BaseModel):

    email: EmailStr

    password: str


# --------------------------------------------------
# REGISTER API
# --------------------------------------------------

@router.post("/register")

def register(request: RegisterRequest):

    try:

        result = register_user(
            username=request.username,
            email=str(request.email),
            password=request.password
        )

        return {
            "message": "Registration successful",
            "user": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


# --------------------------------------------------
# LOGIN API
# --------------------------------------------------

@router.post("/login")

def login(request: LoginRequest):

    try:

        result = login_user(
            email=str(request.email),
            password=request.password
        )

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=401,
            detail=str(error)
        )


# --------------------------------------------------
# GET CURRENT USER API
# --------------------------------------------------

@router.get("/me")

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    token = credentials.credentials

    try:

        payload = verify_access_token(token)

        return {
            "user_id": int(payload["sub"]),
            "email": payload["email"]
        }

    except Exception:

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token"
        )
