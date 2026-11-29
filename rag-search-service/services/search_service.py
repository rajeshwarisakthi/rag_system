from database import get_connection
from embeddings import generate_embedding
from pgvector import Vector


def search_documents(question, user_id, collection_id, top_k=3):

    # Step 1: Generate embedding for the user question
    print("Generate embedding for the question:", question.strip())

    question_embedding = generate_embedding(question)

    # Step 2: Connect to PostgreSQL
    with get_connection() as conn:

        # Verify collection ownership.
        collection = conn.execute(
            """
            SELECT collection_id
            FROM knowledge_collections
            WHERE collection_id = %s AND user_id = %s
            """,
            (collection_id, user_id)
        ).fetchone()

        if not collection:
            raise ValueError("Collection not found or access denied.")

        # Search only the selected collection belonging to this user.
        print("Searching collection:", collection_id)

        results = conn.execute(
            """
            SELECT
                id,
                content,
                source,
                chunk_index,
                page_number,
                lesson_title,
                embedding <=> %s AS distance
            FROM documents
            WHERE user_id = %s
              AND collection_id = %s
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (
                Vector(question_embedding),
                user_id,
                collection_id,
                Vector(question_embedding),
                top_k
            )
        ).fetchall()

    # Step 4: Convert database results into dictionaries
    retrieved_chunks = []

    for row in results:
        retrieved_chunks.append({
            "id": row[0],
            "content": row[1],
            "source": row[2],
            "chunk_index": row[3],
            "page_number": row[4],
            "lesson_title": row[5],
            "distance": float(row[6])
        })

    print("Return retrieved chunks:", retrieved_chunks)

    # Step 5: Return relevant chunks
    return retrieved_chunks