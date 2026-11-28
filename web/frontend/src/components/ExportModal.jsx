import { useState, useEffect } from 'react'

const TRANSCRIPT_FORMATS = [
  { id: 'srt', label: 'SRT (SubRip)', desc: 'Subtitle format, widely compatible' },
  { id: 'vtt', label: 'VTT (WebVTT)', desc: 'Web video text tracks' },
  { id: 'json', label: 'JSON', desc: 'Structured data with timestamps' },
  { id: 'txt', label: 'Plain Text', desc: 'Text only, no formatting' },
  { id: 'csv', label: 'CSV', desc: 'Spreadsheet format with timestamps' },
]

const ANALYSIS_FORMATS = [
  { id: 'md', label: 'Markdown', desc: 'Formatted analysis output' },
]

function ExportModal({ jobId, onClose }) {
  const [exporting, setExporting] = useState(null)

  // Fecha com Esc (padrão acessível; o overlay não é mais clicável)
  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape') onClose() }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [onClose])

  const handleExport = async (format) => {
    setExporting(format)
    try {
      window.open(`/api/export/${jobId}/${format}`, '_blank')
      setExporting(null)
      onClose()
    } catch (err) {
      console.error('Export failed:', err)
      setExporting(null)
    }
  }

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h2>Export Transcript</h2>
          <button onClick={onClose} className="modal-close">&times;</button>
        </div>
        <div className="modal-body">
          <p className="export-job-info">Job #{jobId}</p>
          <div className="format-section">
            <h3 className="format-section-title">Transcript</h3>
            <div className="format-list">
              {TRANSCRIPT_FORMATS.map((fmt) => (
                <button
                  key={fmt.id}
                  className="format-option"
                  onClick={() => handleExport(fmt.id)}
                  disabled={exporting !== null}
                >
                  <div className="format-label">{fmt.label}</div>
                  <div className="format-desc">{fmt.desc}</div>
                  {exporting === fmt.id && <span className="exporting">Exporting...</span>}
                </button>
              ))}
            </div>
          </div>
          <div className="format-section">
            <h3 className="format-section-title">Analysis / Notes</h3>
            <div className="format-list">
              {ANALYSIS_FORMATS.map((fmt) => (
                <button
                  key={fmt.id}
                  className="format-option"
                  onClick={() => handleExport(fmt.id)}
                  disabled={exporting !== null}
                >
                  <div className="format-label">{fmt.label}</div>
                  <div className="format-desc">{fmt.desc}</div>
                  {exporting === fmt.id && <span className="exporting">Exporting...</span>}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default ExportModal