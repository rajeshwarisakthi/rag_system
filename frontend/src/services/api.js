const AUTH_API_URL = "http://localhost:8004";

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
    "http://localhost:8001/documents/upload",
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
export async function sendChatMessage(question, token, collectionId, topK = 3) {

    const response = await fetch(
        "http://localhost:8003/chat",
        {
            method: "POST",

            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },

            body: JSON.stringify({
                question: question,
                top_k: topK,
                collection_id: collectionId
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
        "http://localhost:8001/documents",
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


const RAG_API_URL = "http://localhost:8002";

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
    `http://localhost:8002/ingestion/jobs/${jobId}`,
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
