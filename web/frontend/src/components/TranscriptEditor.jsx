import { useEffect, useRef, useState, useCallback } from 'react'
import { EditorState } from '@codemirror/state'
import { EditorView, lineNumbers, highlightActiveLine, keymap } from '@codemirror/view'
import { defaultKeymap, history, historyKeymap } from '@codemirror/commands'
import { searchKeymap } from '@codemirror/search'

function formatTime(seconds) {
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
}

export function segmentsToText(segments) {
  if (!segments || segments.length === 0) return ''
  return segments.map(seg => {
    const start = formatTime(seg.start)
    const speaker = seg.speaker || 'Unknown'
    const text = seg.text || ''
    return `[${start}] ${speaker}: ${text}`
  }).join('\n\n')
}

export function textToSegments(text) {
  if (!text) return []
  const blocks = text.split(/\n\n+/).filter(b => b.trim())
  return blocks.map(block => {
    const match = block.match(/^\[(\d+):(\d+)\]\s*(.+?):\s*(.+)$/s)
    if (match) {
      const mins = parseInt(match[1], 10)
      const secs = parseInt(match[2], 10)
      return {
        start: mins * 60 + secs,
        end: mins * 60 + secs + 1,
        speaker: match[3].trim(),
        text: match[4].trim(),
      }
    }
    return { text: block.trim() }
  })
}

const editorTheme = EditorView.theme({
  '&': {
    height: '100%',
    fontSize: '14px',
  },
  '.cm-scroller': {
    fontFamily: "'JetBrains Mono', 'IBM Plex Mono', ui-monospace, Menlo, monospace",
    overflow: 'auto',
  },
  '.cm-content': {
    padding: '16px 0',
    caretColor: 'var(--accent)',
  },
  '.cm-line': {
    padding: '0 16px',
  },
  '.cm-gutters': {
    backgroundColor: 'var(--surface)',
    borderRight: '1px solid var(--border)',
    color: 'var(--muted)',
  },
  '.cm-activeLineGutter': {
    backgroundColor: 'var(--border)',
  },
  '.cm-activeLine': {
    backgroundColor: 'color-mix(in oklch, var(--accent) 5%, transparent)',
  },
  '&.cm-focused .cm-cursor': {
    borderLeftColor: 'var(--accent)',
  },
  '&.cm-focused .cm-selectionBackground, ::selection': {
    backgroundColor: 'color-mix(in oklch, var(--accent) 20%, transparent)',
  },
})

function TranscriptEditor({ text = '', onChange }) {
  const containerRef = useRef(null)
  const editorRef = useRef(null)
  const viewRef = useRef(null)
  const [localText, setLocalText] = useState(text)
  const [editorHeight, setEditorHeight] = useState(500)

  useEffect(() => {
    setLocalText(text)
  }, [text])

  const handleResize = useCallback((e) => {
    const container = containerRef.current
    if (!container) return
    const rect = container.getBoundingClientRect()
    const newHeight = e.clientY - rect.top
    setEditorHeight(Math.max(200, Math.min(newHeight, window.innerHeight - 200)))
  }, [])

  const startResize = useCallback((e) => {
    e.preventDefault()
    document.addEventListener('mousemove', handleResize)
    document.addEventListener('mouseup', stopResize)
  }, [handleResize])

  const stopResize = useCallback(() => {
    document.removeEventListener('mousemove', handleResize)
    document.removeEventListener('mouseup', stopResize)
  }, [handleResize])

  useEffect(() => {
    if (!editorRef.current) return

    const updateListener = EditorView.updateListener.of(update => {
      if (update.docChanged) {
        const newText = update.state.doc.toString()
        setLocalText(newText)
        onChange?.(newText)
      }
    })

    const state = EditorState.create({
      doc: localText,
      extensions: [
        lineNumbers(),
        highlightActiveLine(),
        history(),
        keymap.of([...defaultKeymap, ...historyKeymap, ...searchKeymap]),
        updateListener,
        editorTheme,
        EditorView.lineWrapping,
      ],
    })

    if (viewRef.current) {
      viewRef.current.destroy()
    }

    viewRef.current = new EditorView({
      state,
      parent: editorRef.current,
    })

    return () => {
      viewRef.current?.destroy()
      viewRef.current = null
    }
  }, [])

  useEffect(() => {
    if (viewRef.current && text !== viewRef.current.state.doc.toString()) {
      viewRef.current.dispatch({
        changes: {
          from: 0,
          to: viewRef.current.state.doc.length,
          insert: text,
        },
      })
    }
  }, [text])

  return (
    <div className="transcript-editor" ref={containerRef}>
      <div
        className="editor-container"
        ref={editorRef}
        style={{ height: editorHeight }}
      />
      <div
        className="editor-resize-handle"
        onMouseDown={startResize}
      />
    </div>
  )
}

export default TranscriptEditor