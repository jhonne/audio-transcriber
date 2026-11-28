import '@testing-library/jest-dom/vitest'
import { afterEach } from 'vitest'
import { cleanup } from '@testing-library/react'

// jsdom não implementa EventSource. Stub no-op para componentes que abrem SSE
// (ex.: JobCard) renderizarem sem crash. Testes do useSSE substituem via stubGlobal.
if (!globalThis.EventSource) {
  globalThis.EventSource = class {
    addEventListener() {}
    close() {}
  }
}

// Limpa o DOM e o localStorage entre testes para isolar estado.
afterEach(() => {
  cleanup()
  localStorage.clear()
})
