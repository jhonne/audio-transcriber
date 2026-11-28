import { useState } from 'react'

function WordTimeline({ segment, onWordClick }) {
  const [expanded, setExpanded] = useState(false)

  if (!segment || !segment.words || segment.words.length === 0) {
    return null
  }

  const toggleExpand = () => {
    setExpanded(!expanded)
    if (!expanded && onWordClick) {
      // Expanded - could initialize audio player to segment start
    }
  }

  return (
    <div className="word-timeline">
      <button onClick={toggleExpand} className="timeline-toggle">
        {expanded ? 'Hide' : 'Show'} word timeline ({segment.words.length} words)
      </button>

      {expanded && (
        <div className="word-list">
          {segment.words.map((wordObj, index) => (
            <span
              key={index}
              className="word-item"
              onClick={() => onWordClick?.(wordObj)}
              onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onWordClick?.(wordObj) } }}
              title={`${wordObj.start.toFixed(2)}s - ${wordObj.end.toFixed(2)}s`}
            >
              {wordObj.word}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

export default WordTimeline