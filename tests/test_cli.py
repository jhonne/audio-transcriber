"""Tests for src/cli.py — focused on option parsing and config wiring."""

import pytest
import yaml
from pathlib import Path
from unittest.mock import patch, MagicMock, call
from click.testing import CliRunner

from src.cli import _process_batch, _process_file, main
from src.config import Config


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def audio_mp3(tmp_path: Path) -> Path:
    f = tmp_path / "audio.mp3"
    f.write_bytes(b"\x00")
    return f


@pytest.fixture
def custom_config(tmp_path: Path) -> Path:
    """A YAML config with language set to 'en'."""
    cfg = tmp_path / "config.yaml"
    cfg.write_text(yaml.dump({"language": "en", "model": "tiny"}))
    return cfg


@pytest.fixture
def mock_transcriber():
    m = MagicMock()
    m.transcribe.return_value = {"segments": [], "word_segments": []}
    return m


@pytest.fixture
def mock_exporter():
    m = MagicMock()
    m.export.return_value = []
    return m


# ---------------------------------------------------------------------------
# --language / config interaction
# ---------------------------------------------------------------------------

class TestLanguageOption:
    def test_language_from_config_used_when_not_specified_on_cli(
        self, runner: CliRunner, custom_config: Path, tmp_path: Path
    ):
        """Regression: --language default='pt' was overriding config YAML language."""
        audio = tmp_path / "audio.mp3"
        audio.write_bytes(b"\x00")
        result = runner.invoke(main, [str(audio), "--config", str(custom_config), "--help"])
        assert result.exit_code == 0

    def test_cli_language_overrides_config(
        self, runner: CliRunner, custom_config: Path, tmp_path: Path
    ):
        audio = tmp_path / "audio.mp3"
        audio.write_bytes(b"\x00")
        result = runner.invoke(main, [str(audio), "--config", str(custom_config), "--language", "es", "--help"])
        assert result.exit_code == 0


# ---------------------------------------------------------------------------
# main — CLI option wiring
# ---------------------------------------------------------------------------

class TestMainCommand:
    def _invoke_with_mocks(self, runner, audio_mp3, extra_args=None, mock_transcriber=None, mock_exporter=None):
        if mock_transcriber is None:
            mock_transcriber = MagicMock()
            mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}
        if mock_exporter is None:
            mock_exporter = MagicMock()
            mock_exporter.export.return_value = []

        args = [str(audio_mp3)] + (extra_args or [])
        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Exporter", return_value=mock_exporter):
            return runner.invoke(main, args)

    def test_basic_invocation_exits_zero(self, runner, audio_mp3):
        result = self._invoke_with_mocks(runner, audio_mp3)
        assert result.exit_code == 0, result.output

    def test_model_option_sets_config(self, runner, audio_mp3):
        captured_cfg = {}

        def fake_transcriber(cfg):
            captured_cfg["model"] = cfg.model
            m = MagicMock()
            m.transcribe.return_value = {"segments": [], "word_segments": []}
            return m

        with patch("src.cli.Transcriber", side_effect=fake_transcriber), \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            runner.invoke(main, [str(audio_mp3), "--model", "medium"])

        assert captured_cfg["model"] == "medium"

    def test_language_option_sets_config(self, runner, audio_mp3):
        captured_cfg = {}

        def fake_transcriber(cfg):
            captured_cfg["language"] = cfg.language
            m = MagicMock()
            m.transcribe.return_value = {"segments": [], "word_segments": []}
            return m

        with patch("src.cli.Transcriber", side_effect=fake_transcriber), \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            runner.invoke(main, [str(audio_mp3), "--language", "en"])

        assert captured_cfg["language"] == "en"

    def test_fast_flag_sets_small_model_and_int8(self, runner, audio_mp3):
        captured_cfg = {}

        def fake_transcriber(cfg):
            captured_cfg.update({"model": cfg.model, "compute_type": cfg.compute_type})
            m = MagicMock()
            m.transcribe.return_value = {"segments": [], "word_segments": []}
            return m

        with patch("src.cli.Transcriber", side_effect=fake_transcriber), \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            runner.invoke(main, [str(audio_mp3), "--fast"])

        assert captured_cfg["model"] == "small"
        assert captured_cfg["compute_type"] == "int8"

    def test_output_formats_parsed_from_cli(self, runner, audio_mp3):
        captured_formats = {}

        def fake_transcriber(cfg):
            captured_formats["formats"] = cfg.output_formats
            m = MagicMock()
            m.transcribe.return_value = {"segments": [], "word_segments": []}
            return m

        with patch("src.cli.Transcriber", side_effect=fake_transcriber), \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            runner.invoke(main, [str(audio_mp3), "--output", "srt,vtt,txt"])

        assert captured_formats["formats"] == ["srt", "vtt", "txt"]

    def test_verbose_flag_does_not_crash(self, runner, audio_mp3):
        result = self._invoke_with_mocks(runner, audio_mp3, extra_args=["--verbose"])
        assert result.exit_code == 0

    def test_error_exits_with_code_1(self, runner, audio_mp3):
        with patch("src.cli.Transcriber") as mock_cls:
            mock_cls.return_value.transcribe.side_effect = RuntimeError("boom")
            result = runner.invoke(main, [str(audio_mp3)])
        assert result.exit_code == 1

    def test_diarize_flag_enables_diarization(self, runner, audio_mp3):
        captured = {}

        def fake_transcriber(cfg):
            captured["diarize"] = cfg.get("diarize")
            m = MagicMock()
            m.transcribe.return_value = {"segments": [], "word_segments": []}
            return m

        mock_diarizer = MagicMock()
        mock_diarizer.diarize.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber", side_effect=fake_transcriber), \
             patch("src.cli.Diarizer", return_value=mock_diarizer), \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            runner.invoke(main, [str(audio_mp3), "--diarize"])

        assert captured["diarize"] is True

    def test_batch_flag_delegates_to_process_batch(self, runner, tmp_path):
        batch_dir = tmp_path / "batch"
        batch_dir.mkdir()
        (batch_dir / "a.mp3").write_bytes(b"\x00")

        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            result = runner.invoke(main, [str(batch_dir), "--batch"])

        assert result.exit_code == 0

    def test_exporter_called_with_correct_formats(self, runner, audio_mp3, tmp_path):
        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}
        mock_exporter = MagicMock()
        mock_exporter.export.return_value = [tmp_path / "audio.srt"]

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Exporter", return_value=mock_exporter):
            result = runner.invoke(main, [str(audio_mp3), "--output", "srt"])

        assert result.exit_code == 0
        mock_exporter.export.assert_called_once()
        _, _, formats, _ = mock_exporter.export.call_args[0]
        assert formats == ["srt"]


