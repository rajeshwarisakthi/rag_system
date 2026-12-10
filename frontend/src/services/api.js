// --------------------------------------------------
// API CONFIGURATION
// --------------------------------------------------

// Use local backend services during development.
// Use the VPS backend when running the production build.
const API_PROTOCOL = "http:";
const API_HOST = import.meta.env.VITE_API_HOST || "127.0.0.1";

// Read service ports from frontend environment variables.
const AUTH_PORT = import.meta.env.VITE_AUTH_SERVICE_PORT || 8004;
const DOC_PROCESSOR_PORT = import.meta.env.VITE_DOC_PROCESSOR_PORT || 8001;
const RAG_SEARCH_PORT = import.meta.env.VITE_RAG_SEARCH_PORT || 8002;
const CHAT_PORT = import.meta.env.VITE_CHAT_SERVICE_PORT || 8003;

// Construct service URLs.
const AUTH_API_URL = `${API_PROTOCOL}//${API_HOST}:${AUTH_PORT}`;
const DOC_PROCESSOR_API_URL = `${API_PROTOCOL}//${API_HOST}:${DOC_PROCESSOR_PORT}`;
const RAG_API_URL = `${API_PROTOCOL}//${API_HOST}:${RAG_SEARCH_PORT}`;
const CHAT_API_URL = `${API_PROTOCOL}//${API_HOST}:${CHAT_PORT}`;


// Register a new user
export async function registerUser(username, email, password) {
    const response = await fetch(`${AUTH_API_URL}/auth/register`, {
        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            username,
            email,
            password
        })
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : JSON.stringify(data.detail || data)
        );
    }

    return data;
}


// Login an existing user
export async function loginUser(email, password) {
    const response = await fetch(`${AUTH_API_URL}/auth/login`, {
        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            email,
            password
        })
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : JSON.stringify(data.detail || data)
        );
    }

    return data;
}


// Verify JWT token and get current user
export async function getCurrentUser(token) {
    const response = await fetch(`${AUTH_API_URL}/auth/me`, {
        method: "GET",

        headers: {
            "Authorization": `Bearer ${token}`
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Authentication failed");
    }

    return data;
}


export async function uploadDocument(file, token, collectionId) {

  const formData = new FormData();

  // Attach the selected PDF
  formData.append("file", file);
  formData.append("collection_id", collectionId);

  // Send PDF to Document Processor
  const response = await fetch(
    `${DOC_PROCESSOR_API_URL}/documents/upload`,
    {
      method: "POST",

      headers: {
        Authorization: `Bearer ${token}`
      },

      body: formData
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || data)
    );
  }

  return data;
}


// Send a question to the Chat Service
export async function sendChatMessage(question, token, collectionId, provider = 'ollama', topK = 3) {

    const response = await fetch(
        `${CHAT_API_URL}/chat`,
        {
            method: "POST",

            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },

            body: JSON.stringify({
                question: question,
                top_k: topK,
                collection_id: collectionId,
                provider: provider
            })
        }
    );

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : JSON.stringify(data.detail || data)
        );
    }

    return data;
}

// Get previously uploaded documents for the logged-in user
export async function getUserDocuments(token) {

    const response = await fetch(
        `${DOC_PROCESSOR_API_URL}/documents`,
        {
            method: "GET",
            headers: {
                "Authorization": `Bearer ${token}`
            }
        }
    );

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : JSON.stringify(data.detail || data)
        );
    }

    return data;
}



// Get collections belonging to the logged-in user
export async function getCollections(token) {
    const response = await fetch(`${RAG_API_URL}/collections`, {
        headers: { Authorization: `Bearer ${token}` }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Unable to load collections.");
    }

    return data;
}

// Create a new knowledge collection
export async function createCollection(name, token) {
    const response = await fetch(`${RAG_API_URL}/collections`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ name })
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Unable to create collection.");
    }

    return data;
}


export async function getIngestionJobStatus(jobId, token) {
  const response = await fetch(
    `${RAG_API_URL}/ingestion/jobs/${jobId}`,
    {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Unable to get ingestion status')
  }

  return data
}

// Get all ingestion jobs belonging to the logged-in user
export async function getIngestionJobs(token) {

    const response = await fetch(
        `${RAG_API_URL}/ingestion/jobs`,
        {
            method: "GET",
            headers: {
                Authorization: `Bearer ${token}`
            }
        }
    );

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : JSON.stringify(data.detail || data)
        );
    }

    return data;
}


// Retry a failed ingestion job
export async function retryIngestionJob(jobId, token) {
    const response = await fetch(
        `${RAG_API_URL}/ingestion/jobs/${jobId}/retry`,
        {
            method: "POST",
            headers: {
                Authorization: `Bearer ${token}`
            }
        }
    );

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : JSON.stringify(data.detail || data)
        );
    }

    return data;
}