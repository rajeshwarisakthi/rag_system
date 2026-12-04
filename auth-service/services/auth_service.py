import logging

from models.user_model import (
    create_user,
    get_user_by_email
)

from utils.password import (
    hash_password,
    verify_password
)

from utils.jwt_handler import create_access_token


logger = logging.getLogger("auth-service")


# --------------------------------------------------
# STEP 1: USER REGISTRATION
# --------------------------------------------------

def register_user(username: str, email: str, password: str):

    logger.info("Starting user registration")

    try:

        # Check whether email already exists
        existing_user = get_user_by_email(email)

        if existing_user:
            logger.warning("Registration rejected: email already registered")
            raise ValueError("Email already registered")

        # Hash the original password
        hashed_password = hash_password(password)

        logger.info("Password hashing completed")

        # Save user in PostgreSQL
        new_user = create_user(
            username,
            email,
            hashed_password
        )

        logger.info("New user saved successfully in PostgreSQL")

        return {
            "id": new_user[0],
            "username": new_user[1],
            "email": new_user[2],
            "is_active": new_user[3]
        }

    except ValueError:
        raise

    except Exception:
        logger.exception("Unexpected error during user registration")
        raise


# --------------------------------------------------
# STEP 2: USER LOGIN
# --------------------------------------------------

def login_user(email: str, password: str):

    logger.info("Starting user login")

    try:

        # Find user using email
        user = get_user_by_email(email)

        if not user:
            logger.warning("Login rejected: user account not found")
            raise ValueError("Invalid email or password")

        # Extract user information
        user_id = user[0]
        username = user[1]
        user_email = user[2]
        stored_password_hash = user[3]
        is_active = user[4]

        # Check whether account is active
        if not is_active:
            logger.warning("Login rejected: user account is inactive")
            raise ValueError("User account is inactive")

        # Verify entered password against stored hash
        if not verify_password(password, stored_password_hash):
            logger.warning("Login rejected: password verification failed")
            raise ValueError("Invalid email or password")

        logger.info("Password verification successful")

        # Generate JWT access token
        token = create_access_token({
            "sub": str(user_id),
            "email": user_email
        })

        logger.info("JWT access token generated successfully")

        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user_id,
                "username": username,
                "email": user_email
            }
        }

    except ValueError:
        raise

    except Exception:
        logger.exception("Unexpected error during user login")
        raise