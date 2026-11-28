"""Export functions for transcript formats."""
import json
from datetime import timedelta


def format_timestamp(seconds: float) -> str:
    """Convert seconds to SRT/VTT timestamp format (HH:MM:SS,mmm)."""
    td = timedelta(seconds=seconds)
    hours = td.seconds // 3600
    minutes = (td.seconds % 3600) // 60
    secs = td.seconds % 60
    millis = td.microseconds // 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def format_timestamp_vtt(seconds: float) -> str:
    """Convert seconds to VTT timestamp format (HH:MM:SS.mmm)."""
    td = timedelta(seconds=seconds)
    hours = td.seconds // 3600
    minutes = (td.seconds % 3600) // 60
    secs = td.seconds % 60
    millis = td.microseconds // 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def parse_transcript_to_segments(transcript: str):
    """
    Parse transcript text into segments.
    For simplicity, treats entire transcript as one segment.
    In production, this would parse word-level timestamps from the transcript.
    """
    if not transcript:
        return []
    return [{
        "start": 0.0,
        "end": len(transcript.split()) * 3,  # Approximate 3 seconds per word
        "text": transcript.strip(),
        "speaker": "SPEAKER_1",
    }]


def export_srt(transcript: str, job_id: int) -> str:
    """
    Export transcript in SRT format.

    Returns formatted SRT string.
    """
    segments = parse_transcript_to_segments(transcript)
    output = []
    for i, segment in enumerate(segments, 1):
        output.append(f"{i}\n")
        output.append(f"{format_timestamp(segment['start'])} --> {format_timestamp(segment['end'])}\n")
        output.append(f"{segment['speaker']}: {segment['text']}\n\n")
    return "".join(output)


def export_vtt(transcript: str, job_id: int) -> str:
    """
    Export transcript in WebVTT format.

    Returns formatted VTT string.
    """
    segments = parse_transcript_to_segments(transcript)
    output = ["WEBVTT\n\n"]
    for i, segment in enumerate(segments, 1):
        output.append(f"{i}\n")
        output.append(f"{format_timestamp_vtt(segment['start'])} --> {format_timestamp_vtt(segment['end'])}\n")
        output.append(f"{segment['speaker']}: {segment['text']}\n\n")
    return "".join(output)


def export_json(transcript: str, job_id: int) -> str:
    """
    Export transcript in JSON format.

    Returns JSON string with job metadata and segments.
    """
    segments = parse_transcript_to_segments(transcript)
    result = {
        "job_id": job_id,
        "segments": segments,
        "full_text": transcript.strip() if transcript else "",
    }
    return json.dumps(result, indent=2, ensure_ascii=False)


def export_txt(transcript: str, job_id: int) -> str:
    """
    Export transcript in plain text format.

    Returns plain text string.
    """
    if not transcript:
        return ""
    return transcript.strip()


def export_md(transcript: str, job_id: int) -> str:
    """
    Export LLM analysis as Markdown.

    Returns formatted Markdown string with analysis content.
    """
    if not transcript:
        return ""
    return f"---\n\n{transcript.strip()}\n"


def export_csv(transcript: str, job_id: int) -> str:
    """
    Export transcript in CSV format.

    Returns CSV string with headers: start, end, speaker, text
    """
    segments = parse_transcript_to_segments(transcript)
    output = ["start,end,speaker,text\n"]
    for segment in segments:
        # Escape text for CSV (handle commas and quotes)
        text = segment["text"].replace('"', '""')
        output.append(f"{segment['start']},{segment['end']},\"{segment['speaker']}\",\"{text}\"\n")
    return "".join(output)