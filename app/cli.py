import os
import click
from .utils import run_download, get_file_size
from .config import settings

@click.group()
def cli():
    """YouTube + X Downloader CLI"""
    pass

@cli.command()
@click.option('--url', required=True, help='YouTube/Twitter video URL')
@click.option('--format', 'fmt', type=click.Choice(['video', 'audio']), default='video', help='Download format')
@click.option('--output-dir', default=settings.DOWNLOAD_DIR, help='Output directory')
@click.option('--quality', default='best', help='Video quality (best, 1080p, 720p, 480p)')
@click.option('--embed-metadata', is_flag=True, help='Embed metadata (YouTube audio only)')
@click.option('--platform', type=click.Choice(['youtube', 'x']), default='youtube', help='Source platform')
@click.option('--verbose', is_flag=True, help='Show full yt-dlp output')
def download(url, fmt, output_dir, quality, embed_metadata, platform, verbose):
    """Download a video or audio."""
    if not os.path.isdir(output_dir):
        click.echo(f"Output directory does not exist: {output_dir}", err=True)
        return
    click.echo(f"Starting {fmt} download for: {url} (platform: {platform})")
    def progress(pct):
        click.echo(f"\rProgress: {pct}%", nl=False)
    success, result = run_download(
        url, fmt, output_dir,
        quality=quality,
        embed_metadata=embed_metadata,
        platform=platform,
        progress_callback=progress,
        verbose=verbose
    )
    click.echo("")
    if success:
        size = get_file_size(result)
        click.echo(f"Download completed: {result} ({size})")
    else:
        click.echo(f"Download failed:\n{result}", err=True)

@cli.command()
@click.option('--output-dir', default=settings.DOWNLOAD_DIR, help='Download directory')
def list(output_dir):
    """List all downloaded files."""
    if not os.path.isdir(output_dir):
        click.echo(f"Directory not found: {output_dir}", err=True)
        return
    files = [f for f in os.listdir(output_dir) if os.path.isfile(os.path.join(output_dir, f))]
    if not files:
        click.echo("No downloaded files.")
        return
    for f in files:
        path = os.path.join(output_dir, f)
        size = get_file_size(path)
        click.echo(f"{f} ({size})")

if __name__ == '__main__':
    cli()
