"""
Utility functions for Audio Transcriber
"""

import os
import logging
from pathlib import Path
from typing import Optional

import torch

logger = logging.getLogger(__name__)


# Supported audio/video formats
AUDIO_FORMATS = {'.mp3', '.wav', '.flac', '.aac', '.m4a', '.ogg', '.oga', '.opus', '.wma'}
VIDEO_FORMATS = {'.mp4', '.mkv', '.avi', '.webm', '.mov', '.flv', '.wmv'}
ALL_FORMATS = AUDIO_FORMATS | VIDEO_FORMATS


def setup_logging(level: str = "INFO") -> None:
    """Configure logging with rich formatting."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )


def detect_device(device_preference: str = "auto") -> str:
    """
    Detect available device for processing.
    
    Args:
        device_preference: 'auto', 'cuda', or 'cpu'
        
    Returns:
        'cuda' if available and preferred, otherwise 'cpu'
    """
    if device_preference == "cpu":
        return "cpu"
    
    if device_preference in ("auto", "cuda"):
        if torch.cuda.is_available():
            device_name = torch.cuda.get_device_name(0)
            vram = torch.cuda.get_device_properties(0).total_memory / (1024**3)
            logger.info(f"GPU detected: {device_name} ({vram:.1f} GB VRAM)")
            return "cuda"
        elif device_preference == "cuda":
            logger.warning("CUDA requested but not available. Falling back to CPU.")
    
    logger.info("Using CPU for processing.")
    return "cpu"


def get_compute_type(device: str, compute_type: str = "auto") -> str:
    """
    Determine compute type for inference.
    
    Args:
        device: 'cuda' or 'cpu'
        compute_type: 'auto', 'float16', 'int8', 'int8_float16'
        
    Returns:
        Optimal compute type based on device and preference
    """
    if compute_type != "auto":
        return compute_type
    
    # Auto-detect optimal compute type
    if device == "cuda":
        return "int8_float16"  # Best balance of speed and quality
    
    return "int8"  # CPU benefits from int8


def validate_input_file(filepath: str) -> Path:
    """
    Validate input file exists and has supported format.
    
    Args:
        filepath: Path to input file
        
    Returns:
        Validated Path object
        
    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If format not supported
    """
    path = Path(filepath)
    
    if not path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")
    
    if path.suffix.lower() not in ALL_FORMATS:
        raise ValueError(
            f"Unsupported format: {path.suffix}. "
            f"Supported: {', '.join(sorted(ALL_FORMATS))}"
        )
    
    return path


def find_audio_files(directory: str) -> list[Path]:
    """
    Find all audio/video files in directory.
    
    Args:
        directory: Directory to scan
        
    Returns:
        List of file paths
    """
    dir_path = Path(directory)
    if not dir_path.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")
    
    files = []
    for ext in ALL_FORMATS:
        files.extend(dir_path.rglob(f"*{ext}"))
        files.extend(dir_path.rglob(f"*{ext.upper()}"))
    
    return sorted(set(files))


def get_output_path(
    input_path: Path,
    output_dir: Optional[str] = None,
    extension: str = ".srt"
) -> Path:
    """
    Generate output file path.
    
    Args:
        input_path: Original input file path
        output_dir: Custom output directory (optional)
        extension: Output file extension
        
    Returns:
        Output file path
    """
    if output_dir:
        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        return out_dir / f"{input_path.stem}{extension}"
    
    return input_path.parent / f"{input_path.stem}{extension}"
