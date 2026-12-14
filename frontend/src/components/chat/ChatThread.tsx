import { Fragment, useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import remarkMath from 'remark-math'
import rehypeKatex from 'rehype-katex'
import { FileText, RotateCcw, X } from 'lucide-react'
import type { ChatMessage } from '../../types/chat'
import type { SourceReference } from '../../types/api'

type ChatThreadProps = {
  messages: ChatMessage[]
  isGenerating: boolean
  onRetryLast?: () => void
}

type ActiveSourceState = {
  source: SourceReference
  anchorRect: DOMRect
}

export default function ChatThread({
  messages,
  isGenerating,
  onRetryLast,
}: ChatThreadProps) {
  const bottomRef = useRef<HTMLDivElement>(null)
  const popoverRef = useRef<HTMLDivElement>(null)
  const [activeSource, setActiveSource] = useState<ActiveSourceState | null>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages.length, isGenerating])

  useEffect(() => {
    if (!activeSource) return

    function handleOutside(event: PointerEvent) {
      const target = event.target as Node
      if (!popoverRef.current?.contains(target)) {
        setActiveSource(null)
      }
    }

    function handleEsc(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setActiveSource(null)
      }
    }

    document.addEventListener('pointerdown', handleOutside)
    document.addEventListener('keydown', handleEsc)
    return () => {
      document.removeEventListener('pointerdown', handleOutside)
      document.removeEventListener('keydown', handleEsc)
    }
  }, [activeSource])

  function openSource(source: SourceReference, buttonEl: HTMLElement) {
    const rect = buttonEl.getBoundingClientRect()
    setActiveSource(prev =>
      prev?.source.reference_id === source.reference_id &&
      prev?.source.chunk_id === source.chunk_id
        ? null
        : { source, anchorRect: rect },
    )
  }

  return (
    <div className="chat-scroll-area">
      <div className="chat-thread">
        {messages.map(msg => {
          if (msg.role === 'user') {
            return (
              <div key={msg.id} className="chat-row chat-row-user">
                <div className="user-bubble">{msg.content}</div>
              </div>
            )
          }

          const citedSources = (msg.sources ?? []).filter(src => src.cited)
          const visibleSources =
            citedSources.length > 0 ? citedSources : (msg.sources ?? []).slice(0, 3)

          return (
            <article key={msg.id} className="chat-row chat-row-assistant">
              <div
                className={`assistant-content ${msg.isError ? 'assistant-error' : ''}`}
              >
                <div className="markdown-body">
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm, remarkMath]}
                    rehypePlugins={[rehypeKatex]}
                  >
                    {msg.content}
                  </ReactMarkdown>
                </div>

                {msg.isError && onRetryLast && (
                  <button
                    type="button"
                    className="retry-button"
                    onClick={onRetryLast}
                  >
                    <RotateCcw size={14} aria-hidden="true" />
                    <span>Try again</span>
                  </button>
                )}

                {visibleSources.length > 0 && (
                  <div className="source-chips-row" aria-label="Cited sources">
                    <span className="source-chips-label">Sources:</span>
                    {visibleSources.map(src => {
                      const selected =
                        activeSource?.source.chunk_id === src.chunk_id &&
                        activeSource?.source.reference_id === src.reference_id
                      return (
                        <Fragment key={`${msg.id}-${src.chunk_id}`}>
                          <button
                            type="button"
                            className={`source-chip ${selected ? 'selected' : ''}`}
                            aria-pressed={selected}
                            onClick={e => openSource(src, e.currentTarget)}
                            title={`${src.source} · Page ${src.page}`}
                          >
                            <FileText size={12} aria-hidden="true" />
                            <span>
                              [{src.reference_id}] {src.source} (p.{src.page})
                            </span>
                          </button>
                        </Fragment>
                      )
                    })}
                  </div>
                )}
              </div>
            </article>
          )
        })}

        {isGenerating && (
          <div className="chat-row chat-row-assistant" role="status" aria-live="polite">
            <div className="thinking-indicator">
              <span className="thinking-dots" aria-hidden="true">
                <span />
                <span />
                <span />
              </span>
              <span>Reading your documents...</span>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {activeSource &&
        createPortal(
          <div
            ref={popoverRef}
            className="source-popover glass-surface"
            role="dialog"
            aria-label={`Source ${activeSource.source.reference_id}`}
            style={{
              left: Math.max(
                12,
                Math.min(activeSource.anchorRect.left, window.innerWidth - 372),
              ),
              top:
                activeSource.anchorRect.bottom + 220 > window.innerHeight
                  ? Math.max(12, activeSource.anchorRect.top - 210)
                  : activeSource.anchorRect.bottom + 8,
            }}
          >
            <div className="source-popover-header">
              <div className="source-popover-title">
                <FileText size={15} aria-hidden="true" />
                <div>
                  <strong title={activeSource.source.source}>
                    {activeSource.source.source}
                  </strong>
                  <small>
                    Source [{activeSource.source.reference_id}] · Page{' '}
                    {activeSource.source.page}
                  </small>
                </div>
              </div>
              <button
                type="button"
                className="source-popover-close"
                onClick={() => setActiveSource(null)}
                aria-label="Close source preview"
              >
                <X size={15} aria-hidden="true" />
              </button>
            </div>
            <p className="source-popover-excerpt">{activeSource.source.text}</p>
          </div>,
          document.body,
        )}
    </div>
  )
}
