"""Tests for src/analyzer.py — Ollama is fully mocked, no network calls."""

import pytest
import ollama
from pathlib import Path
from unittest.mock import patch, MagicMock, call

from src.analyzer import Analyzer, CHUNK_SIZE, CHUNK_THRESHOLD, SYSTEM_PROMPT, RESPONSE_PREFIX


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_chunk(content: str | None) -> MagicMock:
    """Creates a mock Ollama chunk with .message.content attribute."""
    m = MagicMock()
    m.message.content = content
    return m


def mock_client_returning(tokens: list[str | None]):
    """Context manager: patches ollama.Client to return given token sequence."""
    mock_cls = patch("src.analyzer.ollama.Client")
    patcher = mock_cls.start()
    mock_client = MagicMock()
    patcher.return_value = mock_client
    mock_client.chat.return_value = iter([make_chunk(t) for t in tokens])
    return patcher, mock_client


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

class TestConstants:
    def test_chunk_size_is_24000(self):
        assert CHUNK_SIZE == 24_000

    def test_chunk_threshold_is_180000(self):
        assert CHUNK_THRESHOLD == 180_000

    def test_system_prompt_contains_all_four_sections(self):
        assert "Identificação de Problemas" in SYSTEM_PROMPT
        assert "Mapeamento da Jornada do Usuário" in SYSTEM_PROMPT
        assert "Arquitetura de Comunicação" in SYSTEM_PROMPT
        assert "Requisitos Técnicos" in SYSTEM_PROMPT

    def test_system_prompt_requires_portuguese(self):
        assert "Português do Brasil" in SYSTEM_PROMPT


# ---------------------------------------------------------------------------
# Analyzer.__init__
# ---------------------------------------------------------------------------

class TestAnalyzerInit:
    def test_default_host_and_model(self):
        with patch("src.analyzer.ollama.Client") as mock_cls:
            analyzer = Analyzer()
        mock_cls.assert_called_once_with(host="http://localhost:11434")
        assert analyzer.model == "gemma4:12b"

    def test_custom_host_passed_to_client(self):
        with patch("src.analyzer.ollama.Client") as mock_cls:
            analyzer = Analyzer(host="http://custom:11434")
        mock_cls.assert_called_once_with(host="http://custom:11434")

    def test_custom_model_stored(self):
        with patch("src.analyzer.ollama.Client"):
            analyzer = Analyzer(model="llama3:8b")
        assert analyzer.model == "llama3:8b"


# ---------------------------------------------------------------------------
# _analyze_single — streaming, token accumulation, error handling
# ---------------------------------------------------------------------------

class TestAnalyzeSingle:
    def test_concatenates_tokens_in_order(self):
        tokens = ["## 1. ", "Identificação\n", "- item A\n"]
        patcher, mock_client = mock_client_returning(tokens)
        try:
            analyzer = Analyzer()
            result = analyzer._analyze_single("texto qualquer")
        finally:
            patcher.stop()

        assert result == RESPONSE_PREFIX + "## 1. Identificação\n- item A\n"

    def test_none_tokens_replaced_with_empty_string(self):
        patcher, mock_client = mock_client_returning([None, "olá", None, " mundo"])
        try:
            analyzer = Analyzer()
            result = analyzer._analyze_single("texto")
        finally:
            patcher.stop()

        assert result == RESPONSE_PREFIX + "olá mundo"

    def test_all_none_tokens_returns_empty_string(self):
        patcher, mock_client = mock_client_returning([None, None])
        try:
            analyzer = Analyzer()
            result = analyzer._analyze_single("texto")
        finally:
            patcher.stop()

        assert result == ""  # empty string: fallback skipped (falsy guard)

    def test_chat_called_with_system_prompt_and_user_text(self):
        patcher, mock_client = mock_client_returning(["resposta"])
        try:
            analyzer = Analyzer()
            analyzer._analyze_single("minha transcrição")
        finally:
            patcher.stop()

        mock_client.chat.assert_called_once()
        kwargs = mock_client.chat.call_args.kwargs
        assert kwargs["stream"] is True
        msgs = kwargs["messages"]
        assert msgs[0]["role"] == "system"
        assert msgs[0]["content"] == "<|think|>\n" + SYSTEM_PROMPT  # thinking=True default
        assert msgs[1]["role"] == "user"
        assert "minha transcrição" in msgs[1]["content"]
        assert len(msgs) == 2  # no prefill assistant message

    def test_response_error_raises_runtime_error(self):
        with patch("src.analyzer.ollama.Client") as mock_cls:
            mock_client = MagicMock()
            mock_cls.return_value = mock_client
            mock_client.chat.side_effect = ollama.ResponseError("model not found")

            analyzer = Analyzer()
            with pytest.raises(RuntimeError, match="Ollama"):
                analyzer._analyze_single("texto")

    def test_connection_error_raises_runtime_error(self):
        with patch("src.analyzer.ollama.Client") as mock_cls:
            mock_client = MagicMock()
            mock_cls.return_value = mock_client
            mock_client.chat.side_effect = ConnectionError("connection refused")

            analyzer = Analyzer()
            with pytest.raises(RuntimeError, match="ollama serve"):
                analyzer._analyze_single("texto")

    def test_empty_text_still_calls_ollama(self):
        patcher, mock_client = mock_client_returning(["vazio"])
        try:
            analyzer = Analyzer()
            result = analyzer._analyze_single("")
        finally:
            patcher.stop()

        mock_client.chat.assert_called_once()
        assert result == RESPONSE_PREFIX + "vazio"


