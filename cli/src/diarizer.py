"""
Diarization module using pyannote.audio
"""

import logging
import os
from typing import Optional

import torch
import whisperx
import pandas as pd
from pyannote.audio import Pipeline
from huggingface_hub import login

from .config import Config
from .utils import detect_device

logger = logging.getLogger(__name__)


class Diarizer:
    """Speaker diarization using pyannote.audio."""

    def __init__(
        self,
        config: Optional[Config] = None,
        hf_token: Optional[str] = None
    ):
        """
        Initialize diarizer.

        Args:
            config: Configuration object
            hf_token: HuggingFace token for pyannote models (required)
        """
        self.config = config or Config()
        self.device = detect_device(self.config.device)
        self.hf_token = hf_token or self._get_hf_token()
        self.diarize_model = None

        if not self.hf_token:
            logger.warning(
                "HuggingFace token not provided. "
                "Diarization will not work. "
                "Set HF_TOKEN environment variable or pass --hf-token"
            )

        logger.info(f"Diaritizer initialized - Device: {self.device}")

    def _get_hf_token(self) -> Optional[str]:
        """Get HuggingFace token from environment."""
        return os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_TOKEN")

    def load_model(self) -> None:
        """Load diarization model."""
        if not self.hf_token:
            raise ValueError(
                "HuggingFace token required for diarization. "
                "Get token from: https://huggingface.co/settings/tokens\n"
                "Set HF_TOKEN environment variable or use --hf-token"
            )

        logger.info("Loading diarization model (pyannote.audio)")

        # Login to HuggingFace
        login(token=self.hf_token)

        self.diarize_model = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1"
        )

        if self.device == "cuda":
            self.diarize_model.to(device=torch.device("cuda"))

        logger.info("Diarization model loaded")

    def _annotation_to_dataframe(self, annotation) -> pd.DataFrame:
        """Convert pyannote Annotation to DataFrame for whisperx."""
        rows = []
        for turn, _, speaker in annotation.itertracks(yield_label=True):
            rows.append({
                "start": turn.start,
                "end": turn.end,
                "speaker": speaker,
            })
        return pd.DataFrame(rows)

    def diarize(
        self,
        audio_path: str,
        transcript_result: dict,
        min_speakers: Optional[int] = None,
        max_speakers: Optional[int] = None
    ) -> dict:
        """
        Perform speaker diarization on audio.

        Args:
            audio_path: Path to audio file
            transcript_result: Result from transcriber
            min_speakers: Minimum number of speakers (optional)
            max_speakers: Maximum number of speakers (optional)

        Returns:
            Transcript result with speaker labels assigned
        """
        if self.diarize_model is None:
            self.load_model()

        min_spk = min_speakers or self.config.min_speakers
        max_spk = max_speakers or self.config.max_speakers

        diarization_params = {}
        if min_spk:
            diarization_params["min_speakers"] = min_spk
        if max_spk:
            diarization_params["max_speakers"] = max_spk

        logger.info(
            f"Running diarization - Params: {diarization_params}"
        )

        # Run diarization (pyannote.audio 4.x returns DiarizeOutput)
        diarization_output = self.diarize_model(audio_path, **diarization_params)

        # Extract annotation from DiarizeOutput
        annotation = diarization_output.speaker_diarization
        num_speakers = len(list(annotation.labels()))
        logger.info(f"Diarization complete - Found {num_speakers} speakers")

        # Convert to DataFrame for whisperx.assign_word_speakers
        diarize_df = self._annotation_to_dataframe(annotation)

        # Assign speaker labels to transcript
        result_with_speakers = whisperx.assign_word_speakers(
            diarize_df,
            transcript_result
        )

        # Count unique speakers
        speakers = set()
        for segment in result_with_speakers.get("segments", []):
            if "speaker" in segment:
                speakers.add(segment["speaker"])

        logger.info(f"Speakers identified: {sorted(speakers)}")

        return result_with_speakers
    
    def format_speaker_label(self, speaker: str) -> str:
        """
        Format speaker label for display.
        
        Args:
            speaker: Raw speaker label
            
        Returns:
            Formatted speaker label
        """
        if not speaker:
            return "UNKNOWN"
        
        # Convert SPEAKER_00 to Speaker 1
        if speaker.startswith("SPEAKER_"):
            try:
                num = int(speaker.split("_")[1]) + 1
                return f"Speaker {num}"
            except (ValueError, IndexError):
                return speaker
        
        return speaker
