"""Tests for src/exporter.py"""

import csv
import json
import pytest
from pathlib import Path

from src.exporter import Exporter


@pytest.fixture
def exporter() -> Exporter:
    return Exporter()


@pytest.fixture
def minimal_result() -> dict:
    return {
        "segments": [
            {"start": 0.0, "end": 2.5, "text": " Hello world", "speaker": "SPEAKER_00"},
            {"start": 2.5, "end": 5.0, "text": " Goodbye", "speaker": "SPEAKER_01"},
        ],
        "word_segments": [],
    }


@pytest.fixture
def result_with_words() -> dict:
    return {
        "segments": [
            {"start": 0.0, "end": 2.5, "text": " Hello world"},
        ],
        "word_segments": [
            {"start": 0.0, "end": 0.5, "word": "Hello", "speaker": "SPEAKER_00", "score": 0.99},
            {"start": 0.6, "end": 1.0, "word": "world", "speaker": "SPEAKER_00", "score": 0.97},
        ],
    }


# ---------------------------------------------------------------------------
# _format_srt_time
# ---------------------------------------------------------------------------

class TestFormatSrtTime:
    def test_zero_seconds(self):
        assert Exporter._format_srt_time(0.0) == "00:00:00,000"

    def test_milliseconds_precision(self):
        assert Exporter._format_srt_time(0.5) == "00:00:00,500"
        assert Exporter._format_srt_time(0.123) == "00:00:00,123"

    def test_minutes(self):
        assert Exporter._format_srt_time(90.0) == "00:01:30,000"

    def test_hours(self):
        assert Exporter._format_srt_time(3661.0) == "01:01:01,000"

    def test_full_example(self):
        assert Exporter._format_srt_time(3723.456) == "01:02:03,456"

    def test_uses_comma_as_separator(self):
        result = Exporter._format_srt_time(1.0)
        assert "," in result
        assert "." not in result


# ---------------------------------------------------------------------------
# _format_vtt_time
# ---------------------------------------------------------------------------

class TestFormatVttTime:
    def test_zero_seconds(self):
        assert Exporter._format_vtt_time(0.0) == "00:00:00.000"

    def test_milliseconds_precision(self):
        assert Exporter._format_vtt_time(0.5) == "00:00:00.500"

    def test_minutes(self):
        assert Exporter._format_vtt_time(90.0) == "00:01:30.000"

    def test_hours(self):
        assert Exporter._format_vtt_time(3661.0) == "01:01:01.000"

    def test_uses_dot_as_separator(self):
        result = Exporter._format_vtt_time(1.0)
        assert "." in result
        assert "," not in result

    def test_srt_and_vtt_differ_only_in_separator(self):
        srt = Exporter._format_srt_time(1.234)
        vtt = Exporter._format_vtt_time(1.234)
        assert srt.replace(",", ".") == vtt


# ---------------------------------------------------------------------------
# _export_srt
# ---------------------------------------------------------------------------

