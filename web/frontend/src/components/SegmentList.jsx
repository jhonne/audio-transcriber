import { useState } from 'react'
import WordTimeline from './WordTimeline'
import { getUniqueSpeakers } from '../stores/editorStore'

function SegmentList({ segments, onSegmentUpdate, onSegmentSpeakerUpdate }) {
  const [editingIndex, setEditingIndex] = useState(null)
  const [editText, setEditText] = useState('')
  const [editingSpeakerIndex, setEditingSpeakerIndex] = useState(null)

  const speakers = getUniqueSpeakers(segments)

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60)
    const secs = Math.floor(seconds % 60)
    const ms = Math.floor((seconds % 1) * 1000)
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}.${ms.toString().padStart(3, '0')}`
  }

  const startEdit = (index, text) => {
    setEditingIndex(index)
    setEditText(text)
  }

  const saveEdit = (index) => {
    onSegmentUpdate(index, { text: editText })
    setEditingIndex(null)
    setEditText('')
  }

  const cancelEdit = () => {
    setEditingIndex(null)
    setEditText('')
  }

  const startEditSpeaker = (index) => {
    setEditingSpeakerIndex(index)
  }

  const saveEditSpeaker = (index, newSpeaker) => {
    onSegmentSpeakerUpdate(index, newSpeaker)
    setEditingSpeakerIndex(null)
  }

  const cancelEditSpeaker = () => {
    setEditingSpeakerIndex(null)
  }

  if (!segments || segments.length === 0) {
    return <div className="empty-transcript">No transcript available</div>
  }

  return (
    <div className="segment-list">
      {segments.map((segment, index) => (
        <div key={index} className="segment-item">
          <div className="segment-header">
            <span className="segment-speaker">
              {editingSpeakerIndex === index ? (
                <span className="speaker-edit">
                  <select
                    value={segment.speaker || 'Unknown'}
                    onChange={(e) => saveEditSpeaker(index, e.target.value)}
                    autoFocus
                  >
                    {speakers.map(s => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                  <button onClick={cancelEditSpeaker} className="btn-icon" title="Cancel">✕</button>
                </span>
              ) : (
                <span
                  className="speaker-label"
                  onClick={() => startEditSpeaker(index)}
                  onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); startEditSpeaker(index) } }}
                  title="Click to change speaker"
                >
                  {segment.speaker || 'Unknown'} ▾
                </span>
              )}
            </span>
            <span className="segment-time">
              {formatTime(segment.start)} - {formatTime(segment.end)}
            </span>
            {editingIndex !== index && (
              <button
                className="btn-icon segment-edit-btn"
                onClick={() => startEdit(index, segment.text)}
                title="Edit text"
              >
                ✎
              </button>
            )}
          </div>
          <div className="segment-content">
            {editingIndex === index ? (
              <div className="segment-edit">
                <textarea
                  value={editText}
                  onChange={(e) => setEditText(e.target.value)}
                  rows={3}
                  autoFocus
                />
                <div className="edit-actions">
                  <button onClick={() => saveEdit(index)} className="btn-primary btn-sm">
                    Save
                  </button>
                  <button onClick={cancelEdit} className="btn-secondary btn-sm">
                    Cancel
                  </button>
                </div>
              </div>
            ) : (
              <div className="segment-text">
                {segment.words && segment.words.length > 0 ? (
                  <WordTimeline segment={segment} />
                ) : (
                  segment.text || '(no text)'
                )}
              </div>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

export default SegmentList
