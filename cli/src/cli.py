"""
Command-line interface for Audio Transcriber
"""

import os
import sys
import logging
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from .config import Config
from .transcriber import Transcriber
from .diarizer import Diarizer
from .exporter import Exporter
from .utils import (
    setup_logging, 
    validate_input_file, 
    find_audio_files
)

console = Console()
logger = logging.getLogger(__name__)


@click.command()
@click.argument('input_path', nargs=-1, type=click.Path(exists=False))
@click.option('--model', '-m', type=click.Choice(['tiny', 'base', 'small', 'medium', 'large-v2']),
              help='Whisper model size')
@click.option('--language', '-l', type=str, default=None,
              help='Language code (pt, en, es, etc.) or "auto" (default: from config)')
@click.option('--device', type=click.Choice(['auto', 'cuda', 'cpu']), default='auto',
              help='Device to use for processing')
@click.option('--compute-type', type=click.Choice(['float16', 'int8', 'int8_float16']),
              help='Compute type for inference')
@click.option('--batch-size', type=int, help='Batch size for GPU processing')
@click.option('--fast', is_flag=True, help='Enable fast mode (small model + int8)')
@click.option('--diarize', '-d', is_flag=True, help='Enable speaker diarization')
@click.option('--hf-token', type=str, help='HuggingFace token for diarization')
@click.option('--min-speakers', type=int, help='Minimum number of speakers')
@click.option('--max-speakers', type=int, help='Maximum number of speakers')
@click.option('--output', '-o', type=str, default=None,
              help='Output formats (comma-separated): srt,vtt,json,txt,csv')
@click.option('--output-dir', type=str, help='Output directory')
@click.option('--config', '-c', type=click.Path(exists=True),
              help='Path to YAML config file')
@click.option('--batch', is_flag=True, help='Process all files in directory')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
@click.option('--analyze', is_flag=True, default=False,
              help='Analisar transcrição com Ollama/gemma4:26b após transcrever')
@click.option('--no-think', 'no_think', is_flag=True, default=False,
              help='Desativar thinking mode do gemma4 (por padrão está ativado)')
def main(
    input_path: tuple[str, ...],
    model: Optional[str],
    language: Optional[str],
    device: str,
    compute_type: Optional[str],
    batch_size: Optional[int],
    fast: bool,
    diarize: bool,
    hf_token: Optional[str],
    min_speakers: Optional[int],
    max_speakers: Optional[int],
    output: str,
    output_dir: Optional[str],
    config: Optional[str],
    batch: bool,
    verbose: bool,
    analyze: bool,
    no_think: bool,
):
    """
    Audio Transcriber - Transcribe audio/video with WhisperX
    
    Supports diarization (speaker identification) and word-level timestamps.
    
    Examples:
    
    \b
    # Simple transcription
    transcribe audio.mp3
    
    \b
    # With diarization
    transcribe audio.mp3 --diarize --hf-token YOUR_TOKEN
    
    \b
    # Fast mode
    transcribe audio.mp3 --fast
    
    \b
    # Multiple output formats
    transcribe audio.mp3 --output srt,vtt,json
    
    \b
    # Batch processing
    transcribe ./audios/ --batch --diarize
    """
    
    # Setup logging
    log_level = "DEBUG" if verbose else "INFO"
    setup_logging(log_level)
    
    try:
        # Load configuration
        cfg = Config(config)
        
        # Apply CLI overrides
        if model:
            cfg.set('model', model)
        if language is not None:
            cfg.set('language', language)
        if device != 'auto':
            cfg.set('device', device)
        if compute_type:
            cfg.set('compute_type', compute_type)
        if batch_size:
            cfg.set('batch_size', batch_size)
        if diarize:
            cfg.set('diarize', True)
        if min_speakers:
            cfg.set('min_speakers', min_speakers)
        if max_speakers:
            cfg.set('max_speakers', max_speakers)
        
        # Parse output formats
        if output is not None:
            output_formats = [fmt.strip() for fmt in output.split(',')]
            cfg.set('output_formats', output_formats)
        
        if output_dir:
            cfg.set('output_dir', output_dir)
        
        # Handle fast mode
        if fast:
            cfg.set('model', 'small')
            cfg.set('compute_type', 'int8')
            if not cfg.get('batch_size'):
                cfg.set('batch_size', 16)
        
        # Display configuration
        console.print("\n[bold blue]🎙️ Audio Transcriber[/bold blue]")
        console.print(f"[dim]Model: {cfg.model} | Device: {cfg.device} | Language: {cfg.language}[/dim]")
        if cfg.get('diarize'):
            console.print("[dim]Diarization: enabled[/dim]")
        if fast:
            console.print("[dim]Fast mode: enabled[/dim]")
        console.print()

        # Export HF_TOKEN to environment when provided via CLI (WR-03)
        if hf_token:
            os.environ["HF_TOKEN"] = hf_token

        # Process files
        if not input_path:
            raise click.UsageError("É necessário informar ao menos um arquivo ou diretório.")

        if analyze and len(input_path) > 1:
            # Modo análise multi-arquivo: 2+ TXTs → merged_analysis.md
            _run_multi_analysis(input_path, thinking=not no_think)
        elif batch:
            _process_batch(input_path[0], cfg, hf_token, analyze=analyze, thinking=not no_think)
        else:
            _process_file(input_path[0], cfg, hf_token, analyze=analyze, thinking=not no_think)
        
        console.print("\n[bold green]✓ Processing complete![/bold green]\n")
        
    except Exception as e:
        console.print(f"\n[bold red]✗ Error: {e}[/bold red]")
        if verbose:
            logger.exception("Detailed error:")
        sys.exit(1)


