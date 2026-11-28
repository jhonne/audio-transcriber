import { describe, it, expect, beforeEach } from 'vitest'
import { useSettingsStore } from './settingsStore'

const DEFAULTS = {
  backendUrl: 'http://localhost:8001',
  defaultModel: 'base',
  defaultLanguage: 'en',
  autoRefresh: true,
  refreshInterval: 5000,
}

beforeEach(() => {
  useSettingsStore.getState().resetToDefaults()
})

describe('settingsStore defaults', () => {
  it('expõe os valores padrão', () => {
    const s = useSettingsStore.getState()
    expect(s).toMatchObject(DEFAULTS)
  })
})

describe('setters', () => {
  it('setBackendUrl atualiza backendUrl', () => {
    useSettingsStore.getState().setBackendUrl('http://host:9000')
    expect(useSettingsStore.getState().backendUrl).toBe('http://host:9000')
  })

  it('setDefaultModel/Language atualizam campos', () => {
    useSettingsStore.getState().setDefaultModel('large-v2')
    useSettingsStore.getState().setDefaultLanguage('pt')
    const s = useSettingsStore.getState()
    expect(s.defaultModel).toBe('large-v2')
    expect(s.defaultLanguage).toBe('pt')
  })

  it('setAutoRefresh/RefreshInterval atualizam campos', () => {
    useSettingsStore.getState().setAutoRefresh(false)
    useSettingsStore.getState().setRefreshInterval(10000)
    const s = useSettingsStore.getState()
    expect(s.autoRefresh).toBe(false)
    expect(s.refreshInterval).toBe(10000)
  })
})

describe('resetToDefaults', () => {
  it('restaura todos os campos após mudanças', () => {
    const s = useSettingsStore.getState()
    s.setBackendUrl('http://x')
    s.setDefaultModel('tiny')
    s.resetToDefaults()
    expect(useSettingsStore.getState()).toMatchObject(DEFAULTS)
  })
})

describe('persistência', () => {
  it('grava no localStorage sob a chave nomeada', () => {
    useSettingsStore.getState().setBackendUrl('http://persisted:1234')
    const raw = localStorage.getItem('audio-transcriber-settings')
    expect(raw).toBeTruthy()
    expect(JSON.parse(raw).state.backendUrl).toBe('http://persisted:1234')
  })
})