# ---------------------------------------------------------------------------
# analyze() — output file writing, routing single vs chunked
# ---------------------------------------------------------------------------

class TestAnalyzeOutputFile:
    def test_writes_result_to_output_path(self, tmp_path: Path):
        patcher, mock_client = mock_client_returning(["# Análise\n- item"])
        try:
            analyzer = Analyzer()
            out = tmp_path / "transcript_analysis.md"
            returned = analyzer.analyze("texto curto", out)
        finally:
            patcher.stop()

        assert out.exists()
        assert out.read_text(encoding="utf-8") == RESPONSE_PREFIX + "# Análise\n- item"
        assert returned == out

    def test_returns_output_path(self, tmp_path: Path):
        patcher, mock_client = mock_client_returning(["conteúdo"])
        try:
            analyzer = Analyzer()
            out = tmp_path / "out.md"
            result = analyzer.analyze("x", out)
        finally:
            patcher.stop()

        assert result == out

    def test_single_pass_used_below_threshold(self, tmp_path: Path):
        text = "x" * (CHUNK_THRESHOLD - 1)
        call_count = [0]

        def counting_chat(**kwargs):
            call_count[0] += 1
            return iter([make_chunk("ok")])

        with patch("src.analyzer.ollama.Client") as mock_cls:
            mock_client = MagicMock()
            mock_cls.return_value = mock_client
            mock_client.chat.side_effect = counting_chat

            analyzer = Analyzer()
            analyzer.analyze(text, tmp_path / "out.md")

        assert call_count[0] == 1  # apenas 1 chamada para texto abaixo do threshold

    def test_chunked_path_used_above_threshold(self, tmp_path: Path):
        text = "x" * (CHUNK_THRESHOLD + 1)
        call_count = [0]

        def counting_chat(**kwargs):
            call_count[0] += 1
            return iter([make_chunk("parcial")])

        with patch("src.analyzer.ollama.Client") as mock_cls:
            mock_client = MagicMock()
            mock_cls.return_value = mock_client
            mock_client.chat.side_effect = counting_chat

            analyzer = Analyzer()
            analyzer.analyze(text, tmp_path / "out.md")

        # Texto de (CHUNK_THRESHOLD+1) chars → 1 chunk de texto completo + 1 synthesis = 2 chamadas
        assert call_count[0] >= 2

    def test_output_file_is_utf8(self, tmp_path: Path):
        patcher, mock_client = mock_client_returning(["análise com acentos: ção ã â"])
        try:
            analyzer = Analyzer()
            out = tmp_path / "out.md"
            analyzer.analyze("texto", out)
        finally:
            patcher.stop()

        content = out.read_text(encoding="utf-8")
        assert "ção" in content
        assert "ã" in content


# ---------------------------------------------------------------------------
# _analyze_chunked — chunk split and synthesis
# ---------------------------------------------------------------------------

class TestAnalyzeChunked:
    def test_number_of_ollama_calls_equals_chunks_plus_one(self, tmp_path: Path):
        # 3 chunks de CHUNK_SIZE + 1 synthesis = 4 chamadas
        text = "y" * (CHUNK_SIZE * 3)
        call_count = [0]

        def counting_chat(**kwargs):
            call_count[0] += 1
            return iter([make_chunk(f"partial_{call_count[0]}")])

        with patch("src.analyzer.ollama.Client") as mock_cls:
            mock_client = MagicMock()
            mock_cls.return_value = mock_client
            mock_client.chat.side_effect = counting_chat

            analyzer = Analyzer()
            analyzer._analyze_chunked(text)

        assert call_count[0] == 4  # 3 extraction + 1 synthesis

    def test_synthesis_prompt_contains_partial_analyses(self, tmp_path: Path):
        text = "z" * (CHUNK_SIZE * 2)
        received_prompts: list[str] = []

        def capturing_chat(**kwargs):
            msgs = kwargs.get("messages", [])
            for m in msgs:
                if m["role"] == "user":
                    received_prompts.append(m["content"])
            return iter([make_chunk("ok")])

        with patch("src.analyzer.ollama.Client") as mock_cls:
            mock_client = MagicMock()
            mock_cls.return_value = mock_client
            mock_client.chat.side_effect = capturing_chat

            analyzer = Analyzer()
            analyzer._analyze_chunked(text)

        # Último prompt deve ser o de síntese (menciona as análises parciais)
        assert len(received_prompts) == 3  # chunk1, chunk2, synthesis
        synthesis_prompt = received_prompts[-1]
        assert "Sintetize" in synthesis_prompt or "síntese" in synthesis_prompt.lower() or "Parte" in synthesis_prompt
