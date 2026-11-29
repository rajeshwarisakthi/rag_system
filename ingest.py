from pathlib import Path
from database import get_connection
from embeddings import generate_embedding
from pgvector import Vector
from pypdf import PdfReader


DOCUMENT_PATH = Path("documents/chem_basics.pdf")
CHUNK_SIZE = 40
CHUNK_OVERLAP = 8


def read_document():
    reader = PdfReader(DOCUMENT_PATH)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)

def split_into_chunks(text):
    words = text.split()
    chunks = []
    step = CHUNK_SIZE - CHUNK_OVERLAP
    for start in range(0, len(words), step):
        end = start + CHUNK_SIZE
        chunk_words = words[start:end]
        chunk = " ".join(chunk_words)
        if chunk:
            chunks.append(chunk)
        if end >= len(words):
            break

    return chunks


def store_chunks(chunks):
    source = str(DOCUMENT_PATH)
    with get_connection() as conn:
        for index, chunk in enumerate(chunks):
            print(f"Processing chunk {index + 1}")
            embedding = generate_embedding(chunk)
            print("Embedding dimensions:", len(embedding))
            conn.execute(
                """
                INSERT INTO documents
                (content, embedding, source, chunk_index)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (source, chunk_index)
                DO UPDATE SET
                    content = EXCLUDED.content,
                    embedding = EXCLUDED.embedding
                """,
                (
                    chunk,
                    Vector(embedding),
                    source,
                    index
                )
            )

    print("All chunks stored successfully!")


def main():
    print("Reading document...")
    text = read_document()
    print("Splitting document into chunks...")
    chunks = split_into_chunks(text)
    print("Total chunks:", len(chunks))
    for index, chunk in enumerate(chunks):
        print(f"\nChunk {index + 1}:")
        print(chunk)
    print("\nGenerating embeddings and storing in PostgreSQL...")

    store_chunks(chunks)


if __name__ == "__main__":
    main()