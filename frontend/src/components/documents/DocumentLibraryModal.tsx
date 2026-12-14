import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  FileText,
  FileUp,
  Loader2,
  Trash2,
  X,
} from 'lucide-react'
import type { DocumentInfo } from '../../types/api'

type DocumentLibraryModalProps = {
  open: boolean
  documents: DocumentInfo[]
  uploading: boolean
  deletingFilename: string | null
  statusMessage: string | null
  errorMessage: string | null
  onClose: () => void
  onUploadFiles: (files: File[]) => void
  onDeleteDocument: (filename: string) => void
}

export default function DocumentLibraryModal({
  open,
  documents,
  uploading,
  deletingFilename,
  statusMessage,
  errorMessage,
  onClose,
  onUploadFiles,
  onDeleteDocument,
}: DocumentLibraryModalProps) {
  const [dragActive, setDragActive] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const closeBtnRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!open) return
    closeBtnRef.current?.focus({ preventScroll: true })

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        onClose()
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [open, onClose])

  if (!open) return null

  return createPortal(
    <div
      className="modal-backdrop"
      role="presentation"
      onPointerDown={event => {
        if (event.target === event.currentTarget) {
          onClose()
        }
      }}
    >
      <div
        className="doc-modal glass-surface"
        role="dialog"
        aria-modal="true"
        aria-labelledby="doc-modal-title"
      >
        <div className="doc-modal-header">
          <div>
            <h2 id="doc-modal-title">Your Documents</h2>
            <p className="doc-modal-subtitle">
              Upload PDF, TXT, Markdown, CSV, or Word (.docx) files to ask questions across them.
            </p>
          </div>
          <button
            ref={closeBtnRef}
            type="button"
            className="sidebar-icon-button"
            onClick={onClose}
            aria-label="Close documents"
          >
            <X size={20} aria-hidden="true" />
          </button>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.md,.markdown,.csv,.docx"
          className="sr-only"
          onChange={event => {
            const picked = event.target.files ? Array.from(event.target.files) : []
            event.target.value = ''
            if (picked.length > 0) {
              onUploadFiles(picked)
            }
          }}
        />

        <div
          className={`upload-dropzone ${dragActive ? 'drag-active' : ''}`}
          onDragOver={event => {
            event.preventDefault()
            setDragActive(true)
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={event => {
            event.preventDefault()
            setDragActive(false)
            const dropped = Array.from(event.dataTransfer.files)
            if (dropped.length > 0) {
              onUploadFiles(dropped)
            }
          }}
        >
          <div className="upload-dropzone-icon">
            {uploading ? (
              <Loader2 size={22} className="spin-icon" aria-hidden="true" />
            ) : (
              <FileUp size={22} aria-hidden="true" />
            )}
          </div>
          <div className="upload-dropzone-text">
            <strong>
              {uploading
                ? 'Reading and adding files...'
                : 'Drag and drop files here'}
            </strong>
            <span>or choose one or more files from your device</span>
          </div>
          <button
            type="button"
            className="upload-choose-btn"
            disabled={uploading}
            onClick={() => fileInputRef.current?.click()}
          >
            {uploading ? 'Uploading...' : 'Choose files'}
          </button>
        </div>

        {errorMessage && (
          <p className="modal-banner modal-banner-error" role="alert">
            {errorMessage}
          </p>
        )}

        {statusMessage && !errorMessage && (
          <p className="modal-banner modal-banner-success" role="status">
            {statusMessage}
          </p>
        )}

        <div className="doc-list-section">
          <div className="doc-list-header">
            <span>Files ({documents.length})</span>
          </div>

          {documents.length === 0 ? (
            <p className="doc-empty-note">
              No files loaded yet. Upload a document above to begin.
            </p>
          ) : (
            <ul className="doc-list">
              {documents.map(doc => {
                const isDeleting = deletingFilename === doc.filename
                const canDelete = documents.length > 1 && !uploading && !deletingFilename
                return (
                  <li key={doc.filename} className="doc-list-item">
                    <div className="doc-item-main">
                      <span className="doc-item-icon">
                        <FileText size={16} aria-hidden="true" />
                      </span>
                      <div className="doc-item-text">
                        <span className="doc-item-name" title={doc.filename}>
                          {doc.filename}
                        </span>
                        <small className="doc-item-meta">
                          {doc.pages} {doc.pages === 1 ? 'page' : 'pages'}
                        </small>
                      </div>
                    </div>

                    <button
                      type="button"
                      className="doc-delete-btn"
                      disabled={!canDelete}
                      onClick={() => onDeleteDocument(doc.filename)}
                      aria-label={`Remove ${doc.filename}`}
                      title={
                        documents.length <= 1
                          ? 'Keep at least one document in the library'
                          : `Remove ${doc.filename}`
                      }
                    >
                      {isDeleting ? (
                        <Loader2 size={15} className="spin-icon" aria-hidden="true" />
                      ) : (
                        <Trash2 size={15} aria-hidden="true" />
                      )}
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
        </div>
      </div>
    </div>,
    document.body,
  )
}
