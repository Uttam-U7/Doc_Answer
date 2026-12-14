"use client";

import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { UploadCloud, FileText } from "lucide-react";

const API_URL = process.env.NEXT_PUBLIC_API_URL;
const ADMIN_KEY_CHANGE_EVENT = "admin-api-key-change";

function subscribeToAdminKey(onStoreChange: () => void) {
  window.addEventListener("storage", onStoreChange);
  window.addEventListener(ADMIN_KEY_CHANGE_EVENT, onStoreChange);

  return () => {
    window.removeEventListener("storage", onStoreChange);
    window.removeEventListener(ADMIN_KEY_CHANGE_EVENT, onStoreChange);
  };
}

function getAdminKeySnapshot() {
  return sessionStorage.getItem("admin_api_key") || "";
}

function getServerAdminKeySnapshot() {
  return "";
}

function updateAdminKey(apiKey: string) {
  if (apiKey) {
    sessionStorage.setItem("admin_api_key", apiKey);
  } else {
    sessionStorage.removeItem("admin_api_key");
  }

  window.dispatchEvent(new Event(ADMIN_KEY_CHANGE_EVENT));
}

interface Document {
  document_id: string;
  filename: string;
  file_size: number;
  status: string;
  created_at: string;
}

export default function AdminDashboard() {
  const [apiKey, setApiKey] = useState("");
  const savedApiKey = useSyncExternalStore(
    subscribeToAdminKey,
    getAdminKeySnapshot,
    getServerAdminKeySnapshot,
  );
  const authenticated = Boolean(savedApiKey);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [documentsLoaded, setDocumentsLoaded] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [processingId, setProcessingId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const apiRequest = useCallback(
    async (endpoint: string, options: RequestInit = {}) => {
      const response = await fetch(`${API_URL}${endpoint}`, {
        ...options,
        headers: {
          ...options.headers,
          "X-Admin-Key": savedApiKey || apiKey,
        },
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.detail || "Something went wrong");
      }

      return data;
    },
    [apiKey, savedApiKey],
  );

  const fetchDocuments = useCallback(
    () => apiRequest("/documents/"),
    [apiRequest],
  );

  const loadDocuments = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      setDocuments(await fetchDocuments());
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load documents"
      );
    } finally {
      setLoading(false);
      setDocumentsLoaded(true);
    }
  }, [fetchDocuments]);

  useEffect(() => {
    if (!authenticated) {
      return;
    }

    let active = true;
    fetchDocuments()
      .then((data) => {
        if (active) {
          setDocuments(data);
          setDocumentsLoaded(true);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setError(
            err instanceof Error ? err.message : "Unable to load documents"
          );
          setDocumentsLoaded(true);
        }
      });

    return () => {
      active = false;
    };
  }, [authenticated, fetchDocuments]);

  async function login() {
    try {
      setError("");
      setLoading(true);

      // Verify the API key by requesting the document list.
      const response = await fetch(`${API_URL}/documents/`, {
        headers: {
          "X-Admin-Key": apiKey,
        },
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.detail || "Invalid admin key");
      }

      updateAdminKey(apiKey);
      setDocuments(data);
      setDocumentsLoaded(true);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Authentication failed"
      );
    } finally {
      setLoading(false);
    }
  }

  function logout() {
    updateAdminKey("");
    setApiKey("");
    setDocuments([]);
    setDocumentsLoaded(false);
  }

  async function uploadDocument() {
    if (!selectedFile) {
      setError("Please select a PDF file");
      return;
    }

    if (selectedFile.type !== "application/pdf") {
      setError("Only PDF files are allowed");
      return;
    }

    try {
      setUploading(true);
      setError("");
      setMessage("");

      const formData = new FormData();
      formData.append("file", selectedFile);

      await apiRequest("/documents/upload", {
        method: "POST",
        body: formData,
      });

      setMessage("PDF uploaded successfully");
      setSelectedFile(null);

      await loadDocuments();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Upload failed"
      );
    } finally {
      setUploading(false);
    }
  }

  async function processDocument(documentId: string) {
    try {
      setProcessingId(documentId);
      setError("");
      setMessage("");

      const data = await apiRequest(
        `/documents/${documentId}/process`,
        { method: "POST" }
      );

      setMessage(
        `Processing complete. Generated ${data.total_chunks} chunks.`
      );

      await loadDocuments();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Processing failed"
      );
    } finally {
      setProcessingId(null);
    }
  }

  async function deleteDocument(documentId: string) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this document?"
    );

    if (!confirmed) return;

    try {
      setDeletingId(documentId);
      setError("");
      setMessage("");

      await apiRequest(`/documents/${documentId}`, {
        method: "DELETE",
      });

      setMessage("Document deleted successfully");

      await loadDocuments();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Deletion failed"
      );
    } finally {
      setDeletingId(null);
    }
  }
  if (!authenticated) {
    return (
      <main className="min-h-screen bg-slate-950 flex items-center justify-center p-6">
        <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-8">
          <h1 className="text-2xl font-bold text-white">
            Resort Admin
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Enter your administrator API key to continue.
          </p>

          <input
            type="password"
            placeholder="Admin API key"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            className="mt-6 w-full rounded-lg border border-slate-700 bg-slate-950 p-3 text-white outline-none"
          />

          {error && (
            <p className="mt-3 text-sm text-red-400">{error}</p>
          )}

          <button
            onClick={login}
            disabled={loading || !apiKey.trim()}
            className="mt-5 w-full rounded-lg bg-blue-600 p-3 font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
          >
            {loading ? "Verifying..." : "Login"}
          </button>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-slate-950 p-6 text-white md:p-10">
      <div className="mx-auto max-w-6xl">

        {/* Header */}
        <header className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold">
              Resort Knowledge Dashboard
            </h1>

            <p className="mt-2 text-slate-400">
              Manage the documents used by your AI chatbot.
            </p>
          </div>

          <button
            onClick={logout}
            className="rounded-lg border border-slate-700 px-4 py-2 hover:bg-slate-800"
          >
            Logout
          </button>
        </header>

        {/* Messages */}
        {message && (
          <div className="mt-6 rounded-lg bg-green-900/30 p-3 text-green-300">
            {message}
          </div>
        )}

        {error && (
          <div className="mt-6 rounded-lg bg-red-900/30 p-3 text-red-300">
            {error}
          </div>
        )}

        {/* Upload Section */}
        <section className="mt-10 rounded-2xl border border-white bg-slate-900 p-6">
          <h2 className="text-xl font-semibold">
            Upload Knowledge PDF
          </h2>

          <p className="mt-2 text-sm text-slate-400">
            Upload resort information, room details, policies and facilities.
          </p>

            <label className="mt-6 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-white/60 bg-white/5 px-6 py-10 text-center transition hover:border-white hover:bg-white/10">

            <UploadCloud size={36} className="text-white" />

                <span className="mt-3 font-medium text-white">
                    Choose a PDF file
                </span>

                <span className="mt-1 text-sm text-slate-400">
                    Click to browse your files (Maximum 10 MB)
                </span>

                <input
                    type="file"
                    accept=".pdf,application/pdf"
                    onChange={(e) =>
                        setSelectedFile(e.target.files?.[0] || null)
                    }
                    className="hidden"
                />
            </label>

            {selectedFile && (
                <div className="mt-4 flex items-center gap-3 rounded-lg border border-white/30 bg-white/5 p-3">

                    <FileText size={24} className="text-white" />

                    <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-white">
                            {selectedFile.name}
                        </p>

                        <p className="text-xs text-slate-400">
                            {(selectedFile.size / 1024).toFixed(1)} KB
                        </p>
                    </div>
                </div>
            )}

          <button
            onClick={uploadDocument}
            disabled={uploading || !selectedFile}
            className="mt-5 rounded-lg bg-blue-600 px-6 py-3 font-semibold hover:bg-blue-500 disabled:opacity-50"
          >
            {uploading ? "Uploading..." : "Upload PDF"}
          </button>
        </section>

        {/* Documents Section */}
        <section className="mt-10">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold">
              Uploaded Documents
            </h2>

            <button
              onClick={loadDocuments}
              className="rounded-lg border border-slate-700 px-4 py-2 hover:bg-slate-800"
            >
              Refresh
            </button>
          </div>

          {loading || (authenticated && !documentsLoaded) ? (
            <p className="mt-6 text-slate-400">
              Loading documents...
            </p>
          ) : documents.length === 0 ? (
            <p className="mt-6 text-slate-400">
              No documents uploaded yet.
            </p>
          ) : (
            <div className="mt-5 space-y-4">
              {documents.map((document) => (
                <div
                  key={document.document_id}
                  className="flex flex-col justify-between gap-5 rounded-xl border border-slate-800 bg-slate-900 p-5 md:flex-row md:items-center"
                >
                  <div>
                    <h3 className="font-semibold">
                      {document.filename}
                    </h3>

                    <p className="mt-1 text-sm text-slate-400">
                      {(document.file_size / 1024).toFixed(1)} KB
                    </p>

                    <span
                      className={`mt-3 inline-block rounded-full px-3 py-1 text-xs font-semibold ${
                        document.status === "READY"
                          ? "bg-green-900/50 text-green-300"
                          : "bg-yellow-900/50 text-yellow-300"
                      }`}
                    >
                      {document.status}
                    </span>
                  </div>

                  <div className="flex flex-wrap gap-3">
                    {document.status !== "READY" && (
                      <button
                        onClick={() =>
                          processDocument(document.document_id)
                        }
                        disabled={processingId === document.document_id}
                        className="rounded-lg bg-blue-600 px-4 py-2 text-sm hover:bg-blue-500 disabled:opacity-50"
                      >
                        {processingId === document.document_id
                          ? "Processing..."
                          : "Process PDF"}
                      </button>
                    )}

                    <button
                      onClick={() =>
                        deleteDocument(document.document_id)
                      }
                      disabled={deletingId === document.document_id}
                      className="rounded-lg bg-red-600 px-4 py-2 text-sm hover:bg-red-500 disabled:opacity-50"
                    >
                      {deletingId === document.document_id
                        ? "Deleting..."
                        : "Delete"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}