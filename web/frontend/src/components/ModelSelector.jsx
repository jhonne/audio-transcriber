import { useEffect, useState } from 'react'
import { api } from '../api/client'

const DEFAULT_MODELS = [
  { name: 'gemma4:12b' },
  { name: 'gemma4:26b' },
  { name: 'llama3:8b' },
  { name: 'llama3.1:8b' },
  { name: 'mistral:7b' },
  { name: 'qwen2.5:14b' },
]

export default function ModelSelector({ model, onModelChange, disabled }) {
  const [models, setModels] = useState(DEFAULT_MODELS)

  useEffect(() => {
    async function fetchModels() {
      try {
        const data = await api.getOllamaModels()
        if (data.models && data.models.length > 0) {
          setModels(data.models)
        }
      } catch {
        // keep fallback models
      }
    }
    fetchModels()
  }, [])

  return (
    <div className="model-selector">
      <select
        value={model}
        onChange={e => onModelChange(e.target.value)}
        disabled={disabled}
        className="model-select"
        title="Modelo Ollama (local)"
      >
        {models.map(m => (
          <option key={m.name} value={m.name}>{m.name}</option>
        ))}
      </select>
    </div>
  )
}
