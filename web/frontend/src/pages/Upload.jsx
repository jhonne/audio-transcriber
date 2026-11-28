import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import FileDropzone from '../components/FileDropzone'
import { useJobStore } from '../stores/jobStore'
import { useSettingsStore } from '../stores/settingsStore'
import { getApiBase } from '../api/client'

function Upload() {
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState(null)
  const [useDiarize, setUseDiarize] = useState(true)
  const navigate = useNavigate()
  const { addJob } = useJobStore()
  const { defaultModel, defaultLanguage } = useSettingsStore()
  const abortRef = useRef(null)

  const handleFileSelect = (selectedFile) => {
    setFile(selectedFile)
    setError(null)
  }

  const handleUpload = async () => {
    if (!file) return

    setUploading(true)
    setError(null)
    setProgress(0)

    try {
      // Using XMLHttpRequest for progress tracking
      const xhr = new XMLHttpRequest()

      xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
          const pct = Math.round((e.loaded / e.total) * 100)
          setProgress(pct)
        }
      })

      const formData = new FormData()
      formData.append('file', file)
      if (defaultLanguage) formData.append('language', defaultLanguage)
      if (defaultModel) formData.append('model', defaultModel)

      const result = await new Promise((resolve, reject) => {
        xhr.open('POST', `${getApiBase()}/upload?use_diarize=${useDiarize}`)
        xhr.onload = () => {
          if (xhr.status >= 200 && xhr.status < 300) {
            resolve(JSON.parse(xhr.responseText))
          } else {
            try {
              const err = JSON.parse(xhr.responseText)
              reject(new Error(err.detail || 'Upload failed'))
            } catch {
              reject(new Error(`Upload failed: HTTP ${xhr.status}`))
            }
          }
        }
        xhr.onerror = () => reject(new Error('Network error'))
        abortRef.current = xhr
        xhr.send(formData)
      })

      addJob({ ...result, id: result.job_id })
      navigate(`/jobs`)
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
      abortRef.current = null
    }
  }

  const handleCancel = () => {
    if (abortRef.current) {
      abortRef.current.abort()
      abortRef.current = null
    }
    setUploading(false)
    setProgress(0)
  }

  const formatSize = (bytes) => {
    if (!bytes) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  return (
    <div className="page upload-page">
      <h1>Upload File</h1>

      {!file && !uploading && (
        <FileDropzone onFileSelect={handleFileSelect} disabled={uploading} />
      )}

      {file && !uploading && (
        <div className="selected-file">
          <div className="file-info">
            <span className="file-name">{file.name}</span>
            <span className="file-size">{formatSize(file.size)}</span>
          </div>
          <div className="upload-options">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={useDiarize}
                onChange={(e) => setUseDiarize(e.target.checked)}
              />
              <span>Speaker diarization</span>
              <span className="option-hint">(slower but identifies speakers)</span>
            </label>
          </div>
          <div className="file-actions">
            <button onClick={() => setFile(null)} className="btn-secondary">
              Remove
            </button>
            <button onClick={handleUpload} className="btn-primary">
              Start Upload
            </button>
          </div>
        </div>
      )}

      {uploading && (
        <div className="upload-progress">
          <div className="spinner" />
          <div className="progress-header">
            <span>Uploading: {file?.name}</span>
            <span>{progress}%</span>
          </div>
          <div className="progress-bar">
            <div className="progress-fill" style={{ width: `${progress}%` }} />
          </div>
          <button onClick={handleCancel} className="btn-secondary">
            Cancel
          </button>
        </div>
      )}

      {error && (
        <div className="upload-error">
          <span>{error}</span>
          <button onClick={() => setError(null)}>Dismiss</button>
        </div>
      )}
    </div>
  )
}

export default Upload
