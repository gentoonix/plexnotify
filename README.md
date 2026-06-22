# PlexNotify

A simple self-hosted tool to send mass emails to your Plex users via Tautulli.

## Features

- Add up to 5 Tautulli servers
- Add up to 3 email accounts (SMTP or Gmail OAuth)
- Pull user email lists directly from Tautulli API
- Select all or specific users per server
- Compose and send custom messages in one click

## Quick Start

```yaml
services:
  plexnotify:
    image: gentoonix/plexnotify:latest
    container_name: plexnotify
    restart: unless-stopped
    ports:
      - "8082:8080"
    volumes:
      - ./data:/app/data
```

Then open `http://your-server:8082`

## Setup

1. **Email Accounts** — Add an SMTP account (Gmail app password works great) or Gmail OAuth
2. **Servers** — Add your Tautulli instance(s) with URL and API key
3. **Compose** — Select a server, pick recipients, write your message, send

## Gmail SMTP (easiest)

Use SMTP with an [App Password](https://myaccount.google.com/apppasswords):
- Host: `smtp.gmail.com`
- Port: `587`
- TLS: enabled

## Building Locally

```bash
docker compose up --build
```

## GitHub Actions (DockerHub)

Add these secrets to your GitHub repo:
- `DOCKERHUB_USERNAME`
- `DOCKERHUB_TOKEN`

Every push to `main` auto-builds and pushes to DockerHub.
