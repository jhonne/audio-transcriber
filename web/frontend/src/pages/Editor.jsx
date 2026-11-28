import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import { useEditorStore } from '../stores/editorStore'
import TranscriptEditor from '../components/TranscriptEditor'
import SegmentList from '../components/SegmentList'
import ExportModal from '../components/ExportModal'
import ModelSelector from '../components/ModelSelector'

function Editor() {
  const [searchParams] = useSearchParams()
  const jobId = searchParams.get('job')
  const [activeTab, setActiveTab] = useState('transcript')

  const {
    segments,
    loading,
    error,
    loadTranscript,
    editedText,
    setEditedText,
    saveTranscript,
    analyzeTranscript,
    analysisStatus,
    analysisResult,
    analysisError,
    clearAnalysis,
    updateSegmentSpeaker,
  } = useEditorStore()

  useEffect(() => {
    if (jobId) {
      loadTranscript(parseInt(jobId))
    }
  }, [jobId])

  const [showExport, setShowExport] = useState(false)
  const [saveState, setSaveState] = useState('idle')
  const [copyState, setCopyState] = useState('idle')
  const [copyAnalysisState, setCopyAnalysisState] = useState('idle')

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(editedText || '')
      setCopyState('copied')
      setTimeout(() => setCopyState('idle'), 2000)
    } catch {
      setCopyState('error')
      setTimeout(() => setCopyState('idle'), 2000)
    }
  }
  const [selectedModel, setSelectedModel] = useState('gemma4:12b')

  const handleCopyAnalysis = async () => {
    try {
      await navigator.clipboard.writeText(analysisResult || '')
      setCopyAnalysisState('copied')
      setTimeout(() => setCopyAnalysisState('idle'), 2000)
    } catch {
      setCopyAnalysisState('error')
      setTimeout(() => setCopyAnalysisState('idle'), 2000)
    }
  }

  const handleAnalyze = () => {
    analyzeTranscript(selectedModel)
    setActiveTab('analysis')
  }

  const handleSave = async () => {
    setSaveState('saving')
    try {
      const result = await saveTranscript()
      if (result.error) throw new Error(result.error)
      setSaveState('saved')
      setTimeout(() => setSaveState('idle'), 2000)
    } catch (err) {
      setSaveState('error')
    }
  }

  if (!jobId) {
    return (
      <div className="page editor-page">
        <div className="empty-state">
          <h1>Transcript Editor</h1>
          <p>No job selected. <a href="/jobs">Go to Job Queue</a> to select a transcript.</p>
        </div>
      </div>
    )
  }

  if (loading) {
    return (
      <div className="page editor-page">
        <div className="loading">Loading transcript...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="page editor-page">
        <div className="error">{error}</div>
      </div>
    )
  }

  return (
    <div className="page editor-page">
      <div className="editor-header">
        <h1>Transcript Editor</h1>
        <div className="editor-actions">
          <button onClick={() => setShowExport(true)} className="btn-secondary">
            Export
          </button>
          {activeTab === 'transcript' && (
            <button onClick={handleCopy} className="btn-secondary">
              {copyState === 'copied' ? 'Copied!' : copyState === 'error' ? 'Failed' : 'Copy'}
            </button>
          )}
          <button onClick={handleSave} className="btn-primary" disabled={saveState === 'saving'}>
            {saveState === 'saving' ? 'Saving...' : saveState === 'saved' ? 'Saved!' : 'Save Changes'}
          </button>
          <ModelSelector
            model={selectedModel}
            onModelChange={setSelectedModel}
            disabled={analysisStatus === 'analyzing'}
          />
          <button onClick={handleAnalyze} className="btn-secondary" disabled={analysisStatus === 'analyzing'}>
            {analysisStatus === 'analyzing' ? 'Analyzing...' : 'Analyze'}
          </button>
        </div>
      </div>

      <div className="editor-tabs">
        <button
          className={`tab ${activeTab === 'transcript' ? 'active' : ''}`}
          onClick={() => setActiveTab('transcript')}
        >
          Transcript
        </button>
        <button
          className={`tab ${activeTab === 'segments' ? 'active' : ''}`}
          onClick={() => setActiveTab('segments')}
        >
          Segments
        </button>
        <button
          className={`tab ${activeTab === 'analysis' ? 'active' : ''}`}
          onClick={() => setActiveTab('analysis')}
        >
          AI Analysis
          {analysisStatus === 'done' && <span className="tab-badge">✓</span>}
        </button>
      </div>

      {activeTab === 'transcript' && (
        <TranscriptEditor text={editedText} onChange={setEditedText} />
      )}

      {activeTab === 'segments' && (
        <SegmentList
          segments={segments}
          onSegmentUpdate={(i, seg) => console.log('update segment', i, seg)}
          onSegmentSpeakerUpdate={(i, sp) => updateSegmentSpeaker(i, sp)}
        />
      )}

      {activeTab === 'analysis' && (
        <div className="analysis-panel">
          {analysisStatus === 'idle' && (
            <div className="empty-state analysis-empty">
              <div className="empty-icon">🤖</div>
              <h3>Analysis not generated</h3>
              <p>Click "Analyze" to generate requirements analysis with AI.</p>
              <button onClick={handleAnalyze} className="btn-primary" disabled={analysisStatus === 'analyzing'}>
                Generate Analysis
              </button>
            </div>
          )}
          {analysisStatus === 'analyzing' && (
            <div className="analysis-loading">
              <div className="spinner" />
              <p>Analyzing transcript with Ollama...</p>
              <p className="loading-hint">This may take a few seconds.</p>
            </div>
          )}
          {analysisStatus === 'done' && (
            <div className="analysis-content">
              <div className="analysis-header-actions">
                <button onClick={handleCopyAnalysis} className="btn-secondary btn-sm">
                  {copyAnalysisState === 'copied' ? 'Copied!' : copyAnalysisState === 'error' ? 'Failed' : 'Copy'}
                </button>
                <button onClick={handleAnalyze} className="btn-secondary btn-sm">
                  Re-analyze
                </button>
                <button onClick={clearAnalysis} className="btn-danger btn-sm">
                  Delete analysis
                </button>
              </div>
              <ReactMarkdown>{analysisResult}</ReactMarkdown>
            </div>
          )}
          {analysisStatus === 'error' && (
            <div className="error-state">
              <div className="error-icon">✗</div>
              <h3>Analysis error</h3>
              <p>{analysisError}</p>
              <button onClick={handleAnalyze} className="btn-secondary">Try again</button>
            </div>
          )}
        </div>
      )}

      {showExport && jobId && (
        <ExportModal jobId={jobId} onClose={() => setShowExport(false)} />
      )}
    </div>
  )
}

export default Editor