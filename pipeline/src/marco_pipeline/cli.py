"""Command-line interface for the Marco Pierre White Soundboard pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from .audit import audit_clips
from .config import CLIPS_FILE, CURATION_LOG_FILE, WEB_MEDIA_DIR, ensure_dirs
from .export import export_all
from .ingest import add_videos, get_video_path, ingest_videos, load_sources
from .mine import mine_all
from .transcribe import get_transcript_path, transcribe_videos

console = Console()


def _dir_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    return total / (1024 * 1024)


@click.group()
def cli() -> None:
    """Marco Pierre White Soundboard media pipeline."""
    ensure_dirs()


@cli.command()
@click.argument("urls", nargs=-1, required=True)
@click.option("--batch", type=int, default=None, help="Batch number to assign (defaults to next batch).")
@click.option("--notes", type=str, default="", help="Optional note for these videos.")
def add(urls: tuple[str, ...], batch: int | None, notes: str) -> None:
    """Add new YouTube video URLs to data/sources.json."""
    add_videos(list(urls), batch=batch, notes=notes)


@cli.command()
@click.option("--batch", type=int, default=None, help="Only download videos from a specific batch.")
@click.option("--video-id", "video_ids", multiple=True, help="Download specific video ID(s) or URL(s).")
@click.option("--force", is_flag=True, help="Re-download even if cached.")
@click.option("--cookies-from-browser", type=str, default=None, help="Pass browser name to yt-dlp if YouTube rate-limits.")
def ingest(batch: int | None, video_ids: tuple[str, ...], force: bool, cookies_from_browser: str | None) -> None:
    """Download registered YouTube videos politely into work/raw/."""
    ingest_videos(
        batch=batch,
        video_ids=list(video_ids) or None,
        force=force,
        cookies_from_browser=cookies_from_browser,
    )


@cli.command()
@click.option("--model", default="small.en", show_default=True, help="faster-whisper model name.")
@click.option("--batch", type=int, default=None, help="Only transcribe videos from a specific batch.")
@click.option("--video-id", "video_ids", multiple=True, help="Transcribe specific video ID(s).")
@click.option("--force", is_flag=True, help="Re-transcribe even if cached.")
def transcribe(model: str, batch: int | None, video_ids: tuple[str, ...], force: bool) -> None:
    """Generate word-level timestamped transcripts using faster-whisper."""
    transcribe_videos(
        model_size=model,
        video_ids=list(video_ids) or None,
        batch=batch,
        force=force,
    )


@cli.command()
@click.option("--max-gems", default=8, show_default=True, help="Max auto-discovered bonus quotes per video.")
def mine(max_gems: int) -> None:
    """Search transcripts for Marco phrases, score audio quality, and update data/clips.json."""
    mine_all(max_gems_per_video=max_gems)


@cli.command()
@click.option("--force", is_flag=True, help="Re-encode all clips even if unchanged.")
def export(force: bool) -> None:
    """Cut & clean MP3/M4R/MP4/poster assets and generate web/public/data/soundboard.json."""
    export_all(force=force)


@cli.command()
@click.option("--no-fix", is_flag=True, help="Report QA issues without automatically trimming/fixing.")
@click.option("--rounds", default=2, show_default=True, help="Max auto-refinement rounds.")
@click.option("--model", default="base.en", show_default=True, help="Whisper model for round-trip verification.")
@click.option("--max-active", default=5, show_default=True, help="Max active variations per saying (valid extras stored as reserve).")
def audit(no_fix: bool, rounds: int, model: str, max_active: int) -> None:
    """Run Step-0 mechanical QA audit (clarity, loopability, memeability, visual finish) + auto-fix."""
    audit_clips(auto_fix=not no_fix, max_rounds=rounds, model_size=model, max_active_per_phrase=max_active)


@cli.command("apply-curation")
def apply_curation() -> None:
    """Apply local decisions from data/curation_log.json into data/clips.json and re-export."""
    if not CURATION_LOG_FILE.exists():
        console.print(f"[yellow]No curation log found at {CURATION_LOG_FILE}.[/yellow]")
        return
    if not CLIPS_FILE.exists():
        console.print(f"[red]Missing {CLIPS_FILE}. Run `marco mine` first.[/red]")
        return

    log_data = json.loads(CURATION_LOG_FILE.read_text(encoding="utf-8"))
    entries = log_data.get("entries", {})
    if not entries:
        console.print("[yellow]Curation log has no entries to apply.[/yellow]")
        return

    clips_data = json.loads(CLIPS_FILE.read_text(encoding="utf-8"))
    updated = 0
    for clip in clips_data.get("clips", []):
        entry = entries.get(clip["id"])
        if not entry:
            continue
        if entry.get("status") in ("starred", "keep", "reserve", "cut"):
            clip["status"] = entry["status"]
        if entry.get("cleanupPreset"):
            clip["cleanup_preset"] = entry["cleanupPreset"]
        if "notes" in entry:
            clip["notes"] = str(entry["notes"])
        updated += 1

    CLIPS_FILE.write_text(json.dumps(clips_data, indent=2) + "\n", encoding="utf-8")
    console.print(f"[bold green]Applied {updated} curation decisions from data/curation_log.json.[/bold green]")
    export_all(force=False)


@cli.command()
@click.option("--batch", type=int, default=None, help="Only ingest/transcribe a specific batch.")
@click.option("--model", default="small.en", show_default=True, help="faster-whisper model name.")
@click.option("--max-gems", default=8, show_default=True, help="Max auto-discovered bonus quotes per video.")
@click.option("--cookies-from-browser", type=str, default=None, help="Optional browser cookies for yt-dlp.")
@click.option("--skip-audit", is_flag=True, help="Skip automated Step-0 quality audit & tail refinement.")
def run(
    batch: int | None,
    model: str,
    max_gems: int,
    cookies_from_browser: str | None,
    skip_audit: bool,
) -> None:
    """Run the full pipeline end-to-end: ingest -> transcribe -> mine -> export -> audit."""
    ingest_videos(batch=batch, cookies_from_browser=cookies_from_browser)
    transcribe_videos(model_size=model, batch=batch)
    mine_all(max_gems_per_video=max_gems)
    export_all()
    if not skip_audit:
        audit_clips(auto_fix=True, max_rounds=2)


@cli.command()
def status() -> None:
    """Show status of videos, transcripts, curated clips, and GitHub Pages asset footprint."""
    sources = load_sources().get("videos", [])

    vtable = Table(title="Source Videos")
    vtable.add_column("ID", style="cyan")
    vtable.add_column("Batch", justify="right")
    vtable.add_column("Downloaded")
    vtable.add_column("Transcribed")
    vtable.add_column("Notes")

    for v in sources:
        vid = v["id"]
        dl = "[green]yes[/green]" if get_video_path(vid).exists() else "[red]no[/red]"
        tr = "[green]yes[/green]" if get_transcript_path(vid).exists() else "[red]no[/red]"
        vtable.add_row(vid, str(v.get("batch", 1)), dl, tr, v.get("notes", ""))
    console.print(vtable)

    if CLIPS_FILE.exists():
        clips = json.loads(CLIPS_FILE.read_text(encoding="utf-8")).get("clips", [])
        by_phrase: dict[str, list[dict]] = {}
        reserves: dict[str, int] = {}
        for c in clips:
            st = c.get("status", "keep")
            if st in ("starred", "keep"):
                by_phrase.setdefault(c["phrase_label"], []).append(c)
            elif st == "reserve":
                reserves[c["phrase_label"]] = reserves.get(c["phrase_label"], 0) + 1

        ctable = Table(title="Active Phrases & Variations (Extras Safely Kept in Reserve)")
        ctable.add_column("Phrase", style="bold")
        ctable.add_column("Category")
        ctable.add_column("Active", justify="right")
        ctable.add_column("Reserve", justify="right")
        ctable.add_column("Best Score", justify="right")
        for label, items in sorted(by_phrase.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            best = max(i.get("quality", {}).get("quality_score", 0) for i in items)
            ctable.add_row(
                label,
                items[0].get("category", ""),
                str(len(items)),
                str(reserves.get(label, 0)),
                f"{best:.1f}",
            )
        console.print(ctable)

    media_mb = _dir_size_mb(WEB_MEDIA_DIR)
    console.print(
        f"[bold]Web media footprint:[/bold] {media_mb:.2f} MB "
        "(GitHub Pages soft site limit is 1 GB; repo stays fast under ~100 MB)"
    )


if __name__ == "__main__":
    cli()