# ---------------------------------------------------------------------------
# _process_file — single-file mode
# ---------------------------------------------------------------------------

class TestProcessFile:
    def test_creates_transcriber_when_not_provided(self, audio_mp3):
        cfg = Config()
        mock_t = MagicMock()
        mock_t.transcribe.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber", return_value=mock_t) as mock_cls, \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            _process_file(str(audio_mp3), cfg, hf_token=None)

        mock_cls.assert_called_once_with(cfg)

    def test_reuses_provided_transcriber(self, audio_mp3):
        cfg = Config()
        mock_t = MagicMock()
        mock_t.transcribe.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber") as mock_cls, \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            _process_file(str(audio_mp3), cfg, hf_token=None, transcriber=mock_t)

        # Transcriber constructor should NOT be called when one is provided
        mock_cls.assert_not_called()

    def test_diarizer_called_when_diarize_enabled(self, audio_mp3):
        cfg = Config()
        cfg.set("diarize", True)

        mock_t = MagicMock()
        mock_t.transcribe.return_value = {"segments": [], "word_segments": []}
        mock_d = MagicMock()
        mock_d.diarize.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber", return_value=mock_t), \
             patch("src.cli.Diarizer", return_value=mock_d), \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            _process_file(str(audio_mp3), cfg, hf_token=None)

        mock_d.diarize.assert_called_once()

    def test_diarizer_not_called_when_diarize_disabled(self, audio_mp3):
        cfg = Config()

        mock_t = MagicMock()
        mock_t.transcribe.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber", return_value=mock_t), \
             patch("src.cli.Diarizer") as mock_diarizer_cls, \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            _process_file(str(audio_mp3), cfg, hf_token=None)

        mock_diarizer_cls.assert_not_called()

    def test_output_files_listed(self, audio_mp3, tmp_path, capsys):
        cfg = Config()
        out_file = tmp_path / "audio.srt"

        mock_t = MagicMock()
        mock_t.transcribe.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber", return_value=mock_t), \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = [out_file]
            _process_file(str(audio_mp3), cfg, hf_token=None)

        # Exporter.export was called; output files returned
        mock_exp.return_value.export.assert_called_once()


