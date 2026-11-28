"""
Local text analyzer for transcript analysis via Ollama.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from pathlib import Path
from dataclasses import dataclass

# Import skill modules
SKILLS_DIR = Path(__file__).resolve().parent.parent.parent / "skills"
if (SKILLS_DIR / "transcription-analyst" / "scripts" / "clean_transcript.py").exists():
    import sys
    sys.path.insert(0, str(SKILLS_DIR / "transcription-analyst" / "scripts"))
    from clean_transcript import clean_transcript
else:
    def clean_transcript(text: str) -> str:
        """Fallback if skill not installed."""
        return text

CHUNK_SIZE = 24_000
CHUNK_THRESHOLD = 180_000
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

REGRAS CRÍTICAS DE QUALIDADE:
- NUNCA adicione requisitos, funcionalidades ou componentes que NÃO estejam
  explicitamente mencionados na transcrição.
- Se algo não aparece na transcrição, NÃO inclua na análise.
  Isso inclui: Dark Mode, Libras, WhatsApp, PDF, funcionalidades de acessibilidade,
  ou qualquer outro requisito que o modelo "achou que faria sentido".
- NUNCA invente informações. Se a transcrição não menciona um recurso,
  ele NÃO deve aparecer na análise.
- Use SOMENTE informações presentes na transcrição. Cada bullet point
  deve ser rastreável até um trecho específico do texto original.
- Seja específico. "Gestão de riscos fiscais" é melhor que "sistema de gestão".
- Mantenha o tom analítico, não prescritivo.
"""

DEFAULT_MODEL = "gemma4:12b"


@dataclass
class AnalyzerConfig:
    model: str | None
    ollama_host: str = "http://localhost:11434"


def _build_config(model: str | None) -> AnalyzerConfig:
    return AnalyzerConfig(
        model=model or os.getenv("ANALYZER_MODEL") or DEFAULT_MODEL,
        ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
    )


class BaseAnalyzer(ABC):
    """Abstract base for all analyzer implementations."""

    @abstractmethod
    def analyze_to_string(self, text: str) -> str:
        raise NotImplementedError

    def _user_message(self, text: str) -> str:
        # Apply disfluency removal before building prompt
        clean = clean_transcript(text)
        return (
            "Abaixo está uma transcrição de reunião/entrevista. "
            "Analise e produza o documento seguindo EXATAMENTE a estrutura das 4 seções. "
            "SUA RESPOSTA DEVE COMEÇAR com a linha: "
            "'**Análise de Requisitos e Síntese de Projeto**'\n\n"
            "REGRAS OBRIGATÓRIAS:\n"
            "1. NUNCA inclua funcionalidades que não estejam na transcrição.\n"
            "2. NUNCA sugira Dark Mode, Libras, WhatsApp, PDF, ou qualquer "
            "feature que o modelo 'achou que faria sentido'.\n"
            "3. Use SOMENTE informações explicitly mentioned na transcrição.\n"
            "4. Cada bullet deve ser rastreável até um trecho do texto original.\n"
            "5. NÃO adicione seções extras, resumos ou sugestões.\n\n"
            "--- TRANSCRIÇÃO ---\n"
            f"{clean}\n"
            "--- FIM DA TRANSCRIÇÃO ---"
        )

    def _post_process(self, result: str) -> str:
        if result and not result.startswith(RESPONSE_PREFIX.strip()):
            result = RESPONSE_PREFIX + result
        return result


class OllamaAnalyzer(BaseAnalyzer):
    """Ollama-backed analyzer using the official ollama Python SDK."""

    def __init__(self, config: AnalyzerConfig) -> None:
        self.host = config.ollama_host
        self.model = config.model or DEFAULT_MODEL
        self.client = __import__("ollama").Client(host=self.host)

    def analyze_to_string(self, text: str) -> str:
        if len(text) > CHUNK_THRESHOLD:
            return self._analyze_chunked(text)
        return self._analyze_single(text)

    def _analyze_single(self, text: str) -> str:
        import ollama
        tokens: list[str] = []
        try:
            stream = self.client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": self._user_message(text)},
                ],
                stream=True,
                options={"num_ctx": 32768},
            )
            for chunk in stream:
                token = chunk.message.content or ""
                tokens.append(token)
        except (ollama.ResponseError, ConnectionError) as exc:
            raise RuntimeError(
                f"Erro ao conectar com Ollama em {self.host}: {exc}\n"
                "Verifique se o serviço está rodando com: ollama serve"
            ) from exc

        result = "".join(tokens)
        if not tokens:
            raise RuntimeError(f"Nenhuma resposta recebida do Ollama em {self.host}")
        return self._post_process(result)

    def _analyze_chunked(self, text: str) -> str:
        chunks = [text[i:i + CHUNK_SIZE] for i in range(0, len(text), CHUNK_SIZE)]
        partials = [self._analyze_single(chunk) for chunk in chunks]
        combined = "\n\n---\n\n".join(
            f"### Análise da Parte {i}\n{p}" for i, p in enumerate(partials, 1)
        )
        synthesis = (
            "Você recebeu análises parciais de diferentes segmentos da mesma transcrição. "
            "Sintetize-as em um único documento coerente, eliminando redundâncias e "
            "mantendo EXATAMENTE as 4 seções do framework solicitado:\n\n"
            + combined
        )
        return self._analyze_single(synthesis)


# Public factory
def create_analyzer(model: str | None = None) -> BaseAnalyzer:
    """Create an Ollama analyzer.

    Model order: explicit arg > ANALYZER_MODEL env var > DEFAULT_MODEL.
    """
    return OllamaAnalyzer(_build_config(model))


# Backward-compatible alias
Analyzer = create_analyzer