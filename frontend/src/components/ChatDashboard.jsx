import { useState, useEffect, useMemo, useCallback } from 'react'
import './ChatDashboard.css'

import {
  uploadDocument,
  sendChatMessage,
  getUserDocuments,
  getCollections,
  createCollection,
  getIngestionJobStatus,
  getIngestionJobs,
  retryIngestionJob
} from '../services/api'

function ChatDashboard({ user, onLogout }) {

  // --------------------------------
  // STATE MANAGEMENT
  // --------------------------------

  const [selectedFile, setSelectedFile] = useState(null)
  const [question, setQuestion] = useState('')
  const [selectedProvider, setSelectedProvider] = useState('ollama')

  const [collections, setCollections] = useState([])
  const [selectedCollectionId, setSelectedCollectionId] = useState('')

  const [creatingCollection, setCreatingCollection] = useState(false)

  const [uploading, setUploading] = useState(false)
  const [uploadMessage, setUploadMessage] = useState('')
  // Track the ingestion status of uploaded documents
  const [ingestionStatuses, setIngestionStatuses] = useState([])

  const [uploadedDocuments, setUploadedDocuments] = useState([])
  const [loadingDocuments, setLoadingDocuments] = useState(true)
  const [documentsError, setDocumentsError] = useState('')

  const [sending, setSending] = useState(false)
  const [chatError, setChatError] = useState('')
  const [chatResult, setChatResult] = useState(null)

  // --------------------------------
  // HELPER: NORMALIZE COLLECTION ID
  // --------------------------------

  function normalizeId(id) {
    return String(id || '').trim().toLowerCase()
  }

  // --------------------------------
  // CURRENTLY SELECTED COLLECTION
  // --------------------------------

  const selectedCollection = useMemo(() => {
    return collections.find(
      collection =>
        normalizeId(collection.collection_id) ===
        normalizeId(selectedCollectionId)
    )
  }, [collections, selectedCollectionId])

  // --------------------------------
  // FILTER DOCUMENTS BY COLLECTION
  // --------------------------------

  const filteredDocuments = useMemo(() => {
    if (!selectedCollectionId) {
      return []
    }

    return uploadedDocuments.filter(document => {
      return (
        normalizeId(document.collection_id) ===
        normalizeId(selectedCollectionId)
      )
    })
  }, [uploadedDocuments, selectedCollectionId])

  // --------------------------------
  // REFRESH DOCUMENT LIST
  // --------------------------------

  const refreshDocuments = useCallback(async () => {

    const token = sessionStorage.getItem('access_token')

    if (!token) {
      throw new Error('Please log in again.')
    }

    const result = await getUserDocuments(token)

    if (!Array.isArray(result.documents)) {
      throw new Error('Invalid document list received from the server.')
    }

    setUploadedDocuments(result.documents)

    return result.documents

  }, [])

  // --------------------------------
  // LOAD DASHBOARD DATA
  // --------------------------------

  useEffect(() => {

    let active = true

    async function loadDashboardData() {

      const token = sessionStorage.getItem('access_token')

      if (!token) {
        if (active) {
          setDocumentsError('Please log in again.')
          setLoadingDocuments(false)
        }
        return
      }

      try {

        setLoadingDocuments(true)
        setDocumentsError('')

        const [
  documentsResult,
  collectionsResult,
  ingestionResult
] = await Promise.all([
  getUserDocuments(token),
  getCollections(token),
  getIngestionJobs(token)
])

        if (!active) return

        if (!Array.isArray(documentsResult.documents)) {
          throw new Error('Invalid document list received.')
        }

        const availableCollections =
          collectionsResult.collections || []

        setUploadedDocuments(documentsResult.documents)
        setCollections(availableCollections)
        setIngestionStatuses(ingestionResult.jobs || [])

        if (availableCollections.length > 0) {

          setSelectedCollectionId(
            availableCollections[0].collection_id
          )

        }

      } catch (error) {

        if (active) {
          setDocumentsError(error.message)
        }

      } finally {

        if (active) {
          setLoadingDocuments(false)
        }

      }
    }

    loadDashboardData()

    return () => {
      active = false
    }

  }, [])

  // --------------------------------
  // CREATE KNOWLEDGE COLLECTION
  // --------------------------------

async function handleCreateCollection(name) {

  const token = sessionStorage.getItem('access_token')

  if (!token) {
    alert('Please log in again.')
    return
  }

  try {

    setCreatingCollection(true)

    const result = await createCollection(
      name.trim(),
      token
    )

    // Extract the newly created collection
    const createdCollection = result.collection

    if (!createdCollection || !createdCollection.collection_id || !createdCollection.name) {
      console.error('Unexpected collection creation response:', result)
      throw new Error('Collection was created, but its details were not returned correctly.')
    }

    const refreshed = await getCollections(token)

    const updatedCollections =
      refreshed.collections || []

    setCollections(updatedCollections)

    setSelectedCollectionId(createdCollection.collection_id)

    setChatResult(null)
    setChatError('')
    setUploadMessage('')

    alert(
      `Collection "${createdCollection.name}" created successfully.`
    )

  } catch (error) {

    console.error('Collection creation error:', error)

    alert(
      `Could not create collection: ${error.message}`
    )

  } finally {

    setCreatingCollection(false)

  }
}

  // --------------------------------
  // SELECT PDF FILE
  // --------------------------------

  function handleFileChange(event) {

    const file = event.target.files[0]

    if (!file) return

    if (file.type !== 'application/pdf') {

      alert('Please select a PDF file.')

      event.target.value = ''

      return
    }

    setSelectedFile(file)
    setUploadMessage('')

  }

  // --------------------------------
  // UPLOAD PDF AND TRACK INGESTION
  // --------------------------------

  async function handleUpload() {
    if (!selectedFile) {
      setUploadMessage('Please select a PDF first.')
      return
    }

    if (!selectedCollectionId) {
      setUploadMessage('Please select a knowledge collection first.')
      return
    }

    const token = sessionStorage.getItem('access_token')

    if (!token) {
      setUploadMessage('Your session has expired. Please log in again.')
      return
    }

    const file = selectedFile
    const collectionIdAtUpload = selectedCollectionId
    const temporaryId = `upload-${Date.now()}-${Math.random()}`
    let trackedJobId = temporaryId

    try {
      setUploading(true)
      setUploadMessage('')

      // Show the upload step immediately.
      setIngestionStatuses(previous => [
        {
          job_id: temporaryId,
          filename: file.name,
          collection_id: collectionIdAtUpload,
          status: 'receiving',
          last_completed_page: 0,
          total_pages: 0,
          total_chunks: 0
        },
        ...previous
      ])

      // Upload the PDF to the Document Processor.
      const result = await uploadDocument(
        file,
        token,
        collectionIdAtUpload
      )

      if (!result.job_id) {
        throw new Error(
          'The upload response does not contain job_id. Update the Document Processor response to return the RAG ingestion job ID.'
        )
      }

      const jobId = result.job_id
      trackedJobId = jobId

      // Replace the temporary ID with the real ingestion job ID.
      setIngestionStatuses(previous =>
        previous.map(item =>
          item.job_id === temporaryId
            ? {
                ...item,
                job_id: jobId,
                status: result.status || 'queued',
                total_pages: result.total_pages || 0
              }
            : item
        )
      )

      setSelectedFile(null)
      setUploadMessage(
        `${file.name} uploaded. Tracking document processing...`
      )

      // Allow the user to select another PDF while this job processes.
      setUploading(false)

      // Poll the RAG service every two seconds.
      let finalJobStatus = null

      for (let attempt = 0; attempt < 180; attempt++) {
        const jobStatus = await getIngestionJobStatus(jobId, token)
        finalJobStatus = jobStatus

        setIngestionStatuses(previous =>
          previous.map(item =>
            item.job_id === jobId
              ? {
                  ...item,
                  status: jobStatus.status,
                  total_pages: jobStatus.total_pages ?? item.total_pages,
                  last_completed_page:
                    jobStatus.last_completed_page || 0,
                  total_chunks: jobStatus.total_chunks || 0,
                  error_message: jobStatus.error_message || ''
                }
              : item
          )
        )

        if (
          jobStatus.status === 'completed' ||
          jobStatus.status === 'failed'
        ) {
          break
        }

        if (attempt < 179) {
          await new Promise(resolve => setTimeout(resolve, 2000))
        }
      }

      await refreshDocuments()

      if (finalJobStatus?.status === 'completed') {
        setUploadMessage(
          `${file.name} has been successfully processed and embedded.`
        )
      } else if (finalJobStatus?.status === 'failed') {
        setUploadMessage(
          `${file.name} ingestion failed: ${
            finalJobStatus.error_message || 'Unknown error'
          }`
        )
      } else {
        setUploadMessage(
          `${file.name} is still processing. Its progress remains visible in the selected knowledge collection.`
        )
      }
    } catch (error) {
      // Mark only this upload as failed.
      setIngestionStatuses(previous =>
        previous.map(item =>
          item.job_id === trackedJobId
            ? {
                ...item,
                status: 'failed',
                error_message: error.message
              }
            : item
        )
      )

      setUploadMessage(`Upload failed: ${error.message}`)
    } finally {
      setUploading(false)
    }
  }

  // --------------------------------
  // RETRY A FAILED INGESTION JOB
  // --------------------------------

  async function handleRetry(jobId) {
    const token = sessionStorage.getItem('access_token')

    if (!token) {
      setUploadMessage('Your session has expired. Please log in again.')
      return
    }

    try {
      setIngestionStatuses(previous =>
        previous.map(item =>
          item.job_id === jobId
            ? { ...item, retrying: true }
            : item
        )
      )

      await retryIngestionJob(jobId, token)

      setIngestionStatuses(previous =>
        previous.map(item =>
          item.job_id === jobId
            ? {
                ...item,
                status: 'queued',
                error_message: '',
                retrying: false
              }
            : item
        )
      )

      // Track the retried job until it completes or fails again.
      let finalStatus = null

      for (let attempt = 0; attempt < 180; attempt++) {
        await new Promise(resolve => setTimeout(resolve, 2000))

        const jobStatus = await getIngestionJobStatus(jobId, token)
        finalStatus = jobStatus

        setIngestionStatuses(previous =>
          previous.map(item =>
            item.job_id === jobId
              ? {
                  ...item,
                  status: jobStatus.status,
                  total_pages: jobStatus.total_pages ?? item.total_pages,
                  last_completed_page:
                    jobStatus.last_completed_page ?? item.last_completed_page,
                  total_chunks: jobStatus.total_chunks ?? item.total_chunks,
                  error_message: jobStatus.error_message || '',
                  retrying: false
                }
              : item
          )
        )

        if (
          jobStatus.status === 'completed' ||
          jobStatus.status === 'failed'
        ) {
          break
        }
      }

      if (finalStatus?.status === 'completed') {
        await refreshDocuments()
      }

    } catch (error) {
      setIngestionStatuses(previous =>
        previous.map(item =>
          item.job_id === jobId
            ? {
                ...item,
                retrying: false,
                error_message: error.message
              }
            : item
        )
      )
    }
  }

  // --------------------------------
  // SEND CHAT QUESTION
  // --------------------------------

  async function handleSendMessage(event) {

    event.preventDefault()

    if (!question.trim()) {
      return
    }

    if (!selectedCollectionId) {

      setChatError(
        'Please select a knowledge collection first.'
      )

      return
    }

    const token = sessionStorage.getItem('access_token')

    if (!token) {

      setChatError(
        'Your session has expired. Please log in again.'
      )

      return
    }

    try {

      setSending(true)
      setChatError('')
      setChatResult(null)

      const result = await sendChatMessage(
        question.trim(),
        token,
        selectedCollectionId,
        selectedProvider
      )

      setChatResult(result)
      setQuestion('')

    } catch (error) {

      setChatError(error.message)

    } finally {

      setSending(false)

    }
  }

  // --------------------------------
  // START NEW CHAT
  // --------------------------------

  function handleNewChat() {

    setQuestion('')
    setChatResult(null)
    setChatError('')
    setUploadMessage('')

  }

  // --------------------------------
  // INGESTION STATUS DISPLAY HELPERS
  // --------------------------------

  function getIngestionStage(status) {
    const stages = {
      receiving: 0,
      queued: 1,
      processing: 2,
      completed: 3
    }

    return stages[status] ?? -1
  }

  function getIngestionLabel(status) {
    const labels = {
      receiving: 'Uploading',
      queued: 'Processing',
      processing: 'Embedding',
      completed: 'Completed',
      failed: 'Failed'
    }

    return labels[status] || 'Waiting'
  }

  function getIngestionProgress(item) {
    if (item.status === 'completed') return 100
    if (item.status === 'failed') return 100
    if (item.status === 'receiving') return 10
    if (item.status === 'queued') return 25

    if (item.status === 'processing') {
      const totalPages = Number(item.total_pages) || 0
      const completedPages = Number(item.last_completed_page) || 0

      if (totalPages > 0) {
        return Math.min(
          95,
          35 + (completedPages / totalPages) * 60
        )
      }

      return 35
    }

    return 5
  }

  // --------------------------------
  // UI
  // --------------------------------

  return (

    <div className="dashboard">

      {/* SIDEBAR */}

      <aside className="sidebar">

        <div className="sidebar-brand">

          <span className="sidebar-logo">✦</span>

          Local RAG Assistant

        </div>

        {/* NEW CHAT */}

        <button
          className="new-chat-button"
          onClick={handleNewChat}
        >
          + New Chat
        </button>

        {/* KNOWLEDGE COLLECTIONS */}

        <div className="sidebar-section">

          <h3>KNOWLEDGE COLLECTIONS</h3>

          <select
            value={selectedCollectionId}
            onChange={event => {

              setSelectedCollectionId(event.target.value)

              setChatResult(null)
              setChatError('')
              setUploadMessage('')
              setSelectedFile(null)

            }}
            disabled={collections.length === 0}
            style={{
              width: '100%',
              padding: '10px',
              marginBottom: '10px',
              borderRadius: '8px'
            }}
          >

            <option value="">
              Select a collection
            </option>

            {collections.map(collection => (

              <option
                key={collection.collection_id}
                value={collection.collection_id}
              >
                {collection.name}
              </option>

            ))}

          </select>

<button
  className="new-chat-button"
  onClick={() => {
    const name = window.prompt('Enter a name for your new collection:')

    if (name === null) {
      return
    }

    if (!name.trim()) {
      alert('Collection name cannot be empty.')
      return
    }

    handleCreateCollection(name)
  }}
  disabled={creatingCollection}
>
  {creatingCollection
    ? 'Creating...'
    : '+ New Collection'}
</button>

        </div>

        {/* DOCUMENT LIST */}

        <div className="sidebar-section">

          <h3>DOCUMENT STATUS</h3>

          {/* INGESTION STATUS FOR THE SELECTED KNOWLEDGE COLLECTION */}
          {ingestionStatuses
            .filter(item =>
              normalizeId(item.collection_id) ===
              normalizeId(selectedCollectionId)
            )
            .map(item => {
              const activeStage = getIngestionStage(item.status)
              const progress = getIngestionProgress(item)
              const stages = [
                'Uploading',
                'Processing',
                'Embedding',
                'Completed'
              ]

              return (
                <div className="ingestion-item" key={item.job_id}>
                  <div className="ingestion-file-heading">
                    <span>📄</span>
                    <strong>{item.filename}</strong>
                  </div>

                  {item.status === 'failed' ? (
  <>
    <div className="ingestion-status-footer">
      <span className="status-failed">Failed</span>

      <button
        type="button"
        onClick={() => handleRetry(item.job_id)}
        disabled={item.retrying}
        style={{
          padding: '6px 12px',
          borderRadius: '6px',
          cursor: item.retrying ? 'not-allowed' : 'pointer'
        }}
      >
        {item.retrying ? 'Reloading...' : '↻ Reload'}
      </button>
    </div>

    {item.error_message && (
      <p className="ingestion-error">
        {item.error_message}
      </p>
    )}

    {item.total_pages > 0 && (
      <p className="ingestion-chunks">
        Pages: {item.last_completed_page || 0}/{item.total_pages}
        {' · '}
        Chunks: {item.total_chunks || 0}
      </p>
    )}
  </>
) : (
                    <>
                      <div className="ingestion-steps">
                        {stages.map((stage, index) => {
                          const isActive = index <= activeStage

                          return (
                            <div
                              className={`ingestion-step ${
                                isActive ? 'step-active' : ''
                              }`}
                              key={stage}
                            >
                              <span className="step-circle">
                                {index < activeStage
                                  ? '✓'
                                  : index + 1}
                              </span>
                              <span>{stage}</span>
                            </div>
                          )
                        })}
                      </div>

                      <div className="ingestion-progress-track">
                        <div
                          className="ingestion-progress-fill"
                          style={{ width: `${progress}%` }}
                        />
                      </div>

                      <div className="ingestion-status-footer">
                        <span className="status-normal">
                          {getIngestionLabel(item.status)}
                        </span>
                        <span>{Math.round(progress)}%</span>
                      </div>

                      {item.total_pages > 0 && (
                        <p className="ingestion-chunks">
                          Pages: {item.last_completed_page || 0}/
                          {item.total_pages}
                          {' · '}
                          Chunks: {item.total_chunks || 0}
                        </p>
                      )}
                    </>
                  )}
                </div>
              )
            })}

        

        </div>

        {/* USER INFORMATION */}

        <div className="sidebar-user">

          <div className="user-avatar">

            {user.username.charAt(0).toUpperCase()}

          </div>

          <div className="user-details">

            <strong>{user.username}</strong>

            <span>{user.email}</span>

          </div>

          <button
            className="logout-button"
            onClick={onLogout}
            title="Logout"
          >
            ↪
          </button>

        </div>

      </aside>

      {/* MAIN CHAT AREA */}

      <main className="chat-main">

        {/* HEADER */}

        <header className="chat-header">

          <div>

            <h2>Document Assistant</h2>

            <p>
              Ask questions about your uploaded PDFs
            </p>

            {selectedCollection && (

              <p className="selected-knowledge">

                <strong>Selected Knowledge:</strong>{' '}

                {selectedCollection.name}

              </p>

            )}

          </div>

        </header>

        {/* CHAT CONTENT */}

        <section className="chat-content">

          {/* WELCOME AND UPLOAD SECTION */}

          <div className="welcome-section">

            <div className="welcome-icon">✦</div>

            <h1>
              What would you like to learn today?
            </h1>

            <p>
              Upload your study material and ask questions.
              Your AI assistant will find answers from your documents.
            </p>

            {/* PDF UPLOAD */}

            <label className="upload-box">

              <span className="upload-icon">↑</span>

              <strong>Upload your PDF</strong>

              <span>
                Select a PDF document from your computer
              </span>

              <input
                type="file"
                accept=".pdf,application/pdf"
                onChange={handleFileChange}
                hidden
                disabled={uploading}
              />

            </label>

            {/* SELECTED FILE */}

            {selectedFile && (

              <>

                <div className="selected-file">
                  Selected: {selectedFile.name}
                </div>

                <button
                  className="upload-submit-button"
                  onClick={handleUpload}
                  disabled={uploading}
                >
                  {uploading
                    ? 'Processing...'
                    : 'Upload PDF'}
                </button>

              </>

            )}

            {uploadMessage && (

              <p className="upload-message">
                {uploadMessage}
              </p>

            )}

          </div>

          {/* CHAT ERROR */}

          {chatError && (

            <div className="chat-error">
              {chatError}
            </div>

          )}

          {/* CHAT ANSWER */}

          {chatResult && (

            <div className="chat-answer">

              <h2>Answer</h2>

              {/* ANSWER METADATA */}

              <div className="answer-metadata">

                <p>
                  <strong>Lesson Title:</strong>{' '}

                  {Array.isArray(chatResult.lesson_title)
                    ? chatResult.lesson_title.join(', ')
                    : chatResult.lesson_title || 'Not available'}
                </p>

                <p>
                  <strong>Page Number:</strong>{' '}

                  {Array.isArray(chatResult.page_number)
                    ? chatResult.page_number.join(', ')
                    : chatResult.page_number ?? 'Not available'}
                </p>

                <p>
                  <strong>Source:</strong>{' '}

                  {Array.isArray(chatResult.source)
                    ? chatResult.source.join(', ')
                    : chatResult.source || 'Not available'}
                </p>

              </div>

              {/* SHORT ANSWER */}

              <div className="short-answer">

                <h3>Short Answer</h3>

                <p>{chatResult.short_answer}</p>

              </div>

              {/* LONG ANSWER */}

              <div className="long-answer">

                <h3>Long Answer</h3>

                <p>{chatResult.long_answer}</p>

              </div>

              {/* RETRIEVED SOURCES */}

              {chatResult.sources?.length > 0 && (

                <div className="answer-sources">

                  <h3>Retrieved Sources</h3>

                  {chatResult.sources.map((source, index) => (

                    <div
                      className="source-item"
                      key={index}
                    >

                      <p>
                        <strong>Source:</strong>{' '}
                        {source.source || 'Not available'}
                      </p>

                      <p>
                        <strong>Lesson:</strong>{' '}
                        {source.lesson_title || 'Not available'}
                      </p>

                      <p>
                        <strong>Page:</strong>{' '}
                        {source.page_number ?? 'Not available'}
                      </p>

                    </div>

                  ))}

                </div>

              )}

            </div>

          )}

        </section>

        {/* QUESTION INPUT */}

        <footer className="chat-input-area">

          <form
            className="chat-input-box"
            onSubmit={handleSendMessage}
          >

            <textarea
              placeholder="Ask a question about your document..."
              value={question}
              onChange={event =>
                setQuestion(event.target.value)
              }
              rows={2}
            />

            <div className="chat-input-controls">

              <select
                className="model-selector"
                value={selectedProvider}
                onChange={event => setSelectedProvider(event.target.value)}
                disabled={sending}
                aria-label="Select AI model"
              >
                <option value="ollama">Ollama</option>
                <option value="openai">OpenAI (GPT)</option>
                <option value="gemini">Google Gemini</option>
              </select>

              <button
                type="submit"
                disabled={!question.trim() || sending}
                aria-label="Send message"
              >
                {sending ? '...' : '↑'}
              </button>

            </div>

          </form>

          {sending && (

            <p className="input-note">
              Searching your document and generating an answer...
            </p>

          )}

          {!sending && (

            <p className="input-note">
              AI-generated answers should be checked against the source document.
            </p>

          )}

        </footer>

      </main>

    </div>

  )

}

export default ChatDashboard
