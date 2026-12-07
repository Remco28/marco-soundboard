"""Polite, resumable, batched YouTube ingestion using yt-dlp."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from rich.console import Console

from .config import RAW_DIR, SOURCES_FILE, ensure_dirs

console = Console()

YOUTUBE_ID_RE = re.compile(
    r"(?:v=|youtu\.be/|youtube\.com/shorts/|youtube\.com/embed/)([A-Za-z0-9_-]{11})"
)


def extract_video_id(url_or_id: str) -> str:
    """Extract the 11-character YouTube video ID from a URL or raw ID."""
    url_or_id = url_or_id.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", url_or_id):
        return url_or_id
    m = YOUTUBE_ID_RE.search(url_or_id)
    if not m:
        raise ValueError(f"Could not extract YouTube video ID from: {url_or_id}")
    return m.group(1)


def load_sources() -> dict[str, Any]:
    if not SOURCES_FILE.exists():
        return {
            "defaults": {
                "sleep_interval_sec": 3,
                "max_sleep_interval_sec": 6,
                "video_max_height": 720,
            },
            "videos": [],
        }
    return json.loads(SOURCES_FILE.read_text(encoding="utf-8"))


def save_sources(data: dict[str, Any]) -> None:
    ensure_dirs()
    SOURCES_FILE.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def add_videos(urls: list[str], batch: int | None = None, notes: str = "") -> list[str]:
    """Add new YouTube URLs to data/sources.json without duplicating existing IDs."""
    data = load_sources()
    existing_ids = {v["id"] for v in data["videos"]}
    if batch is None:
        batch = max((int(v.get("batch", 1)) for v in data["videos"]), default=0) + 1

    added: list[str] = []
    for raw_url in urls:
        vid = extract_video_id(raw_url)
        if vid in existing_ids:
            console.print(f"[yellow]Skipping already registered video:[/yellow] {vid}")
            continue
        data["videos"].append(
            {
                "id": vid,
                "url": f"https://www.youtube.com/watch?v={vid}",
                "batch": batch,
                "enabled": True,
                "notes": notes or f"Batch {batch}",
            }
        )
        existing_ids.add(vid)
        added.append(vid)
        console.print(f"[green]Added[/green] {vid} (batch {batch})")

    save_sources(data)
    return added


def get_video_path(video_id: str) -> Path:
    return RAW_DIR / f"{video_id}.mp4"


def get_info_path(video_id: str) -> Path:
    return RAW_DIR / f"{video_id}.info.json"


def load_video_metadata(video_id: str) -> dict[str, Any]:
    info_path = get_info_path(video_id)
    if not info_path.exists():
        return {
            "id": video_id,
            "title": f"Video {video_id}",
            "channel": "Unknown",
            "webpage_url": f"https://www.youtube.com/watch?v={video_id}",
            "duration": 0,
        }
    raw = json.loads(info_path.read_text(encoding="utf-8"))
    return {
        "id": raw.get("id", video_id),
        "title": raw.get("title", f"Video {video_id}"),
        "channel": raw.get("channel") or raw.get("uploader") or "Unknown",
        "webpage_url": raw.get("webpage_url") or f"https://www.youtube.com/watch?v={video_id}",
        "duration": raw.get("duration") or 0,
        "upload_date": raw.get("upload_date") or "",
    }


def ingest_videos(
    batch: int | None = None,
    video_ids: list[str] | None = None,
    force: bool = False,
    cookies_from_browser: str | None = None,
) -> list[str]:
    """Download enabled YouTube videos into work/raw/ with polite rate-limiting."""
    ensure_dirs()
    sources = load_sources()
    defaults = sources.get("defaults", {})
    max_height = int(defaults.get("video_max_height", 720))
    sleep_min = int(defaults.get("sleep_interval_sec", 3))
    sleep_max = int(defaults.get("max_sleep_interval_sec", 6))

    videos = [v for v in sources.get("videos", []) if v.get("enabled", True)]
    if batch is not None:
        videos = [v for v in videos if int(v.get("batch", 1)) == batch]
    if video_ids:
        id_set = {extract_video_id(x) for x in video_ids}
        videos = [v for v in videos if v["id"] in id_set]

    if not videos:
        console.print("[yellow]No matching videos to ingest.[/yellow]")
        return []

    node_bin = shutil.which("node")
    ytdlp_bin = shutil.which("yt-dlp")
    if not ytdlp_bin:
        raise RuntimeError("yt-dlp executable not found in active Python environment.")

    downloaded: list[str] = []
    for idx, entry in enumerate(videos):
        vid = entry["id"]
        url = entry["url"]
        out_mp4 = get_video_path(vid)
        info_json = get_info_path(vid)

        if out_mp4.exists() and info_json.exists() and not force:
            console.print(f"[dim]Already downloaded:[/dim] {vid} ({out_mp4.name})")
            downloaded.append(vid)
            continue

        console.print(f"[bold cyan]Downloading [{idx + 1}/{len(videos)}]:[/bold cyan] {vid} ({url})")
        fmt = (
            f"bestvideo[height<={max_height}][vcodec^=avc1]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={max_height}][ext=mp4]+bestaudio[ext=m4a]/"
            f"best[height<={max_height}][ext=mp4]/best[height<={max_height}]"
        )
        cmd = [
            ytdlp_bin,
            "--no-playlist",
            "--format",
            fmt,
            "--merge-output-format",
            "mp4",
            "--write-info-json",
            "--sleep-requests",
            "2",
            "--sleep-interval",
            str(sleep_min),
            "--max-sleep-interval",
            str(sleep_max),
            "--remote-components",
            "ejs:github",
            "-o",
            str(RAW_DIR / "%(id)s.%(ext)s"),
        ]
        if node_bin:
            cmd.extend(["--js-runtimes", f"node:{node_bin}"])
        if cookies_from_browser:
            cmd.extend(["--cookies-from-browser", cookies_from_browser])
        if force:
            cmd.append("--force-overwrites")
        cmd.append(url)

        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            console.print(
                f"[bold red]Failed to download {vid}[/bold red] (exit {result.returncode}). "
                "Continuing with remaining videos — you can retry later or pass --cookies-from-browser."
            )
            continue

        downloaded.append(vid)
        if idx < len(videos) - 1:
            time.sleep(sleep_min)

    return downloaded
