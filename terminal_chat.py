
import requests
from pathlib import Path
from getpass import getpass


# --------------------------------------------------
# API URLS
# --------------------------------------------------

AUTH_URL = "http://localhost:8004/auth"
CHAT_URL = "http://localhost:8003/chat"
UPLOAD_URL = "http://localhost:8001/documents/upload"


# --------------------------------------------------
# ERROR HANDLING
# --------------------------------------------------

def handle_api_error(error):

    response = getattr(error, "response", None)

    if response is not None:
        try:
            print("Error:", response.json().get("detail", response.text))
        except ValueError:
            print("Error:", response.text)
    else:
        print("Connection error:", error)


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

def register_user():

    print("\n========== USER REGISTRATION ==========")

    username = input("Enter username: ").strip()
    email = input("Enter email: ").strip()
    password = getpass("Enter password: ")

    if not username or not email or not password:
        print("All fields are required.")
        return

    try:

        response = requests.post(
            f"{AUTH_URL}/register",
            json={
                "username": username,
                "email": email,
                "password": password
            },
            timeout=30
        )

        response.raise_for_status()

        result = response.json()

        print("\nRegistration successful!")
        print("User ID:", result.get("id"))
        print("Username:", result.get("username"))
        print("Email:", result.get("email"))
        print("\nPlease login to continue.")

    except requests.RequestException as error:
        handle_api_error(error)


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

def login_user():

    print("\n========== USER LOGIN ==========")

    email = input("Enter email: ").strip()
    password = getpass("Enter password: ")

    if not email or not password:
        print("Email and password are required.")
        return None

    try:

        response = requests.post(
            f"{AUTH_URL}/login",
            json={
                "email": email,
                "password": password
            },
            timeout=30
        )

        response.raise_for_status()

        result = response.json()

        access_token = result["access_token"]

        print("\nLogin successful!")
        print("Welcome:", result["user"]["username"])
        print("User ID:", result["user"]["id"])
        print("Access token received successfully.")

        return access_token

    except requests.RequestException as error:
        handle_api_error(error)
        return None

    except (KeyError, ValueError):
        print("Invalid login response from Auth Service.")
        return None


# --------------------------------------------------
# UPLOAD PDF
# --------------------------------------------------

def upload_document(token):

    file_path = input("\nEnter PDF file path: ").strip()

    if not file_path:
        print("Please enter a file path.")
        return

    try:

        with open(file_path, "rb") as pdf_file:

            response = requests.post(
                UPLOAD_URL,
                files={
                    "file": (
                        Path(file_path).name,
                        pdf_file,
                        "application/pdf"
                    )
                },
                headers={
                    "Authorization": f"Bearer {token}"
                },
                timeout=600
            )

        response.raise_for_status()

        print("\nDocument uploaded successfully!")
        print(response.json())

    except FileNotFoundError:
        print("File not found. Check the PDF path.")

    except requests.RequestException as error:
        handle_api_error(error)


# --------------------------------------------------
# ASK QUESTION
# --------------------------------------------------

def ask_question(token):

    question = input("\nYou: ").strip()

    if not question:
        print("Please enter a question.")
        return

    try:

        response = requests.post(
            CHAT_URL,
            json={
                "question": question,
                "top_k": 3
            },
            headers={
                "Authorization": f"Bearer {token}"
            },
            timeout=180
        )

        response.raise_for_status()

        result = response.json()

        print("\n========== RAG ANSWER ==========")

        print("\nLesson Title:")
        print(result.get("lesson_title"))

        print("\nPage Number:")
        print(result.get("page_number"))

        print("\nSource:")
        print(result.get("source"))

        print("\nShort Answer:")
        print(result.get("short_answer"))

        print("\nLong Answer:")
        print(result.get("long_answer"))

        print("\nRetrieved Sources:")

        for source in result.get("sources", []):

            print(
                f"Source: {source.get('source')} | "
                f"Page: {source.get('page_number')} | "
                f"Lesson: {source.get('lesson_title')} | "
                f"Chunk: {source.get('chunk_index')}"
            )

        print("\n================================")

    except requests.RequestException as error:
        handle_api_error(error)


# --------------------------------------------------
# MAIN
# --------------------------------------------------


def main():

    access_token = None

    print("\n===== LOCAL RAG CHATBOT =====")

    # ------------------------------------------
    # STAGE 1: USER AUTHENTICATION
    # ------------------------------------------

    while access_token is None:

        print("\n========== AUTHENTICATION ==========")
        print("1. Register")
        print("2. Login")
        print("3. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == "1":

            register_user()

            print("\nPlease login with your registered account.")
            access_token = login_user()

        elif choice == "2":

            access_token = login_user()

        elif choice == "3":

            print("Exiting chatbot.")
            return

        else:

            print("Invalid option. Please select 1, 2 or 3.")

    # ------------------------------------------
    # STAGE 2: CHATBOT OPERATIONS
    # ------------------------------------------

    print("\n========== WELCOME TO LOCAL RAG ==========")

    while True:

        print("\n1. Upload PDF")
        print("2. Ask Question")
        print("3. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == "1":

            upload_document(access_token)

        elif choice == "2":

            ask_question(access_token)

        elif choice == "3":

            access_token = None
            print("Exiting chatbot.")
            break

        else:

            print("Invalid option. Please select 1, 2 or 3.")




if __name__ == "__main__":
    main()
