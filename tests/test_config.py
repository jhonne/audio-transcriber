"""Tests for src/config.py"""

import pytest
import yaml
from pathlib import Path

from src.config import Config


# ---------------------------------------------------------------------------
# Default loading
# ---------------------------------------------------------------------------

class TestConfigDefaults:
    def test_loads_without_args(self):
        cfg = Config()
        assert isinstance(cfg, Config)

    def test_default_model(self):
        assert Config().model == "small"

    def test_default_language(self):
        assert Config().language == "pt"

    def test_default_device(self):
        assert Config().device == "auto"

    def test_default_compute_type(self):
        assert Config().compute_type == "int8_float16"

    def test_default_batch_size(self):
        assert Config().batch_size == 8

    def test_default_diarize_is_false(self):
        assert Config().diarize is False

    def test_default_output_formats(self):
        assert Config().output_formats == ["txt"]

    def test_default_output_dir_is_none(self):
        assert Config().output_dir is None

    def test_default_log_level(self):
        assert Config().log_level == "INFO"

    def test_default_speakers_are_none(self):
        cfg = Config()
        assert cfg.min_speakers is None
        assert cfg.max_speakers is None


# ---------------------------------------------------------------------------
# Custom config loading
# ---------------------------------------------------------------------------

class TestCustomConfig:
    def test_loads_custom_yaml(self, tmp_path: Path):
        cfg_file = tmp_path / "custom.yaml"
        cfg_file.write_text("model: large-v2\nlanguage: en\n")
        cfg = Config(str(cfg_file))
        assert cfg.model == "large-v2"
        assert cfg.language == "en"

    def test_custom_overrides_defaults(self, tmp_path: Path):
        cfg_file = tmp_path / "custom.yaml"
        cfg_file.write_text("batch_size: 16\n")
        cfg = Config(str(cfg_file))
        assert cfg.batch_size == 16

    def test_unspecified_keys_retain_defaults(self, tmp_path: Path):
        cfg_file = tmp_path / "custom.yaml"
        cfg_file.write_text("model: medium\n")
        cfg = Config(str(cfg_file))
        # Only model is overridden; everything else stays default
        assert cfg.language == "pt"
        assert cfg.device == "auto"

    def test_raises_on_missing_config_file(self):
        with pytest.raises(FileNotFoundError):
            Config("/nonexistent/path/config.yaml")

    def test_empty_yaml_file_uses_defaults(self, tmp_path: Path):
        cfg_file = tmp_path / "empty.yaml"
        cfg_file.write_text("")
        cfg = Config(str(cfg_file))
        assert cfg.model == "small"

    def test_all_keys_overridable(self, tmp_path: Path):
        overrides = {
            "model": "tiny",
            "language": "es",
            "device": "cpu",
            "compute_type": "float16",
            "batch_size": 4,
            "diarize": True,
            "min_speakers": 2,
            "max_speakers": 5,
            "output_formats": ["txt"],
            "output_dir": "/tmp/out",
            "log_level": "DEBUG",
        }
        cfg_file = tmp_path / "full.yaml"
        cfg_file.write_text(yaml.dump(overrides))
        cfg = Config(str(cfg_file))
        assert cfg.model == "tiny"
        assert cfg.language == "es"
        assert cfg.device == "cpu"
        assert cfg.compute_type == "float16"
        assert cfg.batch_size == 4
        assert cfg.diarize is True
        assert cfg.min_speakers == 2
        assert cfg.max_speakers == 5
        assert cfg.output_formats == ["txt"]
        assert cfg.output_dir == "/tmp/out"
        assert cfg.log_level == "DEBUG"


# ---------------------------------------------------------------------------
# get / set / update
# ---------------------------------------------------------------------------

class TestGetSetUpdate:
    def test_get_existing_key(self):
        cfg = Config()
        assert cfg.get("model") == "small"

    def test_get_missing_key_returns_none(self):
        cfg = Config()
        assert cfg.get("nonexistent_key") is None

    def test_get_missing_key_with_default(self):
        cfg = Config()
        assert cfg.get("nonexistent_key", "fallback") == "fallback"

    def test_set_then_get_roundtrip(self):
        cfg = Config()
        cfg.set("model", "large-v2")
        assert cfg.get("model") == "large-v2"

    def test_set_updates_property_too(self):
        cfg = Config()
        cfg.set("language", "es")
        assert cfg.language == "es"

    def test_update_merges_dict(self):
        cfg = Config()
        cfg.update({"model": "medium", "batch_size": 4})
        assert cfg.model == "medium"
        assert cfg.batch_size == 4

    def test_update_does_not_clear_other_keys(self):
        cfg = Config()
        original_language = cfg.language
        cfg.update({"model": "medium"})
        assert cfg.language == original_language


# ---------------------------------------------------------------------------
# to_dict
# ---------------------------------------------------------------------------

class TestToDict:
    def test_to_dict_returns_dict(self):
        assert isinstance(Config().to_dict(), dict)

    def test_to_dict_contains_model(self):
        assert "model" in Config().to_dict()

    def test_to_dict_is_copy(self):
        cfg = Config()
        d = cfg.to_dict()
        d["model"] = "mutated"
        assert cfg.model == "small"

    def test_to_dict_reflects_mutations(self):
        cfg = Config()
        cfg.set("model", "large-v2")
        assert cfg.to_dict()["model"] == "large-v2"


# ---------------------------------------------------------------------------
# Missing default config fallback
# ---------------------------------------------------------------------------

class TestMissingDefaultConfig:
    def test_returns_empty_dict_when_default_yaml_missing(self, tmp_path: Path, monkeypatch):
        import src.config as cfg_module
        monkeypatch.setattr(cfg_module, "DEFAULT_CONFIG_PATH", tmp_path / "nonexistent.yaml")
        cfg = Config()
        # Should not raise; properties fall back to hardcoded defaults
        assert cfg.model == "small"
        assert cfg.language == "pt"
