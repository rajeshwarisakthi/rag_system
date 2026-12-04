import logging

from database import get_connection


logger = logging.getLogger("auth-service")


# --------------------------------------------------
# STEP 1: FIND USER BY EMAIL
# --------------------------------------------------

def get_user_by_email(email: str):

    logger.info("Starting user lookup in PostgreSQL")

    try:

        with get_connection() as conn:

            with conn.cursor() as cur:

                cur.execute(
                    """
                    SELECT id, username, email, password_hash, is_active
                    FROM app_users
                    WHERE email = %s
                    """,
                    (email,)
                )

                user = cur.fetchone()

                if user:
                    logger.info("User lookup completed: matching record found")
                else:
                    logger.info("User lookup completed: no matching record")

                return user

    except Exception:

        logger.exception("Database error during user lookup")

        raise


# --------------------------------------------------
# STEP 2: CREATE NEW USER
# --------------------------------------------------

def create_user(username: str, email: str, password_hash: str):

    logger.info("Starting new user insertion into PostgreSQL")

    try:

        with get_connection() as conn:

            with conn.cursor() as cur:

                cur.execute(
                    """
                    INSERT INTO app_users (username, email, password_hash)
                    VALUES (%s, %s, %s)
                    RETURNING id, username, email, is_active
                    """,
                    (username, email, password_hash)
                )

                user = cur.fetchone()

                logger.info("New user inserted successfully into PostgreSQL")

                return user

    except Exception:

        logger.exception("Database error during user creation")

        raise