import { create } from 'zustand'
import { persist } from 'zustand/middleware'

const DEFAULT_SETTINGS = {
  backendUrl: 'http://localhost:8001',
  defaultModel: 'base',
  defaultLanguage: 'en',
  autoRefresh: true,
  refreshInterval: 5000,
}

export const useSettingsStore = create(
  persist(
    (set, get) => ({
      ...DEFAULT_SETTINGS,

      setBackendUrl: (url) => set({ backendUrl: url }),
      setDefaultModel: (model) => set({ defaultModel: model }),
      setDefaultLanguage: (lang) => set({ defaultLanguage: lang }),
      setAutoRefresh: (enabled) => set({ autoRefresh: enabled }),
      setRefreshInterval: (ms) => set({ refreshInterval: ms }),

      resetToDefaults: () => set(DEFAULT_SETTINGS),
    }),
    {
      name: 'audio-transcriber-settings',
    }
  )
)