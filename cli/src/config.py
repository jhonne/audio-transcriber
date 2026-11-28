"""
Configuration management for Audio Transcriber
"""

import os
from pathlib import Path
from typing import Optional, Any
import yaml

# Default config path
DEFAULT_CONFIG_PATH = Path(__file__).parent.parent / "configs" / "default.yaml"


class Config:
    """Configuration manager for Audio Transcriber."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration.
        
        Args:
            config_path: Path to YAML config file (optional)
        """
        self._config = self._load_defaults()
        
        if config_path:
            self._load_custom(config_path)
    
    def _load_defaults(self) -> dict[str, Any]:
        """Load default configuration."""
        if DEFAULT_CONFIG_PATH.exists():
            with open(DEFAULT_CONFIG_PATH, 'r') as f:
                return yaml.safe_load(f) or {}
        return {}
    
    def _load_custom(self, config_path: str) -> None:
        """Load custom configuration."""
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(path, 'r') as f:
            custom_config = yaml.safe_load(f) or {}
        
        self._config.update(custom_config)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value."""
        self._config[key] = value
    
    def update(self, overrides: dict[str, Any]) -> None:
        """Update configuration with overrides."""
        self._config.update(overrides)
    
    @property
    def model(self) -> str:
        return self._config.get("model", "small")
    
    @property
    def language(self) -> str:
        return self._config.get("language", "pt")
    
    @property
    def device(self) -> str:
        return self._config.get("device", "auto")
    
    @property
    def compute_type(self) -> str:
        return self._config.get("compute_type", "int8_float16")
    
    @property
    def batch_size(self) -> int:
        return self._config.get("batch_size", 8)
    
    @property
    def diarize(self) -> bool:
        return self._config.get("diarize", False)
    
    @property
    def min_speakers(self) -> Optional[int]:
        return self._config.get("min_speakers")
    
    @property
    def max_speakers(self) -> Optional[int]:
        return self._config.get("max_speakers")
    
    @property
    def output_formats(self) -> list[str]:
        return self._config.get("output_formats", ["srt", "json"])
    
    @property
    def output_dir(self) -> Optional[str]:
        return self._config.get("output_dir")
    
    @property
    def log_level(self) -> str:
        return self._config.get("log_level", "INFO")
    
    def to_dict(self) -> dict[str, Any]:
        """Export configuration as dictionary."""
        return dict(self._config)
