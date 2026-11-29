import uuid

from database import get_connection


def get_user_collections(user_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT collection_id, name, created_at
            FROM knowledge_collections
            WHERE user_id = %s
            ORDER BY name
            """,
            (user_id,)
        ).fetchall()

    return [
        {
            "collection_id": str(row[0]),
            "name": row[1],
            "created_at": row[2].isoformat()
        }
        for row in rows
    ]


def create_user_collection(name, user_id):
    name = name.strip()

    if not name:
        raise ValueError("Collection name cannot be empty.")

    collection_id = uuid.uuid4()

    with get_connection() as conn:
        row = conn.execute(
            """
            INSERT INTO knowledge_collections
                (collection_id, name, user_id)
            VALUES (%s, %s, %s)
            ON CONFLICT DO NOTHING
            RETURNING collection_id, name, created_at
            """,
            (collection_id, name, user_id)
        ).fetchone()

    if not row:
        raise ValueError(
            "A collection with this name already exists."
        )

    return {
        "collection_id": str(row[0]),
        "name": row[1],
        "created_at": row[2].isoformat()
    }