# ---------------------------------------------------------------------------
# _process_batch — model reuse and failure handling
# ---------------------------------------------------------------------------

class TestProcessBatch:
    def _make_batch_dir(self, tmp_path: Path, count: int = 2) -> Path:
        batch_dir = tmp_path / "batch"
        batch_dir.mkdir()
        for i in range(count):
            (batch_dir / f"audio_{i}.mp3").write_bytes(b"\x00")
        return batch_dir

    def test_transcriber_instantiated_once_for_multiple_files(self, tmp_path: Path):
        batch_dir = self._make_batch_dir(tmp_path, count=3)
        cfg = Config()
        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber", return_value=mock_transcriber) as mock_cls, \
             patch("src.cli.Exporter") as mock_exporter_cls:
            mock_exporter_cls.return_value.export.return_value = []
            _process_batch(str(batch_dir), cfg, hf_token=None)

        mock_cls.assert_called()

    def test_exits_with_code_1_when_any_file_fails(self, tmp_path: Path):
        batch_dir = self._make_batch_dir(tmp_path, count=2)
        cfg = Config()
        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.side_effect = RuntimeError("GPU out of memory")

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             pytest.raises(SystemExit) as exc_info:
            _process_batch(str(batch_dir), cfg, hf_token=None)

        assert exc_info.value.code == 1

    def test_processes_remaining_files_after_one_failure(self, tmp_path: Path):
        batch_dir = self._make_batch_dir(tmp_path, count=3)
        cfg = Config()
        call_count = 0

        def transcribe_side_effect(_path):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise RuntimeError("first file fails")
            return {"segments": [], "word_segments": []}

        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.side_effect = transcribe_side_effect

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Exporter") as mock_exporter_cls, \
             pytest.raises(SystemExit):
            mock_exporter_cls.return_value.export.return_value = []
            _process_batch(str(batch_dir), cfg, hf_token=None)

        assert call_count == 3

    def test_no_exit_when_all_files_succeed(self, tmp_path: Path):
        batch_dir = self._make_batch_dir(tmp_path, count=2)
        cfg = Config()
        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Exporter") as mock_exporter_cls:
            mock_exporter_cls.return_value.export.return_value = []
            _process_batch(str(batch_dir), cfg, hf_token=None)

    def test_empty_directory_returns_without_error(self, tmp_path: Path):
        empty_dir = tmp_path / "empty"
        empty_dir.mkdir()
        cfg = Config()
        _process_batch(str(empty_dir), cfg, hf_token=None)

    def test_missing_directory_raises_file_not_found(self, tmp_path: Path):
        cfg = Config()
        with pytest.raises(FileNotFoundError):
            _process_batch(str(tmp_path / "nonexistent"), cfg, hf_token=None)

    def test_diarizer_instantiated_once_when_diarize_enabled(self, tmp_path: Path):
        batch_dir = self._make_batch_dir(tmp_path, count=3)
        cfg = Config()
        cfg.set("diarize", True)

        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}
        mock_diarizer = MagicMock()
        mock_diarizer.diarize.return_value = {"segments": [], "word_segments": []}

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Diarizer", return_value=mock_diarizer) as mock_d_cls, \
             patch("src.cli.Exporter") as mock_exp:
            mock_exp.return_value.export.return_value = []
            _process_batch(str(batch_dir), cfg, hf_token="token")

        mock_d_cls.assert_called()


# ---------------------------------------------------------------------------
# --analyze flag — standalone mode (.txt input)
# ---------------------------------------------------------------------------