class TestExportSrt:
    def test_creates_srt_file(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_srt(minimal_result, audio_file, str(tmp_path))
        assert out.suffix == ".srt"
        assert out.exists()

    def test_srt_content_structure(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_srt(minimal_result, audio_file, str(tmp_path))
        content = out.read_text()
        assert "1\n" in content
        assert "-->" in content

    def test_speaker_label_included(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_srt(minimal_result, audio_file, str(tmp_path))
        content = out.read_text()
        assert "[SPEAKER_00]" in content
        assert "[SPEAKER_01]" in content

    def test_no_speaker_when_absent(self, exporter, tmp_path, audio_file):
        result = {"segments": [{"start": 0.0, "end": 1.0, "text": " Hi"}]}
        out = exporter._export_srt(result, audio_file, str(tmp_path))
        content = out.read_text()
        assert "[" not in content

    def test_empty_segments(self, exporter, tmp_path, audio_file):
        out = exporter._export_srt({"segments": []}, audio_file, str(tmp_path))
        assert out.read_text() == ""


# ---------------------------------------------------------------------------
# _export_vtt
# ---------------------------------------------------------------------------

class TestExportVtt:
    def test_creates_vtt_file(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_vtt(minimal_result, audio_file, str(tmp_path))
        assert out.suffix == ".vtt"
        assert out.exists()

    def test_starts_with_webvtt_header(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_vtt(minimal_result, audio_file, str(tmp_path))
        assert out.read_text().startswith("WEBVTT")

    def test_timestamps_use_dot_separator(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_vtt(minimal_result, audio_file, str(tmp_path))
        lines = out.read_text().splitlines()
        timestamp_line = next(l for l in lines if "-->" in l)
        assert "." in timestamp_line
        assert "," not in timestamp_line


# ---------------------------------------------------------------------------
# _export_json
# ---------------------------------------------------------------------------

class TestExportJson:
    def test_creates_json_file(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_json(minimal_result, audio_file, str(tmp_path))
        assert out.suffix == ".json"
        assert out.exists()

    def test_json_is_valid_and_contains_segments(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_json(minimal_result, audio_file, str(tmp_path))
        data = json.loads(out.read_text())
        assert "segments" in data
        assert len(data["segments"]) == 2

    def test_source_file_path_in_json(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_json(minimal_result, audio_file, str(tmp_path))
        data = json.loads(out.read_text())
        assert str(audio_file) in data["source_file"]

    def test_word_segments_included(self, exporter, result_with_words, tmp_path, audio_file):
        out = exporter._export_json(result_with_words, audio_file, str(tmp_path))
        data = json.loads(out.read_text())
        assert len(data["word_segments"]) == 2

    def test_non_ascii_characters_preserved(self, exporter, tmp_path, audio_file):
        result = {"segments": [{"start": 0.0, "end": 1.0, "text": " Olá mundo", "speaker": ""}]}
        out = exporter._export_json(result, audio_file, str(tmp_path))
        assert "Olá mundo" in out.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# _export_txt
# ---------------------------------------------------------------------------

class TestExportTxt:
    def test_creates_txt_file(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_txt(minimal_result, audio_file, str(tmp_path))
        assert out.suffix == ".txt"
        assert out.exists()

    def test_speaker_headers_written_on_change(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_txt(minimal_result, audio_file, str(tmp_path))
        content = out.read_text()
        assert "[SPEAKER_00]" in content
        assert "[SPEAKER_01]" in content

    def test_no_duplicate_speaker_header(self, exporter, tmp_path, audio_file):
        result = {
            "segments": [
                {"start": 0.0, "end": 1.0, "text": " First", "speaker": "SPEAKER_00"},
                {"start": 1.0, "end": 2.0, "text": " Second", "speaker": "SPEAKER_00"},
            ]
        }
        out = exporter._export_txt(result, audio_file, str(tmp_path))
        assert out.read_text().count("[SPEAKER_00]") == 1


# ---------------------------------------------------------------------------
# _export_csv
# ---------------------------------------------------------------------------

class TestExportCsv:
    def test_creates_csv_file(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_csv(minimal_result, audio_file, str(tmp_path))
        assert out.suffix == ".csv"
        assert out.exists()

    def test_csv_header_row(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_csv(minimal_result, audio_file, str(tmp_path))
        with open(out) as f:
            reader = csv.DictReader(f)
            assert set(reader.fieldnames) == {"start", "end", "speaker", "text", "confidence"}

    def test_segment_level_rows_when_no_words(self, exporter, minimal_result, tmp_path, audio_file):
        out = exporter._export_csv(minimal_result, audio_file, str(tmp_path))
        with open(out) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 2

    def test_word_level_rows_when_words_present(self, exporter, result_with_words, tmp_path, audio_file):
        out = exporter._export_csv(result_with_words, audio_file, str(tmp_path))
        with open(out) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 2
        assert rows[0]["text"] == "Hello"


# ---------------------------------------------------------------------------
# export dispatcher
# ---------------------------------------------------------------------------

class TestExportDispatcher:
    def test_multiple_formats_produced(self, exporter, minimal_result, tmp_path, audio_file):
        paths = exporter.export(minimal_result, audio_file, ["srt", "json"], str(tmp_path))
        assert len(paths) == 2
        suffixes = {p.suffix for p in paths}
        assert suffixes == {".srt", ".json"}

    def test_unsupported_format_skipped(self, exporter, minimal_result, tmp_path, audio_file):
        paths = exporter.export(minimal_result, audio_file, ["srt", "xml"], str(tmp_path))
        assert len(paths) == 1
        assert paths[0].suffix == ".srt"

    def test_formats_case_insensitive(self, exporter, minimal_result, tmp_path, audio_file):
        paths = exporter.export(minimal_result, audio_file, ["SRT", "JSON"], str(tmp_path))
        assert len(paths) == 2

    def test_all_five_formats(self, exporter, minimal_result, tmp_path, audio_file):
        paths = exporter.export(minimal_result, audio_file, ["srt", "vtt", "json", "txt", "csv"], str(tmp_path))
        assert len(paths) == 5
