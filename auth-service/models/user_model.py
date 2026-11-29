from database import get_connection


# --------------------------------------------------
# STEP 1: FIND USER BY EMAIL
# --------------------------------------------------

def get_user_by_email(email: str):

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

            return user


# --------------------------------------------------
# STEP 2: CREATE NEW USER
# --------------------------------------------------

def create_user(username: str, email: str, password_hash: str):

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

            return user