def _process_file(
    filepath: str,
    config: Config,
    hf_token: Optional[str],
    transcriber: Optional["Transcriber"] = None,
    diarizer: Optional["Diarizer"] = None,
    analyze: bool = False,
    thinking: bool = True,
):
    """Process a single audio file.

    ``transcriber`` and ``diarizer`` can be passed in pre-built so that
    batch mode avoids reloading model weights on every iteration.

    If ``analyze=True`` and ``filepath`` is a .txt file, skips transcription
    entirely and runs analysis directly (standalone mode, D1).
    """
    input_path = Path(filepath)

    # ── Standalone analysis mode (D1): .txt input + --analyze ──────────────
    if analyze and input_path.suffix.lower() == ".txt":
        if not input_path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {filepath}")
        console.print(f"📄 Modo análise direta: {input_path.name}")
        _run_analysis(input_path, thinking=thinking)
        return

    # ── Normal transcription flow ───────────────────────────────────────────
    input_path = validate_input_file(filepath)
    console.print(f"📁 Processing: {input_path.name}")

    # Build instances only when not provided (single-file mode)
    own_transcriber = transcriber is None
    if own_transcriber:
        transcriber = Transcriber(config)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:

        # Transcribe
        task = progress.add_task("Transcribing...", total=None)
        result = transcriber.transcribe(str(input_path))
        progress.remove_task(task)

        # Diarize if enabled
        if config.get('diarize'):
            task = progress.add_task("Diarizing speakers...", total=None)
            if diarizer is None:
                diarizer = Diarizer(config, hf_token)
            result = diarizer.diarize(str(input_path), result)
            progress.remove_task(task)

    # Export
    exporter = Exporter()
    output_files = exporter.export(
        result,
        input_path,
        config.output_formats,
        config.output_dir
    )

    console.print(f"📝 Exported: {len(output_files)} file(s)")
    for out_file in output_files:
        console.print(f"   ✓ {out_file}")

    # ── Integrated analysis mode (D1): analyze the exported .txt ───────────
    if analyze:
        txt_files = [f for f in output_files if Path(f).suffix == ".txt"]
        if not txt_files:
            console.print(
                "\n[yellow]⚠  --analyze requer formato TXT no output. "
                "Adicione 'txt' ao --output (ex: --output srt,txt)[/yellow]"
            )
        else:
            _run_analysis(Path(txt_files[0]), thinking=thinking)


