import os
import sys
import re
import uuid
import time
import shutil
import subprocess
from collections import deque
from pathlib import Path
from typing import Optional, Callable
from .config import settings

ALLOWED_EXTENSIONS = {'.mp4', '.mp3'}

def parse_progress_line(line: str) -> Optional[int]:
    match = re.search(r'\[download\]\s+([\d.]+)%', line)
    if match:
        try:
            return int(float(match.group(1)))
        except ValueError:
            pass
    return None

def get_file_size(path: str) -> str:
    size_bytes = os.path.getsize(path)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"

def run_download(
    url: str,
    fmt: str,
    output_dir: str,
    quality: str = "best",
    embed_metadata: bool = False,
    platform: str = "youtube",
    progress_callback: Optional[Callable[[int], None]] = None,
    verbose: bool = False,
    timeout: int = 600,   # 10 minutes
) -> tuple[bool, str]:
    """
    Download media using yt‑dlp in an isolated temporary folder.
    Returns (success, final_file_path | error_message).
    """

    # Isolate each download in its own temp folder
    temp_dir = os.path.join(output_dir, f"dl-{uuid.uuid4().hex}")
    os.makedirs(temp_dir, exist_ok=True)

    # Build command
    cmd = [
        "yt-dlp",
        "--newline",
        "--progress",
        "--no-playlist",
        "--restrict-filenames",
        "--no-write-description",
        "--no-write-info-json",
        "--no-write-comments",
        "--no-write-subs",
        "--no-write-thumbnail",
        "--ignore-errors",
        "--abort-on-error",
    ]

    if fmt == "audio":
        cmd += [
            "-f", "bestaudio",
            "-x",
            "--audio-format", "mp3",
        ]
        if embed_metadata:
            cmd += [
                "--embed-metadata",
                "--embed-thumbnail",
                "--parse-metadata", "title:%(artist)s - %(track)s",
            ]
        output_template = os.path.join(temp_dir, "%(title)s.mp3")
    else:  # video
        if quality == "best":
            format_str = "bestvideo+bestaudio/best"
        else:
            h = quality.rstrip('p')
            format_str = f"bestvideo[height<={h}]+bestaudio/best[height<={h}]"
        cmd += [
            "-f", format_str,
            "--merge-output-format", "mp4",
        ]
        output_template = os.path.join(temp_dir, "%(title)s.mp4")

    cmd += ["-o", output_template, url]

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True
        )

        log_tail = deque(maxlen=20)
        last_percent = None
        start_time = time.time()

        # Read lines until process ends or timeout
        while True:
            line = process.stdout.readline()
            if not line:
                if process.poll() is not None:
                    break
                # No line yet, but still running – check timeout
                if time.time() - start_time > timeout:
                    process.kill()
                    process.wait()
                    return False, "Download timed out."
                time.sleep(0.1)   # avoid busy-waiting
                continue

            # Process the line
            log_tail.append(line)
            if verbose:
                print(line, end='', file=sys.stderr)

            pct = parse_progress_line(line)
            if pct is not None:
                last_percent = pct
                if progress_callback:
                    progress_callback(pct)

            # Check timeout after processing a line as well
            if time.time() - start_time > timeout:
                process.kill()
                process.wait()
                return False, "Download timed out."

        process.wait()

        if process.returncode != 0:
            tail = ''.join(log_tail)
            return False, f"yt-dlp exited with code {process.returncode}\n\nLast output:\n{tail}"

    except Exception as e:
        shutil.rmtree(temp_dir, ignore_errors=True)
        return False, f"Process error: {str(e)}"

    # Find valid media files (size > 0)
    media_files = [
        f for f in Path(temp_dir).glob("*")
        if f.suffix.lower() in ALLOWED_EXTENSIONS and f.stat().st_size > 0
    ]

    if not media_files:
        shutil.rmtree(temp_dir, ignore_errors=True)
        tail = ''.join(log_tail) if 'log_tail' in locals() else ""
        return False, f"No valid media file produced.\nLast output:\n{tail}"

    # Pick the largest (the real download)
    final_temp = max(media_files, key=lambda f: f.stat().st_size)

    # Move to main download dir with unique name if needed
    final_name = final_temp.name
    final_path = os.path.join(output_dir, final_name)

    counter = 1
    base, ext = os.path.splitext(final_name)
    while os.path.exists(final_path):
        final_path = os.path.join(output_dir, f"{base}_{counter}{ext}")
        counter += 1

    shutil.move(str(final_temp), final_path)
    shutil.rmtree(temp_dir, ignore_errors=True)

    return True, final_path
