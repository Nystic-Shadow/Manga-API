<div align="center">

<!-- Hero Banner -->
<img src="./assets/banner.svg" alt="Manga API Banner" width="100%" />

<br /><br />

<!-- Badges -->
<p>
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Docker-Dockerfile-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  <img src="https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge" alt="MIT License" />
</p>

<p>
  <a href="#overview">Overview</a> &middot;
  <a href="#use-cases">Use Cases</a> &middot;
  <a href="#features">Features</a> &middot;
  <a href="#specifications">Specs</a> &middot;
  <a href="#providers">Providers</a> &middot;
  <a href="#-quick-start">Quick Start</a> &middot;
  <a href="#-api-endpoints">Endpoints</a>
</p>

</div>

---

## Overview

**Manga API** is a self-hosted REST API built with FastAPI that scrapes and aggregates manga data from multiple sources into a single, consistent JSON interface. Browse catalogs, search titles, fetch metadata and chapter lists, and retrieve ordered panel images without writing or maintaining separate scrapers.

---

## Use Cases

- **Manga Reader Apps** — Power mobile or desktop reader apps (Flutter, React Native, Swift, Kotlin) with chapter lists and panel image URLs.
- **Manga Websites** — Build your own manga discovery and reading web app using clean JSON endpoints with built-in CORS support.
- **Bots & Automation** — Feed Discord, Telegram, or Slack bots with search results, trending lists, and latest chapter updates.
- **Aggregators & Dashboards** — Combine multiple providers behind one self-hosted endpoint for personal libraries, trackers, or research tools.
- **Private API Gateway** — Self-host on a VPS with optional `API_KEY` protection to serve only your own apps and services.

---

## Features

- **Unified REST Interface** — Consistent JSON envelope (`success`, `took`, `data`) across all manga discovery, search, metadata, chapter, and panel-image endpoints.
- **Multi-Provider Aggregation** — Modular provider adapters for Nato, Atsu, and Comix with automatic official MangaDex REST API fallback for search, chapter feeds, and page delivery.
- **Interactive API Explorer** — Built-in web UI at `/` featuring live origin detection, source filtering, endpoint search, editable path/query parameters, one-click URL copying, and in-browser request execution with latency and formatted JSON inspection.
- **Optional API Key Authentication** — Timing-safe key verification (`secrets.compare_digest`) via `X-API-Key`, `Authorization: Bearer`, or `?api_key=`, toggled purely through `API_KEY`.
- **Production Container Setup** — Slim Python 3.11 Docker image, Compose definition, reverse-proxy header forwarding (`--proxy-headers`), and a dedicated `/health` endpoint.
- **Thread-Safe HTTP Sessions** — Per-thread `requests.Session` management and `curl_cffi` client handling for concurrent FastAPI worker execution.

---

## Specifications

| Spec | Value |
|---|---|
| **Runtime** | Python 3.11+ |
| **Framework** | FastAPI + Uvicorn |
| **HTTP Clients** | `requests` (thread-local sessions), `curl_cffi` |
| **HTML / JSON Parsing** | BeautifulSoup4, structured SSR JSON extraction |
| **API Surface** | 12 manga endpoints + `/`, `/health`, `/docs`, `/openapi.json` |
| **Response Format** | JSON (`{ "success": bool, "took": float, "data": ... }`) |
| **Authentication** | `X-API-Key`, `Authorization: Bearer`, or `?api_key=` (env-controlled) |
| **Default Port** | `8000` (configurable via `PORT`) |
| **Healthcheck** | `GET /health` → `{"status": "ok", "auth_required": bool}` |
| **CORS** | Enabled for cross-origin API consumption |
| **Deployment** | Local Python, Docker, Docker Compose, Dokploy / reverse proxy |

---

## Providers

| Provider | Base Prefix | Capabilities | Engine |
|---|---|---|---|
| **Nato** | `/nato` | Home (popular & latest), details, chapters, panel images | Thread-local `requests.Session` + BeautifulSoup4 + chapter JSON API |
| **Atsu** | `/atsu` | Home (popular, recently updated, binge-worthy), search, details, chapters, panel images | `curl_cffi` JSON client targeting `/api/home2/*`, search, info & read endpoints |
| **Comix** | `/comix` | Home (trending, popular, latest updates, recently added, comments), details | `curl_cffi` + structured SSR `<script id="initial-data">` JSON parser |
| **MangaDex** *(integrated fallback)* | `/comix` | Search, paginated chapter feeds, high-res page server resolution | Official public REST API (`api.mangadex.org`) with `links.md` ID resolution and multi-language chapter fallback |

---

## 🚀 Quick Start

### Local (Python)

```bash
git clone https://github.com/Nystic-Shadow/Manga-API.git
cd Manga-API

# Install dependencies
pip install -r requirements.txt

# Optional: configure environment variables
cp .env.example .env

# Run the server
python api.py
```

Open your browser at `http://localhost:8000` (or your domain/IP). The docs UI automatically detects the current host!

- **Interactive Docs:** `/`
- **Swagger UI:** `/docs`
- **OpenAPI Schema:** `/openapi.json`
- **Healthcheck:** `/health`

---

## 🐳 Docker & VPS Deployment

### Docker Compose (Recommended for VPS)

```bash
git clone https://github.com/Nystic-Shadow/Manga-API.git
cd Manga-API

# Optional: create .env to set API_KEY or custom PORT
cp .env.example .env

docker compose up -d --build
```

