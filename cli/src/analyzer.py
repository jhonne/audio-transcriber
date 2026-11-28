"""
Analyzer module — sends transcript text to Ollama and generates
a structured Markdown analysis document with 4 fixed sections.
"""

from __future__ import annotations

import ollama
from pathlib import Path
from rich.console import Console

console = Console()

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CHUNK_SIZE = 24_000          # ~6,000 tokens per chunk
CHUNK_THRESHOLD = 180_000    # Only chunk if text exceeds this (~9h+ audio)

RESPONSE_PREFIX = "**Análise de Requisitos e Síntese de Projeto**\n\n"

SYSTEM_PROMPT = """Você é um analista de requisitos e design de sistemas especializado.
Sua tarefa é analisar transcrições de reuniões/entrevistas e extrair informações estruturadas.

Você DEVE responder SEMPRE em Português do Brasil.

REGRA ABSOLUTA: Sua resposta deve conter SOMENTE o documento abaixo, sem introduções,
sem comentários fora das seções, sem textos extras antes ou depois.

O documento DEVE seguir EXATAMENTE esta estrutura (copie os títulos literalmente):

---
**Análise de Requisitos e Síntese de Projeto**

### **1. Identificação de Problemas (Pain Points)**

Extraí os principais "gargalos" que foram mencionados na conversa:

* <bullet com problema específico identificado na transcrição>
* <bullet com problema específico identificado na transcrição>

### **2. Mapeamento da Jornada do Usuário**

Estruturei o fluxo que o usuário/cliente percorrerá no sistema:

* **Entrada**: <descreva captação/entrada baseado na transcrição>
* **Onboarding**: <descreva onboarding baseado na transcrição>
* **Execução**: <descreva ciclo de uso baseado na transcrição>

### **3. Definição da Arquitetura de Comunicação**

Organizei como a tecnologia deve se comportar:

* **<Componente>**: <descrição baseada na transcrição>
* **<Componente>**: <descrição baseada na transcrição>

### **4. Extração de Requisitos Técnicos e Futuros**

Identifiquei as necessidades de infraestrutura citadas:

* **<Requisito>**: <descrição baseada na transcrição>
* **<Requisito>**: <descrição baseada na transcrição>
---

IMPORTANTE:
- NÃO adicione seções extras, resumos, pitchs ou sugestões além das 4 seções acima.
- NÃO invente informações que não estejam na transcrição.
- NÃO inclua texto introdutório antes de "**Análise de Requisitos e Síntese de Projeto**".
- Baseie-se EXCLUSIVAMENTE no conteúdo da transcrição fornecida."""


# ---------------------------------------------------------------------------
# Analyzer class
# ---------------------------------------------------------------------------

class Analyzer:
    """Analyzes transcript text using Ollama with streaming output."""

    def __init__(
        self,
        host: str = "http://localhost:11434",
        model: str = "gemma4:12b",
        thinking: bool = True,
    ) -> None:
        self.host = host
        self.model = model
        self.thinking = thinking
        self.client = ollama.Client(host=host)

    def _system_prompt(self) -> str:
        """Returns system prompt with or without thinking mode token."""
        if self.thinking:
            return "<|think|>\n" + SYSTEM_PROMPT
        return SYSTEM_PROMPT

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze(self, text: str, output_path: Path) -> Path:
        """
        Analyze transcript text and write analysis Markdown to output_path.

        Uses single-pass for texts ≤ CHUNK_THRESHOLD chars.
        Uses 2-pass chunked strategy for longer texts.

        Args:
            text: Full transcript text content.
            output_path: Destination .md file path.

        Returns:
            output_path after writing the analysis.

        Raises:
            RuntimeError: If Ollama is unreachable or returns an error.
        """
        if len(text) > CHUNK_THRESHOLD:
            console.print(
                f"\n[dim]Transcrição longa detectada ({len(text):,} chars). "
                f"Usando análise em chunks...[/dim]"
            )
            analysis = self._analyze_chunked(text)
        else:
            analysis = self._analyze_single(text)

        output_path.write_text(analysis, encoding="utf-8")
        return output_path

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _analyze_single(self, text: str) -> str:
        """
        Single Ollama chat call with streaming.

        Streams tokens to console in real-time and accumulates result.
        Returns the full analysis string.
        """
        tokens: list[str] = []

        user_message = (
            "Abaixo está uma transcrição de reunião. "
            "Analise e produza o documento seguindo EXATAMENTE a estrutura das 4 seções. "
            "Sua resposta deve começar com a linha: "
            "'**Análise de Requisitos e Síntese de Projeto**'\n\n"
            "NÃO escreva NADA antes dessa linha. NÃO adicione seções extras.\n\n"
            "--- TRANSCRIÇÃO ---\n"
            f"{text}\n"
            "--- FIM DA TRANSCRIÇÃO ---"
        )

        try:
            stream = self.client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._system_prompt()},
                    {"role": "user", "content": user_message},
                ],
                stream=True,
                options={"num_ctx": 32768},
            )
            for chunk in stream:
                token = chunk.message.content or ""
                console.print(token, end="", markup=False)
                tokens.append(token)

            console.print()  # newline após streaming
        except (ollama.ResponseError, ConnectionError) as exc:
            raise RuntimeError(
                f"Erro ao conectar com Ollama em {self.host}: {exc}\n"
                "Verifique se o serviço está rodando com: ollama serve"
            ) from exc

        result = "".join(tokens)
        # Ensure we received a response before returning
        if not tokens:
            raise RuntimeError(
                f"Nenhuma resposta recebida do Ollama em {self.host}. "
                "Verifique se o modelo está disponível."
            )
        # Ensure document always starts with the expected title
        if result and not result.startswith(RESPONSE_PREFIX.strip()):
            result = RESPONSE_PREFIX + result
        return result

    def _analyze_chunked(self, text: str) -> str:
        """
        Two-pass analysis for transcripts exceeding CHUNK_THRESHOLD.

        Pass 1: Extract structured analysis from each chunk independently.
        Pass 2: Synthesize all partial analyses into a single coherent document.
        """
        chunks = [
            text[i : i + CHUNK_SIZE] for i in range(0, len(text), CHUNK_SIZE)
        ]
        total = len(chunks)
        console.print(f"[dim]Dividido em {total} partes de ~{CHUNK_SIZE:,} chars[/dim]\n")

        # Pass 1 — extraction per chunk
        partials: list[str] = []
        for idx, chunk in enumerate(chunks, 1):
            console.print(f"\n[bold]── Parte {idx}/{total} ──[/bold]")
            partial = self._analyze_single(chunk)
            partials.append(partial)

        # Pass 2 — synthesis
        console.print(f"\n[bold]── Síntese final ({total} partes) ──[/bold]")
        combined = "\n\n---\n\n".join(
            f"### Análise da Parte {i}\n{p}" for i, p in enumerate(partials, 1)
        )
        synthesis_prompt = (
            "Você recebeu análises parciais de diferentes segmentos da mesma transcrição. "
            "Sintetize-as em um único documento coerente, eliminando redundâncias e "
            "mantendo EXATAMENTE as 4 seções do framework solicitado:\n\n"
            + combined
        )
        return self._analyze_single(synthesis_prompt)