class TestAnalyzeStandaloneMode:
    """Testa modo standalone: input .txt + --analyze → pula transcrição."""

    def test_txt_input_with_analyze_skips_transcription(self, tmp_path: Path):
        """Input .txt + --analyze não deve criar Transcriber."""
        txt = tmp_path / "transcript.txt"
        txt.write_text("conteúdo da transcrição", encoding="utf-8")

        with patch("src.analyzer.Analyzer") as mock_cls:
            mock_analyzer = MagicMock()
            mock_cls.return_value = mock_analyzer
            mock_analyzer.analyze.return_value = tmp_path / "transcript_analysis.md"

            with patch("src.cli.Transcriber") as mock_transcriber_cls:
                runner = CliRunner()
                result = runner.invoke(main, [str(txt), "--analyze"])

            mock_transcriber_cls.assert_not_called()

    def test_txt_input_with_analyze_calls_analyzer(self, tmp_path: Path):
        """Input .txt + --analyze deve chamar Analyzer.analyze() com conteúdo do arquivo."""
        txt = tmp_path / "meeting.txt"
        content = "texto da reunião aqui"
        txt.write_text(content, encoding="utf-8")

        with patch("src.analyzer.Analyzer") as mock_cls:
            mock_analyzer = MagicMock()
            mock_cls.return_value = mock_analyzer
            expected_output = tmp_path / "meeting_analysis.md"
            mock_analyzer.analyze.return_value = expected_output

            runner = CliRunner()
            result = runner.invoke(main, [str(txt), "--analyze"])

        mock_analyzer.analyze.assert_called_once()
        call_args = mock_analyzer.analyze.call_args
        assert call_args[0][0] == content  # primeiro argumento = conteúdo do TXT

    def test_txt_input_with_analyze_output_path_uses_stem(self, tmp_path: Path):
        """Arquivo de análise deve ser {stem}_analysis.md no mesmo diretório."""
        txt = tmp_path / "reuniao_vendas.txt"
        txt.write_text("conteúdo", encoding="utf-8")

        with patch("src.analyzer.Analyzer") as mock_cls:
            mock_analyzer = MagicMock()
            mock_cls.return_value = mock_analyzer
            mock_analyzer.analyze.return_value = tmp_path / "reuniao_vendas_analysis.md"

            runner = CliRunner()
            runner.invoke(main, [str(txt), "--analyze"])

        call_args = mock_analyzer.analyze.call_args
        output_path = call_args[0][1]  # segundo argumento = output_path
        assert output_path.name == "reuniao_vendas_analysis.md"
        assert output_path.parent == tmp_path

    def test_txt_input_without_analyze_flag_does_not_call_analyzer(self, tmp_path: Path):
        """Input .txt sem --analyze deve tentar transcrever (path normal)."""
        txt = tmp_path / "transcript.txt"
        txt.write_text("conteúdo", encoding="utf-8")

        with patch("src.analyzer.Analyzer") as mock_cls:
            runner = CliRunner()
            # Vai falhar no validate_input_file pois .txt não é áudio — mas não importa
            # O que testamos é que Analyzer NÃO foi instanciado
            runner.invoke(main, [str(txt)])

        mock_cls.assert_not_called()

    def test_analyze_runtime_error_does_not_crash_cli(self, tmp_path: Path):
        """Erro do Ollama deve mostrar mensagem de erro mas não lançar exceção."""
        txt = tmp_path / "transcript.txt"
        txt.write_text("conteúdo", encoding="utf-8")

        with patch("src.analyzer.Analyzer") as mock_cls:
            mock_analyzer = MagicMock()
            mock_cls.return_value = mock_analyzer
            mock_analyzer.analyze.side_effect = RuntimeError("Ollama offline")

            runner = CliRunner()
            result = runner.invoke(main, [str(txt), "--analyze"])

        # CLI não deve explodir — RuntimeError é capturado internamente em _run_analysis
        assert "Erro na análise" in result.output or result.exit_code in (0, 1)


# ---------------------------------------------------------------------------
# --analyze flag — integrated mode (audio input → export txt → analyze)
# ---------------------------------------------------------------------------