Check container health:

```bash
docker compose ps
curl http://localhost:8000/health
```

### Standalone Docker

```bash
docker build -t manga-api .
docker run -d \
  --name manga-api \
  --restart unless-stopped \
  -p 8000:8000 \
  -e API_KEY="my-secret-key" \
  manga-api
```

### Dokploy / Reverse Proxy

- **Build Type:** `Dockerfile` (uses included `Dockerfile` & `.dockerignore`)
- **Port:** `8000` (configurable via `PORT` env var)
- **Healthcheck Path:** `/health`
- `uvicorn` runs with `--proxy-headers --forwarded-allow-ips='*'` so HTTPS reverse proxies (Traefik, Nginx, Caddy, Cloudflare) work out of the box.

---

## ⚙️ Environment Configuration

Copy `.env.example` to `.env` (or pass environment variables directly in Docker / Dokploy):

```env
# Optional: set API_KEY to require authentication on all API routes.
# Leave empty or omit to keep all endpoints publicly accessible.
API_KEY=my-secret-key

HOST=0.0.0.0
PORT=8000
```

| Variable | Default | Description |
|---|---|---|
| `API_KEY` | *(empty)* | Optional secret key. When set, all `/nato/*`, `/atsu/*`, and `/comix/*` routes require auth. When empty, all routes are public. |
| `HOST` | `0.0.0.0` | Network interface to bind. |
| `PORT` | `8000` | Port for FastAPI / Uvicorn. |

> Real system/container environment variables always take precedence over `.env`.

---

## 🔐 Authentication

When `API_KEY` is configured, pass the key using **any** of the three supported methods:

```bash
# 1. X-API-Key header (recommended)
curl -H "X-API-Key: my-secret-key" https://your-domain.com/nato/home

# 2. Authorization Bearer header
curl -H "Authorization: Bearer my-secret-key" https://your-domain.com/atsu/home

# 3. Query parameter
curl "https://your-domain.com/comix/home?api_key=my-secret-key"
```

Missing or invalid keys return:

```json
HTTP 401 Unauthorized
{ "detail": "Invalid or missing API key" }
```

The following utility routes stay publicly accessible so monitoring and docs always load:
`/`, `/docs`, `/redoc`, `/openapi.json`, `/health`, `/favicon.ico`.

> Inside the built-in `/` docs UI, paste your key into the **API key** input bar to automatically send `X-API-Key` with live **Send Request** calls.

---

## 📡 API Endpoints

### System

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Interactive documentation UI (auto-detects base URL) |
| `GET` | `/health` | Healthcheck returning `{"status": "ok", "auth_required": bool}` |
| `GET` | `/docs` | Swagger UI |
| `GET` | `/openapi.json` | OpenAPI 3 specification |

### Nato (`/nato`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/nato/home` | Popular carousel & latest manga releases |
| `GET` | `/nato/manga/{slug}/details` | Metadata & full chapter list |
| `GET` | `/nato/manga/{manga_slug}/{chapter_slug}/images` | Ordered panel image URLs |

### Atsu (`/atsu`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/atsu/home` | Popular, recently updated & binge-worthy sections |
| `GET` | `/atsu/search?keyword={q}&limit=12` | Search titles by keyword |
| `GET` | `/atsu/manga/{manga_id}/details` | Metadata & full chapter list |
| `GET` | `/atsu/manga/{manga_id}/chapter/{chapter_id}/images` | Panel image URLs |

### Comix (`/comix`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/comix/home` | Trending, popular, latest updates, recently added & comments |
| `GET` | `/comix/search?keyword={q}&limit=20&page=1&order=relevance&genres=` | Search with pagination & sorting (uses MangaDex API fallback) |
| `GET` | `/comix/manga/{id_or_slug}/details` | Full metadata (supports Comix IDs & MangaDex UUIDs) |
| `GET` | `/comix/manga/{hash_id}/chapters?page=1&limit=20&order=desc` | Paginated chapter list (uses MangaDex API fallback) |
| `GET` | `/comix/manga/{hash_id}/{chapter_id}/{chapter_number}/images` | Panel image URLs (uses MangaDex API fallback) |

### Example Response

```json
{
  "success": true,
  "took": 0.13,
  "data": { ... }
}
```

---

## 📁 Project Structure

```text
Manga-API/
├── api.py               # FastAPI app, auth middleware, healthcheck & interactive UI
├── nato.py              # Nato source module (thread-safe requests session)
├── atsu.py              # Atsu source module (curl_cffi)
├── scraper.py           # Comix source module + official MangaDex API fallback
├── requirements.txt     # Python dependencies
├── Dockerfile           # Production container image with healthcheck
├── docker-compose.yml   # VPS / Compose deployment config
├── .env.example         # Environment configuration template
├── .dockerignore
├── .gitignore
└── LICENSE
```

---

## 👨‍💻 Credits

- **Developed by:** [Nystic Shadow](https://github.com/Nystic-Shadow)
- **GitHub Profile:** https://github.com/Nystic-Shadow
- **Repository:** https://github.com/Nystic-Shadow/Manga-API

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for the full license text.

You are free to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of this software, subject to including the original copyright notice and permission notice. The software is provided **"as is"**, without warranty of any kind.

---

<div align="center">

<a href="https://github.com/Nystic-Shadow">
  <img src="./assets/footer.svg" width="100%" alt="Developed by Nystic Shadow" />
</a>

</div>
