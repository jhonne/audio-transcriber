# Audio Transcriber

Ferramenta CLI + Web para transcrição de áudio/vídeo com WhisperX, diarização de
locutores (pyannote) e análise estruturada da transcrição via LLM — local (Ollama)
por padrão, com providers cloud opcionais.

## English

Audio Transcriber turns long recordings into text and then into a requirements document, all on your own machine. It runs WhisperX for transcription with word-level timestamps, pyannote for speaker diarization, and a local LLM through Ollama to write a structured analysis in Brazilian Portuguese (pain points, user journey, architecture, technical requirements). Cloud providers are optional.

- CLI for batch runs and a web dashboard (React + Vite + FastAPI) with real-time job progress.
- Tuned for an 8 GB GPU (int8 quantization), with chunked analysis for transcripts of about 9 hours of audio.
- Exports to SRT, VTT, JSON, TXT and CSV; the analysis is saved as Markdown.

License: MIT.

## Estrutura

```
transcript/
├── cli/            # CLI original (Python + WhisperX + Ollama)
├── web/            # Dashboard web (React + Vite + FastAPI)
├── data/           # Arquivos runtime (uploads, outputs, banco)
├── skills/         # Skills para agentes de IA
└── .venv/          # Ambiente virtual Python
```

## Pipeline

```
upload → WhisperX (transcrição) → pyannote (diarização)
       → LLM (análise) → Markdown estruturado (pt-BR)
```

A análise produz 4 seções fixas: Pain Points, User Journey, Architecture e
Technical Requirements. Transcrições longas (>180k chars, ~9h) usam chunking 2-pass.

## Modelos (defaults)

| Etapa        | Modelo                        | Default            |
|--------------|-------------------------------|--------------------|
| Transcrição  | WhisperX                      | `small`, lang `pt` |
| Diarização   | pyannote                      | `speaker-diarization-3.1` |
| Análise LLM  | Ollama (local)                | `gemma4:12b`       |

`gemma4:12b` (~7.6 GB) cabe inteiro na VRAM da RTX 4070 sem offload para CPU.
`gemma4:26b` segue disponível como opção no seletor.

A análise roda **100% local** via Ollama — sem providers cloud.

Configuração via `web/backend/.env` (não versionado):

```bash
HF_TOKEN=hf_...                 # pyannote (diarização)
ANALYZER_MODEL=gemma4:12b       # opcional — override do modelo de análise
OLLAMA_HOST=http://localhost:11434  # opcional
```

## CLI

```bash
cd cli
uv sync
uv run transcribe --help

# transcrever + analisar
uv run transcribe audio.mp3 --analyze
```

## Web

```bash
# backend (FastAPI)
cd web/backend
uv sync
uv run uvicorn main:app --reload

# frontend (Vite — porta 4000)
cd web/frontend
npm install
npm run dev
```

## Requisitos

- Python 3.11+ / [uv](https://github.com/astral-sh/uv)
- Node 18+ (frontend)
- [Ollama](https://ollama.com) com o modelo de análise baixado (`ollama pull gemma4:12b`)
- GPU NVIDIA com CUDA (recomendado) — alvo: RTX 4070 7.6 GB VRAM
- Token HuggingFace para diarização ([gerar](https://huggingface.co/settings/tokens))

## Licença

MIT. Veja [LICENSE](LICENSE).

## Autor

Jhonne Lima · [LinkedIn](https://www.linkedin.com/in/jhonne-jefferson-morais-lima)
