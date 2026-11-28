"""
Export module for various output formats (SRT, VTT, JSON, TXT, CSV)
"""

import json
import csv
import logging
from pathlib import Path
from typing import Optional

from .utils import get_output_path

logger = logging.getLogger(__name__)


class Exporter:
    """Export transcriptions to various formats."""
    
    SUPPORTED_FORMATS = {'srt', 'vtt', 'json', 'txt', 'csv'}
    
    def __init__(self):
        """Initialize exporter."""
        pass
    
    def export(
        self,
        result: dict,
        input_path: Path,
        formats: list[str],
        output_dir: Optional[str] = None
    ) -> list[Path]:
        """
        Export transcription to specified formats.
        
        Args:
            result: Transcription result from transcriber/diarizer
            input_path: Original input file path
            formats: List of output formats (srt, vtt, json, txt, csv)
            output_dir: Custom output directory (optional)
            
        Returns:
            List of output file paths
        """
        output_files = []
        
        for fmt in formats:
            fmt = fmt.lower().strip()
            
            if fmt not in self.SUPPORTED_FORMATS:
                logger.warning(f"Unsupported format: {fmt}")
                continue
            
            try:
                method = getattr(self, f"_export_{fmt}")
                output_path = method(result, input_path, output_dir)
                output_files.append(output_path)
                logger.info(f"Exported: {output_path}")
            except Exception as e:
                logger.error(f"Error exporting {fmt}: {e}")
        
        return output_files
    
    def _export_srt(
        self,
        result: dict,
        input_path: Path,
        output_dir: Optional[str] = None
    ) -> Path:
        """Export to SRT subtitle format."""
        output_path = get_output_path(input_path, output_dir, ".srt")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            index = 1
            for segment in result.get("segments", []):
                start = self._format_srt_time(segment.get("start", 0))
                end = self._format_srt_time(segment.get("end", 0))
                text = segment.get("text", "").strip()
                speaker = segment.get("speaker", "")
                
                if speaker:
                    text = f"[{speaker}] {text}"
                
                f.write(f"{index}\n")
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")
                index += 1
        
        return output_path
    
    def _export_vtt(
        self,
        result: dict,
        input_path: Path,
        output_dir: Optional[str] = None
    ) -> Path:
        """Export to WebVTT format."""
        output_path = get_output_path(input_path, output_dir, ".vtt")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("WEBVTT\n\n")
            
            for segment in result.get("segments", []):
                start = self._format_vtt_time(segment.get("start", 0))
                end = self._format_vtt_time(segment.get("end", 0))
                text = segment.get("text", "").strip()
                speaker = segment.get("speaker", "")
                
                if speaker:
                    text = f"[{speaker}] {text}"
                
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")
        
        return output_path
    
    def _export_json(
        self,
        result: dict,
        input_path: Path,
        output_dir: Optional[str] = None
    ) -> Path:
        """Export to JSON format with full metadata."""
        output_path = get_output_path(input_path, output_dir, ".json")
        
        # Include word-level timestamps if available
        export_data = {
            "source_file": str(input_path),
            "segments": result.get("segments", []),
            "word_segments": result.get("word_segments", []),
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        return output_path
    
    def _export_txt(
        self,
        result: dict,
        input_path: Path,
        output_dir: Optional[str] = None
    ) -> Path:
        """Export to plain text format."""
        output_path = get_output_path(input_path, output_dir, ".txt")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            current_speaker = None
            
            for segment in result.get("segments", []):
                speaker = segment.get("speaker")
                text = segment.get("text", "").strip()
                
                # Add speaker header if changed
                if speaker and speaker != current_speaker:
                    f.write(f"\n[{speaker}]\n")
                    current_speaker = speaker
                
                f.write(f"{text}\n")
        
        return output_path
    
    def _export_csv(
        self,
        result: dict,
        input_path: Path,
        output_dir: Optional[str] = None
    ) -> Path:
        """Export to CSV format."""
        output_path = get_output_path(input_path, output_dir, ".csv")
        
        with open(output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow([
                "start", "end", "speaker", "text", "confidence"
            ])
            
            # Word-level data if available
            if result.get("word_segments"):
                for word in result["word_segments"]:
                    writer.writerow([
                        word.get("start", 0),
                        word.get("end", 0),
                        word.get("speaker", ""),
                        word.get("word", ""),
                        word.get("score", "")
                    ])
            else:
                # Segment-level data
                for segment in result.get("segments", []):
                    writer.writerow([
                        segment.get("start", 0),
                        segment.get("end", 0),
                        segment.get("speaker", ""),
                        segment.get("text", ""),
                        ""
                    ])
        
        return output_path
    
    @staticmethod
    def _format_srt_time(seconds: float) -> str:
        """Format seconds to SRT time format (HH:MM:SS,mmm)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
    
    @staticmethod
    def _format_vtt_time(seconds: float) -> str:
        """Format seconds to VTT time format (HH:MM:SS.mmm)."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"