def _process_batch(directory: str, config: Config, hf_token: Optional[str], analyze: bool = False, thinking: bool = True):
    """Process all audio files in directory.

    Creates fresh Transcriber and Diarizer instances per file to avoid
    stale metadata issues (each file may have different language).
    Collects all failures and exits with code 1 if any file failed.
    """
    dir_path = Path(directory)
    if not dir_path.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    files = find_audio_files(directory)

    if not files:
        console.print("[yellow]No audio files found.[/yellow]")
        return

    console.print(f"📁 Found {len(files)} file(s) in {directory}\n")

    failures: list[tuple[str, str]] = []

    for i, filepath in enumerate(files, 1):
        console.print(f"\n[{i}/{len(files)}] {filepath.name}")
        try:
            # Create fresh instances per file to avoid stale metadata (CR-02)
            file_transcriber = Transcriber(config)
            file_diarizer = Diarizer(config, hf_token) if config.get('diarize') else None
            _process_file(str(filepath), config, hf_token, file_transcriber, file_diarizer, analyze=analyze, thinking=thinking)
        except Exception as e:
            console.print(f"[red]✗ Failed: {e}[/red]")
            failures.append((filepath.name, str(e)))

    if failures:
        console.print(f"\n[bold red]✗ {len(failures)} file(s) failed:[/bold red]")
        for name, reason in failures:
            console.print(f"   • {name}: {reason}")
        sys.exit(1)


def _run_analysis(txt_path: Path, thinking: bool = True) -> None:
    """Run Ollama analysis on a .txt file and write {stem}_analysis.md alongside it."""
    from .analyzer import Analyzer  # lazy import — evita carregar torch só para análise

    mode = "thinking ON" if thinking else "thinking OFF"
    console.print(f"\n🤖 Analisando com gemma4:26b ({mode})...")
    analyzer = Analyzer(thinking=thinking)
    output_path = txt_path.parent / f"{txt_path.stem}_analysis.md"

    try:
        result_path = analyzer.analyze(txt_path.read_text(encoding="utf-8"), output_path)
        console.print(f"\n[bold green]✓ Análise salva em: {result_path}[/bold green]")
    except RuntimeError as exc:
        console.print(f"\n[bold red]✗ Erro na análise: {exc}[/bold red]")


def _run_multi_analysis(paths: tuple[str, ...], thinking: bool = True) -> None:
    """Concatena múltiplos arquivos .txt e executa análise única → merged_analysis.md.

    Chamada somente quando len(paths) > 1 e --analyze está ativo.
    Output sempre em Path.cwd() / 'merged_analysis.md' (decisão D-fase2).
    """
    from .analyzer import Analyzer  # lazy import — evita carregar torch só para análise

    # Validação antecipada: todos devem ser .txt existentes
    txt_paths: list[Path] = []
    for p in paths:
        path = Path(p)
        if path.suffix.lower() != ".txt":
            raise ValueError(
                f"Modo multi-arquivo suporta apenas arquivos .txt. "
                f"Tipo inválido: {path.name!r}"
            )
        if not path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {p}")
        txt_paths.append(path)

    console.print(f"\n📄 Modo análise multi-arquivo: {len(txt_paths)} arquivo(s)")
    for p in txt_paths:
        console.print(f"   • {p.name}")

    separator = "\n\n---\n\n"
    merged_text = separator.join(p.read_text(encoding="utf-8") for p in txt_paths)

    mode = "thinking ON" if thinking else "thinking OFF"
    console.print(f"\n🤖 Analisando com gemma4:26b ({mode})...")

    analyzer = Analyzer(thinking=thinking)
    output_path = Path.cwd() / "merged_analysis.md"

    try:
        result_path = analyzer.analyze(merged_text, output_path)
        console.print(f"\n[bold green]✓ Análise salva em: {result_path}[/bold green]")
    except RuntimeError as exc:
        console.print(f"\n[bold red]✗ Erro na análise: {exc}[/bold red]")


if __name__ == "__main__":
    main()