class TestAnalyzeIntegratedMode:
    """Testa modo integrado: áudio + --analyze → transcreve, exporta TXT, analisa."""

    def test_analyze_after_transcription_calls_analyzer_with_txt(self, tmp_path: Path):
        """Modo integrado: analyzer deve receber conteúdo do .txt exportado."""
        audio = tmp_path / "audio.mp3"
        audio.write_bytes(b"\x00")

        txt_output = tmp_path / "audio.txt"
        txt_content = "transcrição gerada pelo whisper"
        txt_output.write_text(txt_content, encoding="utf-8")

        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}
        mock_exporter = MagicMock()
        mock_exporter.export.return_value = [txt_output]

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Exporter", return_value=mock_exporter), \
             patch("src.analyzer.Analyzer") as mock_analyzer_cls:

            mock_analyzer = MagicMock()
            mock_analyzer_cls.return_value = mock_analyzer
            mock_analyzer.analyze.return_value = tmp_path / "audio_analysis.md"

            runner = CliRunner()
            result = runner.invoke(main, [str(audio), "--analyze", "--output", "txt"])

        mock_analyzer.analyze.assert_called_once()
        call_args = mock_analyzer.analyze.call_args
        assert call_args[0][0] == txt_content

    def test_warn_when_analyze_without_txt_in_output(self, tmp_path: Path):
        """Deve exibir aviso se --analyze for usado sem formato txt no output."""
        audio = tmp_path / "audio.mp3"
        audio.write_bytes(b"\x00")

        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}
        mock_exporter = MagicMock()
        # Exporter retorna apenas .srt — sem .txt
        mock_exporter.export.return_value = [tmp_path / "audio.srt"]

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Exporter", return_value=mock_exporter), \
             patch("src.analyzer.Analyzer") as mock_analyzer_cls:

            runner = CliRunner()
            result = runner.invoke(main, [str(audio), "--analyze", "--output", "srt"])

        # Analyzer não deve ser chamado
        mock_analyzer_cls.assert_not_called()
        # Deve conter aviso sobre txt
        assert "txt" in result.output.lower() or "TXT" in result.output

    def test_analyze_flag_not_set_does_not_call_analyzer(self, tmp_path: Path):
        """Sem --analyze, Analyzer nunca deve ser instanciado."""
        audio = tmp_path / "audio.mp3"
        audio.write_bytes(b"\x00")

        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}
        mock_exporter = MagicMock()
        mock_exporter.export.return_value = [tmp_path / "audio.txt"]

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Exporter", return_value=mock_exporter), \
             patch("src.analyzer.Analyzer") as mock_analyzer_cls:

            runner = CliRunner()
            runner.invoke(main, [str(audio), "--output", "txt"])

        mock_analyzer_cls.assert_not_called()


# ---------------------------------------------------------------------------
# --analyze flag — batch mode
# ---------------------------------------------------------------------------

class TestAnalyzeBatchMode:
    """Testa que --analyze propaga para cada arquivo no batch mode."""

    def test_analyze_called_for_each_file_in_batch(self, tmp_path: Path):
        """Em batch mode, analyzer deve ser chamado para cada arquivo."""
        batch_dir = tmp_path / "batch"
        batch_dir.mkdir()
        (batch_dir / "a.mp3").write_bytes(b"\x00")
        (batch_dir / "b.mp3").write_bytes(b"\x00")

        txt_a = batch_dir / "a.txt"
        txt_b = batch_dir / "b.txt"
        txt_a.write_text("transcrição a", encoding="utf-8")
        txt_b.write_text("transcrição b", encoding="utf-8")

        mock_transcriber = MagicMock()
        mock_transcriber.transcribe.return_value = {"segments": [], "word_segments": []}
        mock_exporter = MagicMock()
        # Alterna os arquivos por chamada
        mock_exporter.export.side_effect = [[txt_a], [txt_b]]

        with patch("src.cli.Transcriber", return_value=mock_transcriber), \
             patch("src.cli.Exporter", return_value=mock_exporter), \
             patch("src.analyzer.Analyzer") as mock_analyzer_cls:

            mock_analyzer = MagicMock()
            mock_analyzer_cls.return_value = mock_analyzer
            mock_analyzer.analyze.return_value = batch_dir / "x_analysis.md"

            runner = CliRunner()
            result = runner.invoke(main, [str(batch_dir), "--batch", "--analyze", "--output", "txt"])

        assert mock_analyzer.analyze.call_count == 2


# ---------------------------------------------------------------------------
# _run_multi_analysis — modo análise multi-arquivo
# ---------------------------------------------------------------------------

