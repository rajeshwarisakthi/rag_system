from pwdlib import PasswordHash


# Create password hashing object
password_hash = PasswordHash.recommended()


# --------------------------------------------------
# STEP 1: HASH PASSWORD
# --------------------------------------------------

def hash_password(plain_password: str) -> str:

    hashed_password = password_hash.hash(plain_password)

    return hashed_password


# --------------------------------------------------
# STEP 2: VERIFY PASSWORD
# --------------------------------------------------

def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    return password_hash.verify(
        plain_password,
        hashed_password
    )
