# Shorty

A tiny URL shortener. You paste a long link, you get a short one back. That's it.

**Live:** https://bekzat.codes

## Why I built this

Honestly, the shortener itself isn't the point. I made this project to practice DevOps stuff: Docker, docker compose, CI/CD with GitHub Actions, and deploying to a real server. I also got to play a bit with FastAPI and React along the way, but that was more of a side quest.

It turned out to be a really fun project. Going from "it works on my laptop" to "every merge to main goes live on its own" felt great.

## Stack

- **Backend:** FastAPI + Postgres (psycopg)
- **Frontend:** React + TypeScript + Vite + Tailwind
- **Infra:** Docker (multi-stage builds), docker compose, nginx
- **CI/CD:** GitHub Actions + GitHub Container Registry (GHCR)
- **Server:** Ubuntu VM on Azure (1 GB RAM, so everything is kept pretty lean)

## How it works

```
browser → nginx (:80) ─┬─ static files (React build)
                       └─ /api/*, /<code> → FastAPI → Postgres
```

nginx serves the built frontend and proxies everything else to the backend. Only port 80 is open to the outside. The backend and database live inside the Docker network.

## Deploy

The server is live, and **every change merged into `main` updates production automatically.**

Here's what happens on each push to `main`:

1. Backend tests run with pytest against a real Postgres
2. The frontend gets type-checked and built
3. If both pass, prod images are built and pushed to GHCR
4. GitHub Actions SSHes into the server, copies `docker-compose.yml`, then does `docker compose pull && up -d`

The server never builds anything and never sees the source code. It only pulls ready images. Pull requests run the checks too, but deploy only happens from `main`.

## Running locally

Dev mode, with hot reload for both backend and frontend:

```bash
docker compose -f docker-compose.dev.yml up
```

Then open http://localhost:5173.

Running the tests:

```bash
docker compose -f docker-compose.dev.yml exec backend pytest
```

Running the prod-like stack locally:

```bash
cp .env.example .env   # set DB_PASSWORD
docker compose up -d --build
```

Then open http://localhost:8080.

## What's next

- HTTPS with a proper domain
- Maybe some click stats for links
