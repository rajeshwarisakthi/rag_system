
import logging
import uuid

from database import get_connection


logger = logging.getLogger("rag-search")


def get_user_collections(user_id):
    logger.info("Retrieving knowledge collections")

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

    collections = [
        {
            "collection_id": str(row[0]),
            "name": row[1],
            "created_at": row[2].isoformat()
        }
        for row in rows
    ]

    logger.info(
        "Knowledge collections retrieved | Total: %d",
        len(collections)
    )

    return collections


def create_user_collection(name, user_id):
    name = name.strip()

    if not name:
        logger.warning("Collection creation rejected | Empty name")
        raise ValueError("Collection name cannot be empty.")

    collection_id = uuid.uuid4()

    logger.info("Creating knowledge collection")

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
        logger.warning(
            "Collection creation rejected | Duplicate collection name"
        )

        raise ValueError(
            "A collection with this name already exists."
        )

    logger.info(
        "Knowledge collection created | Collection ID: %s",
        row[0]
    )

    return {
        "collection_id": str(row[0]),
        "name": row[1],
        "created_at": row[2].isoformat()
    }
