import { useSettingsStore } from '../stores/settingsStore'

function Settings() {
  const {
    backendUrl,
    defaultModel,
    defaultLanguage,
    autoRefresh,
    refreshInterval,
    setBackendUrl,
    setDefaultModel,
    setDefaultLanguage,
    setAutoRefresh,
    setRefreshInterval,
    resetToDefaults,
  } = useSettingsStore()

  const models = [
    { value: 'tiny', label: 'Tiny (fastest)' },
    { value: 'base', label: 'Base (balanced)' },
    { value: 'small', label: 'Small' },
    { value: 'medium', label: 'Medium' },
    { value: 'large', label: 'Large (most accurate)' },
  ]

  const languages = [
    { value: 'en', label: 'English' },
    { value: 'pt', label: 'Portuguese' },
    { value: 'es', label: 'Spanish' },
    { value: 'fr', label: 'French' },
    { value: 'de', label: 'German' },
    { value: 'it', label: 'Italian' },
    { value: 'ja', label: 'Japanese' },
    { value: 'zh', label: 'Chinese' },
  ]

  return (
    <div className="page settings-page">
      <h1>Settings</h1>

      <div className="settings-section">
        <h2>API Configuration</h2>
        <div className="setting-item">
          <label htmlFor="backendUrl">Backend URL</label>
          <input
            id="backendUrl"
            type="url"
            value={backendUrl}
            onChange={(e) => setBackendUrl(e.target.value)}
            placeholder="http://localhost:8001"
          />
          <span className="setting-hint">URL of the FastAPI backend server</span>
        </div>
      </div>

      <div className="settings-section">
        <h2>Transcription Defaults</h2>
        <div className="setting-item">
          <label htmlFor="model">Default Model</label>
          <select
            id="model"
            value={defaultModel}
            onChange={(e) => setDefaultModel(e.target.value)}
          >
            {models.map((m) => (
              <option key={m.value} value={m.value}>{m.label}</option>
            ))}
          </select>
          <span className="setting-hint">Whisper model size for transcription</span>
        </div>

        <div className="setting-item">
          <label htmlFor="language">Default Language</label>
          <select
            id="language"
            value={defaultLanguage}
            onChange={(e) => setDefaultLanguage(e.target.value)}
          >
            {languages.map((l) => (
              <option key={l.value} value={l.value}>{l.label}</option>
            ))}
          </select>
          <span className="setting-hint">Source language for transcription</span>
        </div>
      </div>

      <div className="settings-section">
        <h2>Job Queue</h2>
        <div className="setting-item">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
            />
            Auto-refresh job queue
          </label>
        </div>

        {autoRefresh && (
          <div className="setting-item">
            <label htmlFor="refreshInterval">Refresh Interval (ms)</label>
            <input
              id="refreshInterval"
              type="number"
              min="1000"
              max="60000"
              step="1000"
              value={refreshInterval}
              onChange={(e) => setRefreshInterval(Number(e.target.value))}
            />
            <span className="setting-hint">How often to check for job updates</span>
          </div>
        )}
      </div>

      <div className="settings-actions">
        <button onClick={resetToDefaults} className="btn-secondary">
          Reset to Defaults
        </button>
      </div>
    </div>
  )
}

export default Settings