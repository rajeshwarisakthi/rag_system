from retrieval import retrieve_chunks
from llm import generate_answer


def main():

    print("=" * 40)
    print("       LOCAL RAG SYSTEM")
    print("=" * 40)

    while True:

        question = input("\nAsk a question: ")

        if question.lower() in ["exit", "quit"]:
            print("Exiting RAG application...")
            break

        if not question.strip():
            print("Please enter a question.")
            continue

        print("\nSearching relevant documents...")

        retrieved_chunks = retrieve_chunks(question)

        if not retrieved_chunks:
            print("No documents found in the database.")
            continue

        print("\nRetrieved chunks:")
        for row in retrieved_chunks:
            print("\nContent:", row[1])
            print("Distance:", round(float(row[4]), 4))


        answer = generate_answer(
            question,
            retrieved_chunks
        )

        print("\nAnswer:")
        print(answer)


if __name__ == "__main__":
    main()
