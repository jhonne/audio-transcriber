import { useState, useRef } from 'react'

const ALLOWED_TYPES = ['.mp3', '.wav', '.mp4', '.mkv', '.flac', '.m4a']
const MAX_SIZE = 2 * 1024 * 1024 * 1024 // 2GB

function FileDropzone({ onFileSelect, disabled }) {
  const [isDragOver, setIsDragOver] = useState(false)
  const inputRef = useRef(null)

  const validateFile = (file) => {
    const ext = '.' + file.name.split('.').pop().toLowerCase()
    if (!ALLOWED_TYPES.includes(ext)) {
      return { valid: false, error: `Invalid file type. Allowed: ${ALLOWED_TYPES.join(', ')}` }
    }
    if (file.size > MAX_SIZE) {
      return { valid: false, error: 'File too large. Maximum size is 2GB' }
    }
    return { valid: true }
  }

  const handleFile = (file) => {
    const validation = validateFile(file)
    if (!validation.valid) {
      alert(validation.error)
      return
    }
    onFileSelect(file)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragOver(false)
    if (disabled) return

    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  const handleDragOver = (e) => {
    e.preventDefault()
    if (!disabled) setIsDragOver(true)
  }

  const handleDragLeave = () => setIsDragOver(false)

  const handleClick = () => {
    if (!disabled) inputRef.current?.click()
  }

  const handleChange = (e) => {
    const file = e.target.files?.[0]
    if (file) handleFile(file)
  }

  return (
    <div
      className={`file-dropzone ${isDragOver ? 'drag-over' : ''} ${disabled ? 'disabled' : ''}`}
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onClick={handleClick}
      onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); handleClick() } }}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".mp3,.wav,.mp4,.mkv,.flac,.m4a"
        onChange={handleChange}
        style={{ display: 'none' }}
      />
      <div className="dropzone-content">
        <div className="dropzone-icon">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
            <polyline points="17 8 12 3 7 8" />
            <line x1="12" y1="3" x2="12" y2="15" />
          </svg>
        </div>
        <div className="dropzone-text">
          {isDragOver ? 'Drop file here' : 'Drag & drop audio/video file here'}
        </div>
        <div className="dropzone-hint">or click to browse</div>
        <div className="dropzone-formats">
          Allowed: MP3, WAV, MP4, MKV, FLAC, M4A (max 2GB)
        </div>
      </div>
    </div>
  )
}

export default FileDropzone