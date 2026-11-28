import { describe, it, expect } from 'vitest'
import {
  segmentsToText,
  textToSegments,
  getUniqueSpeakers,
  useEditorStore,
} from './editorStore'

describe('segmentsToText', () => {
  it('retorna string vazia para entrada vazia ou nula', () => {
    expect(segmentsToText([])).toBe('')
    expect(segmentsToText(null)).toBe('')
    expect(segmentsToText(undefined)).toBe('')
  })

  it('formata timestamp mm:ss com zero-padding', () => {
    const out = segmentsToText([{ start: 65, speaker: 'A', text: 'oi' }])
    expect(out).toBe('[01:05] A: oi')
  })

  it('usa "Unknown" quando speaker ausente', () => {
    expect(segmentsToText([{ start: 0, text: 'x' }])).toBe('[00:00] Unknown: x')
  })

  it('separa múltiplos segmentos com linha em branco', () => {
    const out = segmentsToText([
      { start: 0, speaker: 'A', text: 'um' },
      { start: 5, speaker: 'B', text: 'dois' },
    ])
    expect(out).toBe('[00:00] A: um\n\n[00:05] B: dois')
  })
})

describe('textToSegments', () => {
  it('retorna array vazio para texto vazio', () => {
    expect(textToSegments('')).toEqual([])
    expect(textToSegments(null)).toEqual([])
  })

  it('faz parse de bloco com timestamp/speaker/texto', () => {
    const [seg] = textToSegments('[01:05] A: oi')
    expect(seg).toMatchObject({ start: 65, speaker: 'A', text: 'oi' })
  })

  it('trata bloco sem timestamp como texto puro', () => {
    const [seg] = textToSegments('linha solta')
    expect(seg).toEqual({ text: 'linha solta' })
  })
})

describe('round-trip segmentsToText <-> textToSegments', () => {
  it('preserva start/speaker/text dos segmentos', () => {
    const original = [
      { start: 0, speaker: 'A', text: 'primeiro' },
      { start: 125, speaker: 'B', text: 'segundo trecho' },
    ]
    const round = textToSegments(segmentsToText(original))
    expect(round).toHaveLength(2)
    round.forEach((seg, i) => {
      expect(seg.start).toBe(original[i].start)
      expect(seg.speaker).toBe(original[i].speaker)
      expect(seg.text).toBe(original[i].text)
    })
  })
})

describe('getUniqueSpeakers', () => {
  it('retorna ["Unknown"] para entrada vazia', () => {
    expect(getUniqueSpeakers([])).toEqual(['Unknown'])
    expect(getUniqueSpeakers(null)).toEqual(['Unknown'])
  })

  it('deduplica preservando ordem de aparição', () => {
    const segs = [
      { speaker: 'A' }, { speaker: 'B' }, { speaker: 'A' },
    ]
    expect(getUniqueSpeakers(segs)).toEqual(['A', 'B'])
  })

  it('ignora speakers falsy e cai para ["Unknown"] se nenhum válido', () => {
    expect(getUniqueSpeakers([{ text: 'x' }, { speaker: null }])).toEqual(['Unknown'])
  })
})

describe('useEditorStore.updateSegmentSpeaker', () => {
  it('atualiza speaker, registra override e regenera editedText', () => {
    useEditorStore.setState({
      segments: [{ start: 0, speaker: 'A', text: 'oi' }],
      segmentOverrides: {},
      editedText: '',
    })

    useEditorStore.getState().updateSegmentSpeaker(0, 'SPEAKER_01')

    const state = useEditorStore.getState()
    expect(state.segments[0].speaker).toBe('SPEAKER_01')
    expect(state.segmentOverrides[0]).toEqual({ speaker: 'SPEAKER_01' })
    expect(state.editedText).toBe('[00:00] SPEAKER_01: oi')
  })
})
