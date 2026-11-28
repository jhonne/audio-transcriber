"""
Transcription module using WhisperX
"""

import logging
from pathlib import Path
from typing import Optional

import whisperx

from .config import Config
from .utils import detect_device, get_compute_type

logger = logging.getLogger(__name__)


class Transcriber:
    """Audio transcriber using WhisperX with GPU acceleration."""
    
    def __init__(self, config: Optional[Config] = None):
        """
        Initialize transcriber.
        
        Args:
            config: Configuration object (uses defaults if None)
        """
        self.config = config or Config()
        self.device = detect_device(self.config.device)
        self.compute_type = get_compute_type(self.device, self.config.compute_type)
        self.model = None
        self.align_model = None
        self.align_metadata = None
        self.metadata = None
        
        logger.info(
            f"Transcriber initialized - "
            f"Device: {self.device}, "
            f"Compute type: {self.compute_type}, "
            f"Model: {self.config.model}"
        )
    
    def load_model(self) -> None:
        """Load WhisperX model."""
        logger.info(f"Loading model: {self.config.model}")
        
        self.model = whisperx.load_model(
            self.config.model,
            device=self.device,
            compute_type=self.compute_type,
            language=self.config.language if self.config.language != "auto" else None,
            download_root=str(Path.home() / ".cache" / "whisperx")
        )
        
        # Reduce VAD batch_size for GPU memory constraints (RTX 4070 8GB)
        if self.device == "cuda":
            self.model.vad_model.vad_pipeline._segmentation.batch_size = 8
            logger.info("VAD batch_size reduced to 8 for GPU memory")

        logger.info("Model loaded successfully")
    
    def load_align_model(self) -> None:
        """Load alignment model for word-level timestamps."""
        if self.align_model is not None:
            return
            
        logger.info("Loading alignment model")
        
        language = self.metadata.get("language", self.config.language)
        if language == "auto":
            language = "en"  # Default for alignment
            
        self.align_model, self.align_metadata = whisperx.load_align_model(
            language_code=language,
            device=self.device
        )
        
        logger.info("Alignment model loaded")
    
    def transcribe(
        self,
        audio_path: str,
        batch_size: Optional[int] = None
    ) -> dict:
        """
        Transcribe audio file.
        
        Args:
            audio_path: Path to audio/video file
            batch_size: Batch size for inference (overrides config)
            
        Returns:
            Transcription result with segments and word timestamps
        """
        if self.model is None:
            self.load_model()
        
        batch = batch_size or self.config.batch_size
        
        logger.info(f"Transcribing: {audio_path}")
        logger.info(f"Batch size: {batch}")
        
        # Transcribe
        result = self.model.transcribe(
            audio_path,
            batch_size=batch,
            print_progress=True
        )
        
        # Store metadata
        self.metadata = {
            "language": result.get("language", "unknown"),
            "segments_count": len(result.get("segments", []))
        }
        
        logger.info(
            f"Transcription complete - "
            f"Language: {self.metadata['language']}, "
            f"Segments: {self.metadata['segments_count']}"
        )
        
        # Align for word-level timestamps
        self.load_align_model()
        
        logger.info("Aligning word timestamps")
        result_aligned = whisperx.align(
            result["segments"],
            self.align_model,
            self.align_metadata,
            audio_path,
            self.device,
            return_char_alignments=False
        )
        
        logger.info("Word alignment complete")
        
        return result_aligned
    
    def transcribe_fast(self, audio_path: str, batch_size: Optional[int] = None) -> dict:
        """
        Fast transcription using optimized settings.

        Args:
            audio_path: Path to audio/video file
            batch_size: Optional batch size override (uses computed default if None)

        Returns:
            Transcription result
        """
        # Store old model for cleanup to avoid memory leak
        old_model = self.model

        # Use provided batch_size or compute fast default
        computed_batch = batch_size or max(self.config.batch_size * 2, 16)

        logger.info("Fast mode enabled")

        # Load new fast model
        self.model = whisperx.load_model(
            "small",
            device=self.device,
            compute_type="int8",
            language=self.config.language if self.config.language != "auto" else None,
            download_root=str(Path.home() / ".cache" / "whisperx")
        )

        result = self.transcribe(audio_path, batch_size=computed_batch)

        # Clean up old model to prevent memory leak
        del old_model
        if hasattr(torch.cuda, 'empty_cache'):
            torch.cuda.empty_cache()

        return result
