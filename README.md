# Self-Hosted YouTube Downloader

A self-contained tool to download YouTube videos or audio using a web interface, a background worker, and a CLI – all running inside Docker.

> **Legal Disclaimer**: This tool may violate YouTube's Terms of Service. Use only for personal, legal purposes (e.g., downloading your own content). Respect copyright and the platform's rules.

## Features

- Web UI to submit URLs, monitor progress, and download finished files.
- Background processing using Celery + Redis (up to 2 concurrent downloads).
- CLI mode for headless / scripted usage.
- Full Docker Compose setup (web server, Redis, worker).

## Prerequisites

- Docker and Docker Compose installed on your system.

## Quick Start

1. Clone or create the project structure as shown.
2. Copy the example environment file and adjust if needed:
   ```bash
   cp .env.example .env
   ```
3. Start all services:
   ```bash
   docker-compose up -d
   ```
4. Open **http://localhost:8000** in your browser.

## Using the CLI

You can run CLI commands inside the same container without starting the web server:

```bash
# Download audio (MP3)
docker run --rm -v $(pwd)/downloads:/downloads youtube-downloader cli download --url "https://youtu.be/..." --format audio

# Download video
docker run --rm -v $(pwd)/downloads:/downloads youtube-downloader cli download --url "https://youtu.be/..." --format video

# List downloaded files
docker run --rm -v $(pwd)/downloads:/downloads youtube-downloader cli list
```

## Environment Variables

| Variable              | Default                 | Description                                      |
|-----------------------|-------------------------|--------------------------------------------------|
| `REDIS_URL`           | `redis://redis:6379/0`  | Redis connection URL (change only for custom setups) |
| `DOWNLOAD_DIR`        | `/downloads`            | Directory where downloads are stored inside the container |
| `BASIC_AUTH_USERNAME` | `<empty>`               | If set, enables HTTP Basic Auth on the web UI     |
| `BASIC_AUTH_PASSWORD` | `<empty>`               | Password for HTTP Basic Auth                      |

## Updating yt-dlp

To update yt-dlp to the latest version, rebuild the Docker image:

```bash
docker-compose build --no-cache
docker-compose up -d
```

## Architecture

- **Web**: FastAPI application serving the UI and REST API.
- **Worker**: Celery worker executing yt-dlp commands.
- **Redis**: Broker for Celery and temporary job status storage.
- **yt-dlp + ffmpeg**: Handle all video/audio fetching and conversion.

## Known Limitations

- Concurrency is limited to 2 simultaneous downloads by default (configurable in `CELERY_CONCURRENCY` via worker command).
- Server‑side rate limiting against YouTube is your own responsibility.
- Very long downloads may time out on certain proxy configurations; adjust `CELERY_TASK_TIME_LIMIT` if needed.

## Project Structure

```
youtube-downloader/
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── requirements.txt
├── README.md
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── tasks.py
│   ├── utils.py
│   ├── cli.py
│   ├── main.py
│   ├── templates/
│   │   └── index.html
├── scripts/
│   └── entrypoint.sh
└── downloads/   (created as a volume)
```

## License

This project is provided for educational and personal use. No warranty is given. Respect platform terms.





