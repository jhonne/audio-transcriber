"""Tests for src/utils.py"""

import pytest
from pathlib import Path
from unittest.mock import patch

from src.utils import (
    detect_device,
    get_compute_type,
    validate_input_file,
    find_audio_files,
    get_output_path,
    AUDIO_FORMATS,
    VIDEO_FORMATS,
    ALL_FORMATS,
)


# ---------------------------------------------------------------------------
# detect_device
# ---------------------------------------------------------------------------

class TestDetectDevice:
    def test_cpu_preference_always_returns_cpu(self):
        assert detect_device("cpu") == "cpu"

    def test_auto_returns_cuda_when_available(self):
        with patch("src.utils.torch.cuda.is_available", return_value=True), \
             patch("src.utils.torch.cuda.get_device_name", return_value="RTX 3090"), \
             patch("src.utils.torch.cuda.get_device_properties") as mock_props:
            mock_props.return_value.total_memory = 24 * 1024 ** 3
            assert detect_device("auto") == "cuda"

    def test_auto_returns_cpu_when_no_cuda(self):
        with patch("src.utils.torch.cuda.is_available", return_value=False):
            assert detect_device("auto") == "cpu"

    def test_cuda_preference_falls_back_to_cpu_when_unavailable(self):
        with patch("src.utils.torch.cuda.is_available", return_value=False):
            assert detect_device("cuda") == "cpu"

    def test_cuda_preference_returns_cuda_when_available(self):
        with patch("src.utils.torch.cuda.is_available", return_value=True), \
             patch("src.utils.torch.cuda.get_device_name", return_value="A100"), \
             patch("src.utils.torch.cuda.get_device_properties") as mock_props:
            mock_props.return_value.total_memory = 40 * 1024 ** 3
            assert detect_device("cuda") == "cuda"


# ---------------------------------------------------------------------------
# get_compute_type
# ---------------------------------------------------------------------------

class TestGetComputeType:
    def test_explicit_type_returned_unchanged(self):
        assert get_compute_type("cuda", "float16") == "float16"
        assert get_compute_type("cpu", "int8") == "int8"

    def test_auto_on_cuda_returns_int8_float16(self):
        assert get_compute_type("cuda", "auto") == "int8_float16"

    def test_auto_on_cpu_returns_int8(self):
        assert get_compute_type("cpu", "auto") == "int8"

    def test_default_compute_type_is_auto(self):
        assert get_compute_type("cpu") == "int8"
        assert get_compute_type("cuda") == "int8_float16"


# ---------------------------------------------------------------------------
# validate_input_file
# ---------------------------------------------------------------------------

class TestValidateInputFile:
    def test_returns_path_for_valid_audio_file(self, tmp_path: Path):
        f = tmp_path / "recording.mp3"
        f.write_bytes(b"\x00")
        result = validate_input_file(str(f))
        assert result == f
        assert isinstance(result, Path)

    def test_accepts_video_formats(self, tmp_path: Path):
        f = tmp_path / "clip.mp4"
        f.write_bytes(b"\x00")
        assert validate_input_file(str(f)) == f

    def test_raises_file_not_found(self, tmp_path: Path):
        with pytest.raises(FileNotFoundError, match="File not found"):
            validate_input_file(str(tmp_path / "missing.mp3"))

    def test_raises_value_error_for_unsupported_extension(self, tmp_path: Path):
        f = tmp_path / "document.pdf"
        f.write_bytes(b"\x00")
        with pytest.raises(ValueError, match="Unsupported format"):
            validate_input_file(str(f))

    @pytest.mark.parametrize("ext", sorted(AUDIO_FORMATS | VIDEO_FORMATS))
    def test_all_supported_formats_pass(self, tmp_path: Path, ext: str):
        f = tmp_path / f"file{ext}"
        f.write_bytes(b"\x00")
        assert validate_input_file(str(f)) == f


# ---------------------------------------------------------------------------
# find_audio_files
# ---------------------------------------------------------------------------

class TestFindAudioFiles:
    def test_finds_audio_files_recursively(self, tmp_path: Path):
        sub = tmp_path / "sub"
        sub.mkdir()
        (tmp_path / "a.mp3").write_bytes(b"\x00")
        (sub / "b.wav").write_bytes(b"\x00")
        result = find_audio_files(str(tmp_path))
        stems = {p.name for p in result}
        assert "a.mp3" in stems
        assert "b.wav" in stems

    def test_ignores_unsupported_extensions(self, tmp_path: Path):
        (tmp_path / "doc.pdf").write_bytes(b"\x00")
        result = find_audio_files(str(tmp_path))
        assert result == []

    def test_raises_not_a_directory_for_file(self, tmp_path: Path):
        f = tmp_path / "file.mp3"
        f.write_bytes(b"\x00")
        with pytest.raises(NotADirectoryError):
            find_audio_files(str(f))

    def test_returns_sorted_list(self, tmp_path: Path):
        (tmp_path / "z.mp3").write_bytes(b"\x00")
        (tmp_path / "a.mp3").write_bytes(b"\x00")
        result = find_audio_files(str(tmp_path))
        assert result == sorted(result)

    def test_no_duplicates_from_case_variants(self, tmp_path: Path):
        (tmp_path / "audio.mp3").write_bytes(b"\x00")
        result = find_audio_files(str(tmp_path))
        assert len(result) == len(set(result))


# ---------------------------------------------------------------------------
# get_output_path
# ---------------------------------------------------------------------------

class TestGetOutputPath:
    def test_default_places_output_next_to_input(self, tmp_path: Path):
        input_path = tmp_path / "recording.mp3"
        result = get_output_path(input_path, extension=".srt")
        assert result == tmp_path / "recording.srt"

    def test_custom_output_dir_used(self, tmp_path: Path):
        input_path = tmp_path / "recording.mp3"
        out_dir = tmp_path / "output"
        result = get_output_path(input_path, output_dir=str(out_dir), extension=".srt")
        assert result == out_dir / "recording.srt"

    def test_custom_output_dir_created_if_missing(self, tmp_path: Path):
        input_path = tmp_path / "recording.mp3"
        out_dir = tmp_path / "new" / "nested"
        get_output_path(input_path, output_dir=str(out_dir), extension=".srt")
        assert out_dir.is_dir()

    def test_stem_preserved_for_various_extensions(self, tmp_path: Path):
        input_path = tmp_path / "my.meeting.recording.mp3"
        for ext in (".srt", ".vtt", ".json", ".txt", ".csv"):
            result = get_output_path(input_path, extension=ext)
            assert result.suffix == ext
            assert result.stem == "my.meeting.recording"

    def test_no_output_dir_does_not_create_directories(self, tmp_path: Path):
        input_path = tmp_path / "recording.mp3"
        before = list(tmp_path.iterdir())
        get_output_path(input_path, extension=".srt")
        assert list(tmp_path.iterdir()) == before


# ---------------------------------------------------------------------------
# format set sanity
# ---------------------------------------------------------------------------

class TestFormatSets:
    def test_all_formats_is_union_of_audio_and_video(self):
        assert ALL_FORMATS == AUDIO_FORMATS | VIDEO_FORMATS

    def test_no_overlap_between_audio_and_video(self):
        assert AUDIO_FORMATS.isdisjoint(VIDEO_FORMATS)

    def test_all_extensions_start_with_dot(self):
        for ext in ALL_FORMATS:
            assert ext.startswith(".")