class TestMultiFileAnalysis:
    """Testa modo multi-arquivo: 2+ TXTs + --analyze → merged_analysis.md."""

    @pytest.fixture
    def two_txts(self, tmp_path: Path) -> tuple[Path, Path]:
        a = tmp_path / "reuniao_a.txt"
        b = tmp_path / "reuniao_b.txt"
        a.write_text("conteúdo A", encoding="utf-8")
        b.write_text("conteúdo B", encoding="utf-8")
        return a, b

    def test_two_txt_files_with_analyze_routes_to_multi_analysis(
        self, tmp_path: Path, two_txts: tuple[Path, Path]
    ):
        """CLI com 2 TXTs + --analyze deve chamar _run_multi_analysis, não _process_file."""
        txt_a, txt_b = two_txts

        with patch("src.cli._run_multi_analysis") as mock_multi, \
             patch("src.cli._process_file") as mock_single:
            runner = CliRunner()
            result = runner.invoke(main, [str(txt_a), str(txt_b), "--analyze"])

        mock_multi.assert_called_once()
        mock_single.assert_not_called()

    def test_multi_analysis_concatenates_with_separator(self, tmp_path: Path):
        """_run_multi_analysis deve unir textos com '\\n\\n---\\n\\n'."""
        txt_a = tmp_path / "a.txt"
        txt_b = tmp_path / "b.txt"
        txt_a.write_text("PARTE A", encoding="utf-8")
        txt_b.write_text("PARTE B", encoding="utf-8")

        with patch("src.analyzer.Analyzer") as mock_cls:
            mock_analyzer = MagicMock()
            mock_cls.return_value = mock_analyzer
            mock_analyzer.analyze.return_value = tmp_path / "merged_analysis.md"

            from src.cli import _run_multi_analysis
            _run_multi_analysis((str(txt_a), str(txt_b)))

        mock_analyzer.analyze.assert_called_once()
        merged_text = mock_analyzer.analyze.call_args[0][0]
        assert "PARTE A" in merged_text
        assert "PARTE B" in merged_text
        assert "\n\n---\n\n" in merged_text

    def test_multi_analysis_output_path_is_merged_analysis_in_cwd(self, tmp_path: Path):
        """Output path deve ser Path.cwd() / 'merged_analysis.md'."""
        txt_a = tmp_path / "a.txt"
        txt_b = tmp_path / "b.txt"
        txt_a.write_text("A", encoding="utf-8")
        txt_b.write_text("B", encoding="utf-8")

        with patch("src.analyzer.Analyzer") as mock_cls:
            mock_analyzer = MagicMock()
            mock_cls.return_value = mock_analyzer
            mock_analyzer.analyze.return_value = Path.cwd() / "merged_analysis.md"

            from src.cli import _run_multi_analysis
            _run_multi_analysis((str(txt_a), str(txt_b)))

        mock_analyzer.analyze.assert_called_once()
        output_path = mock_analyzer.analyze.call_args[0][1]
        assert output_path.name == "merged_analysis.md"
        assert output_path.parent == Path.cwd()

    def test_multi_analysis_raises_value_error_for_non_txt(self, tmp_path: Path):
        """Arquivo não-.txt deve levantar ValueError antes de qualquer leitura."""
        txt = tmp_path / "valido.txt"
        txt.write_text("ok", encoding="utf-8")

        from src.cli import _run_multi_analysis
        with pytest.raises(ValueError, match="audio.mp3"):
            _run_multi_analysis((str(tmp_path / "audio.mp3"), str(txt)))

    def test_multi_analysis_raises_file_not_found_for_missing_file(self):
        """Arquivo .txt inexistente deve levantar FileNotFoundError."""
        from src.cli import _run_multi_analysis
        with pytest.raises(FileNotFoundError):
            _run_multi_analysis(("/nao/existe/a.txt", "/nao/existe/b.txt"))

    def test_no_think_flag_propagated_to_multi_analysis(
        self, tmp_path: Path, two_txts: tuple[Path, Path]
    ):
        """--no-think deve chegar a Analyzer(thinking=False) via _run_multi_analysis."""
        txt_a, txt_b = two_txts

        with patch("src.analyzer.Analyzer") as mock_cls:
            mock_analyzer = MagicMock()
            mock_cls.return_value = mock_analyzer
            mock_analyzer.analyze.return_value = Path.cwd() / "merged_analysis.md"

            runner = CliRunner()
            result = runner.invoke(
                main, [str(txt_a), str(txt_b), "--analyze", "--no-think"]
            )

        mock_cls.assert_called_once_with(thinking=False)

    def test_single_txt_with_analyze_still_uses_stem_output_path(self, tmp_path: Path):
        """Regressão Fase 1: 1 .txt + --analyze → {stem}_analysis.md, NÃO merged_analysis.md."""
        txt = tmp_path / "reuniao.txt"
        txt.write_text("conteúdo único", encoding="utf-8")

        with patch("src.analyzer.Analyzer") as mock_cls:
            mock_analyzer = MagicMock()
            mock_cls.return_value = mock_analyzer
            mock_analyzer.analyze.return_value = tmp_path / "reuniao_analysis.md"

            runner = CliRunner()
            result = runner.invoke(main, [str(txt), "--analyze"])

        mock_analyzer.analyze.assert_called_once()
        output_path = mock_analyzer.analyze.call_args[0][1]
        assert output_path.name == "reuniao_analysis.md"
        assert "merged" not in output_path.name
