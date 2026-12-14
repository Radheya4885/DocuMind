
import { useCallback, useEffect, useId, useRef, useState } from 'react'
import { Plus, X, FileUp, Files } from 'lucide-react'
import { createPortal } from 'react-dom'

type AttachmentMenuProps = {
  disabled?: boolean
  documentCount?: number
  onUploadClick?: () => void
  onOpenDocuments?: () => void
}

type MenuPosition = {
  left: number
  top?: number
  bottom?: number
}

const MENU_WIDTH = 250
const MENU_ESTIMATED_HEIGHT = 152
const VIEWPORT_PADDING = 12
const MENU_OFFSET = 10

export default function AttachmentMenu({
  disabled = false,
  documentCount = 0,
  onUploadClick,
  onOpenDocuments,
}: AttachmentMenuProps) {
  const [open, setOpen] = useState(false)
  const [position, setPosition] = useState<MenuPosition>({
    left: VIEWPORT_PADDING,
    bottom: VIEWPORT_PADDING,
  })

  const menuId = useId()
  const buttonRef = useRef<HTMLButtonElement>(null)
  const menuRef = useRef<HTMLDivElement>(null)

  const updatePosition = useCallback(() => {
    const rect = buttonRef.current?.getBoundingClientRect()
    if (!rect) return false

    const effectiveWidth = Math.min(MENU_WIDTH, window.innerWidth - VIEWPORT_PADDING * 2)
    const left = Math.max(
      VIEWPORT_PADDING,
      Math.min(rect.left, window.innerWidth - effectiveWidth - VIEWPORT_PADDING),
    )

    const spaceAbove = rect.top - VIEWPORT_PADDING
    const spaceBelow = window.innerHeight - rect.bottom - VIEWPORT_PADDING

    if (spaceAbove >= MENU_ESTIMATED_HEIGHT || spaceAbove >= spaceBelow) {
      const bottom = Math.max(
        VIEWPORT_PADDING,
        Math.min(
          window.innerHeight - rect.top + MENU_OFFSET,
          window.innerHeight - MENU_ESTIMATED_HEIGHT - VIEWPORT_PADDING,
        ),
      )
      setPosition({ left, bottom })
    } else {
      const top = Math.max(
        VIEWPORT_PADDING,
        Math.min(
          rect.bottom + MENU_OFFSET,
          window.innerHeight - MENU_ESTIMATED_HEIGHT - VIEWPORT_PADDING,
        ),
      )
      setPosition({ left, top })
    }

    return true
  }, [])

  function toggleMenu() {
    if (disabled) return

    if (!open && !updatePosition()) {
      return
    }

    setOpen(previous => !previous)
  }

  useEffect(() => {
    if (!open) return

    function handleOutsideClick(event: PointerEvent) {
      const target = event.target as Node

      if (
        !menuRef.current?.contains(target) &&
        !buttonRef.current?.contains(target)
      ) {
        setOpen(false)
      }
    }

    function handleEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        event.stopPropagation()
        setOpen(false)
        buttonRef.current?.focus()
      }
    }

    function handleViewportChange() {
      updatePosition()
    }

    document.addEventListener('pointerdown', handleOutsideClick)
    document.addEventListener('keydown', handleEscape)
    window.addEventListener('resize', handleViewportChange)
    window.addEventListener('scroll', handleViewportChange, true)

    return () => {
      document.removeEventListener('pointerdown', handleOutsideClick)
      document.removeEventListener('keydown', handleEscape)
      window.removeEventListener('resize', handleViewportChange)
      window.removeEventListener('scroll', handleViewportChange, true)
    }
  }, [open, updatePosition])

  return (
    <>
      <button
        ref={buttonRef}
        type="button"
        className={`composer-tool-button attachment-trigger ${
          open ? 'active' : ''
        }`}
        onClick={toggleMenu}
        disabled={disabled}
        aria-label={open ? 'Close attachment options' : 'Attachment options'}
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        title={open ? 'Close attachment options' : 'Attachment options'}
      >
        {open ? (
          <X size={20} aria-hidden="true" />
        ) : (
          <Plus size={20} aria-hidden="true" />
        )}
      </button>

      {open &&
        createPortal(
          <div
            ref={menuRef}
            id={menuId}
            className="attachment-menu"
            role="group"
            aria-label="Document options"
            style={{
              position: 'fixed',
              zIndex: 1000,
              left: position.left,
              top: position.top,
              bottom: position.bottom,
            }}
          >
            <button
              type="button"
              className="attachment-menu-item"
              disabled={!onUploadClick}
              title={onUploadClick ? 'Select documents' : 'Coming soon'}
              onClick={() => {
                setOpen(false)
                onUploadClick?.()
              }}
            >
              <FileUp size={18} aria-hidden="true" />

              <div>
                <span>Upload files</span>
                <small>
                  {onUploadClick ? 'Select documents' : 'Coming soon'}
                </small>
              </div>
            </button>

            <div className="attachment-divider" />

            <button
              type="button"
              className="attachment-menu-item"
              disabled={!onOpenDocuments}
              title={
                onOpenDocuments
                  ? `${documentCount} files available`
                  : 'Coming soon'
              }
              onClick={() => {
                setOpen(false)
                onOpenDocuments?.()
              }}
            >
              <Files size={18} aria-hidden="true" />

              <div>
                <span>Your documents</span>
                <small>
                  {onOpenDocuments
                    ? `${documentCount} files available`
                    : 'Coming soon'}
                </small>
              </div>
            </button>
          </div>,
          document.body,
        )}
    </>
  )
}
