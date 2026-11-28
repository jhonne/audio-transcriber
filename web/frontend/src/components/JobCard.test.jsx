import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import JobCard from './JobCard'

function renderCard(job) {
  return render(
    <MemoryRouter>
      <JobCard job={job} />
    </MemoryRouter>
  )
}

describe('JobCard', () => {
  it('renderiza id, filename e badge de status', () => {
    renderCard({ id: 7, filename: 'audio.mp3', status: 'completed', progress: 100 })
    expect(screen.getByText('#7')).toBeInTheDocument()
    expect(screen.getByText('audio.mp3')).toBeInTheDocument()
    expect(screen.getByText('completed')).toBeInTheDocument()
  })

  it('prefere original_filename quando presente', () => {
    renderCard({ id: 1, original_filename: 'orig.wav', filename: 'tmp123', status: 'queued' })
    expect(screen.getByText('orig.wav')).toBeInTheDocument()
  })

  it('mostra link de edição apenas para jobs completos', () => {
    const { rerender } = renderCard({ id: 2, filename: 'a.mp3', status: 'completed' })
    expect(screen.getByRole('link', { name: /edit transcript/i })).toHaveAttribute(
      'href', '/editor?job=2'
    )

    rerender(
      <MemoryRouter>
        <JobCard job={{ id: 3, filename: 'b.mp3', status: 'queued' }} />
      </MemoryRouter>
    )
    expect(screen.queryByRole('link', { name: /edit transcript/i })).not.toBeInTheDocument()
  })

  it('exibe error_message quando status é error', () => {
    renderCard({ id: 4, filename: 'x.mp3', status: 'error', error_message: 'falha na GPU' })
    expect(screen.getByText('falha na GPU')).toBeInTheDocument()
  })
})
