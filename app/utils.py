import os
import re
import subprocess
from collections import deque
from typing import Optional
from .config import settings

def parse_progress_line(line: str) -> Optional[int]:
    """Extract download percentage from yt-dlp progress line."""
    match = re.search(r'\[download\]\s+([\d.]+)%', line)
    if match:
        try:
            return int(float(match.group(1)))
        except ValueError:
            pass
    return None

def get_file_size(path: str) -> str:
    """Return human-readable file size."""
    size_bytes = os.path.getsize(path)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"

def run_download(url: str, fmt: str, output_dir: str, quality: str = "best",
                 embed_metadata: bool = False, progress_callback=None,
                 verbose=False) -> tuple[bool, str]:
    output_template = os.path.join(output_dir, "%(title)s.%(ext)s")
    cmd = ["yt-dlp", "--newline", "--progress", "--no-playlist"]

    if fmt == "audio":
        cmd += ["-f", "bestaudio", "-x", "--audio-format", "mp3"]
        if embed_metadata:
            cmd += [
                "--embed-metadata",          # copy available metadata (title, uploader, etc.)
                "--embed-thumbnail",         # embed cover art
                "--parse-metadata", "title:%(artist)s - %(track)s",  # try to split artist - track
            ]
    else:
        if quality == "best":
            format_str = "bestvideo+bestaudio/best"
        else:
            height = quality.rstrip('p')
            format_str = f"bestvideo[height<={height}]+bestaudio/best[height<={height}]"
        cmd += ["-f", format_str]

    cmd += ["-o", output_template, url]


    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True
        )

        last_percent = None
        # Keep the last 20 lines of output for error reporting
        log_tail = deque(maxlen=20)

        while True:
            line = process.stdout.readline()
            if not line and process.poll() is not None:
                break
            if line:
                log_tail.append(line)
                if verbose:
                    print(line, end='', file=__import__('sys').stderr)
                pct = parse_progress_line(line)
                if pct is not None:
                    last_percent = pct
                    if progress_callback:
                        progress_callback(pct)

        process.wait()

        if process.returncode != 0:
            # Return last lines as error context
            tail = ''.join(log_tail)
            return False, f"yt-dlp exited with code {process.returncode}\n\nLast output:\n{tail}"

        if last_percent is None:
            return False, "No progress data received (invalid URL?)"

        # Locate the newest file
        files = [os.path.join(output_dir, f) for f in os.listdir(output_dir)
                 if os.path.isfile(os.path.join(output_dir, f))]
        if not files:
            return False, "No output file found"
        newest = max(files, key=os.path.getmtime)
        return True, newest

    except Exception as e:
        return False, str(e)
