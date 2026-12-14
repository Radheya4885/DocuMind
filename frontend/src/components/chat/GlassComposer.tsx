import { useEffect, useRef, useSyncExternalStore } from 'react'
import type { KeyboardEvent } from 'react'
import { ArrowUp, BookOpen, Loader2 } from 'lucide-react'
import AttachmentMenu from './AttachmentMenu'

const MOBILE_QUERY = '(max-width: 639px)'

function subscribeMobile(callback: () => void) {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return () => {}
  }
  const media = window.matchMedia(MOBILE_QUERY)
  media.addEventListener('change', callback)
  return () => media.removeEventListener('change', callback)
}

function getMobileSnapshot() {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return false
  }
  return window.matchMedia(MOBILE_QUERY).matches
}

type GlassComposerProps = {
  value: string
  onChange: (value: string) => void
  onSubmit?: (question: string) => void
  onUploadClick?: () => void
  onOpenDocuments?: () => void
  documentCount?: number
  loading?: boolean
  uploading?: boolean
  disabled?: boolean
}

export default function GlassComposer({
  value,
  onChange,
  onSubmit,
  onUploadClick,
  onOpenDocuments,
  documentCount = 0,
  loading = false,
  uploading = false,
  disabled = false,
}: GlassComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const isMobile = useSyncExternalStore(
    subscribeMobile,
    getMobileSnapshot,
    () => false,
  )

  const trimmed = value.trim()
  const hasSubmitHandler = typeof onSubmit === 'function'
  const canSubmit = !disabled && !loading && hasSubmitHandler && trimmed.length > 0

  useEffect(() => {
    const textarea = textareaRef.current
    if (!textarea) return

    textarea.style.height = 'auto'
    textarea.style.height = `${Math.min(textarea.scrollHeight, 200)}px`
  }, [value, isMobile])

  function submitCurrent() {
    if (!canSubmit || !onSubmit) return
    onSubmit(trimmed)
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.nativeEvent.isComposing || event.key === 'Process') {
      return
    }
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submitCurrent()
    }
  }

  const docLabel =
    documentCount > 0
      ? `${documentCount} ${documentCount === 1 ? 'document' : 'documents'}`
      : 'Add documents'
  const docAction = documentCount > 0 ? onOpenDocuments : onUploadClick
  const docActionAvailable = typeof docAction === 'function' && !disabled && !uploading

  return (
    <form
      className="glass-composer"
      onSubmit={event => {
        event.preventDefault()
        submitCurrent()
      }}
      aria-busy={loading || uploading || undefined}
    >
      <textarea
        ref={textareaRef}
        className="composer-input"
        placeholder={
          isMobile
            ? 'Ask your documents...'
            : 'Ask anything about your documents...'
        }
        aria-label="Message DocuMind"
        rows={1}
        maxLength={5000}
        disabled={disabled}
        value={value}
        onChange={event => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
      />

      <div className="composer-toolbar">
        <div className="composer-tools">
          <AttachmentMenu
            disabled={uploading || disabled}
            documentCount={documentCount}
            onUploadClick={onUploadClick}
            onOpenDocuments={onOpenDocuments}
          />

          <button
            type="button"
            className="knowledge-mode-button"
            disabled={!docActionAvailable}
            onClick={() => docAction?.()}
            aria-label={
              docAction
                ? docLabel
                : `${docLabel} — coming soon`
            }
            title={
              docAction
                ? 'View or upload documents'
                : 'Coming soon'
            }
          >
            <BookOpen size={16} aria-hidden="true" />
            <span>{uploading ? 'Uploading...' : docLabel}</span>
          </button>
        </div>

        <button
          type="submit"
          className={`composer-send-button ${canSubmit ? 'ready' : ''}`}
          aria-label={
            loading
              ? 'Generating answer'
              : hasSubmitHandler
                ? 'Send message'
                : 'Send message — coming soon'
          }
          title={
            loading
              ? 'Generating answer...'
              : hasSubmitHandler
                ? 'Send message'
                : 'Chat coming soon'
          }
          disabled={!canSubmit}
        >
          {loading ? (
            <Loader2 size={18} className="spin-icon" aria-hidden="true" />
          ) : (
            <ArrowUp size={20} aria-hidden="true" />
          )}
        </button>
      </div>
    </form>
  )
}
