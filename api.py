from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pathlib import Path
import os
import secrets
import scraper as comix
import atsu
import nato
import time
from typing import Optional


def _load_dotenv_file(env_path: Path) -> None:
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


_load_dotenv_file(Path(__file__).resolve().parent / ".env")


def get_configured_api_key() -> str:
    return (os.getenv("API_KEY") or os.getenv("api_key") or "").strip()


PUBLIC_PATHS = {"/", "/docs", "/redoc", "/openapi.json", "/health", "/favicon.ico"}

app = FastAPI(
    title="Manga API",
    description="Unified REST API for manga sources",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def api_key_auth_middleware(request: Request, call_next):
    configured_key = get_configured_api_key()
    if not configured_key or request.method == "OPTIONS" or request.url.path in PUBLIC_PATHS:
        return await call_next(request)

    provided_key = request.headers.get("x-api-key") or ""
    if not provided_key:
        auth_header = request.headers.get("authorization") or ""
        if auth_header.lower().startswith("bearer "):
            provided_key = auth_header[7:].strip()
    if not provided_key:
        provided_key = request.query_params.get("api_key") or ""

    if not provided_key or not secrets.compare_digest(provided_key, configured_key):
        return JSONResponse(
            status_code=401,
            content={"detail": "Invalid or missing API key"},
        )
    return await call_next(request)

DOCS_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Manga API — Documentation</title>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='%236366f1'/%3E%3Cstop offset='1' stop-color='%2322d3ee'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='32' height='32' rx='8' fill='url(%23g)'/%3E%3Ctext x='16' y='21' font-family='monospace' font-size='16' font-weight='700' text-anchor='middle' fill='%23080a0f'%3EM%3C/text%3E%3C/svg%3E" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    :root {
      --bg: #080a0f;
      --surface: #0f131b;
      --surface-2: #151b26;
      --surface-3: #1c2433;
      --border: #232c3d;
      --border-strong: #314059;
      --text: #e8edf5;
      --text-2: #9aa7bc;
      --text-3: #6c7a91;
      --accent: #6366f1;
      --accent-2: #22d3ee;
      --get-bg: rgba(34, 197, 94, 0.12);
      --get-border: rgba(34, 197, 94, 0.32);
      --get-text: #4ade80;
      --err-text: #f87171;
      --radius: 12px;
      --radius-sm: 8px;
      --mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
      --sans: 'Inter', system-ui, -apple-system, sans-serif;
    }

    html { scroll-behavior: smooth; color-scheme: dark; }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: var(--sans);
      line-height: 1.6;
      min-height: 100vh;
      -webkit-font-smoothing: antialiased;
    }

    a { color: inherit; }
    button, input { font: inherit; color: inherit; }
    :focus-visible { outline: 2px solid var(--accent-2); outline-offset: 2px; }

    .topbar {
      position: sticky;
      top: 0;
      z-index: 20;
      background: rgba(8, 10, 15, 0.86);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
    }
    .topbar-inner {
      max-width: 1040px;
      margin: 0 auto;
      padding: 14px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
    }
    .brand {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      font-weight: 700;
      font-size: 15px;
      letter-spacing: -0.01em;
      text-decoration: none;
    }
    .brand-mark {
      width: 28px;
      height: 28px;
      border-radius: 8px;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      display: grid;
      place-items: center;
      font-family: var(--mono);
      font-size: 13px;
      font-weight: 700;
      color: #080a0f;
    }
    .version-tag {
      font-family: var(--mono);
      font-size: 11px;
      color: var(--text-2);
      background: var(--surface-2);
      border: 1px solid var(--border);
      padding: 2px 8px;
      border-radius: 999px;
      font-weight: 500;
    }
    .topbar-right {
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }
    .origin-pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 5px 6px 5px 12px;
      font-family: var(--mono);
      font-size: 12px;
      color: var(--accent-2);
    }
    .dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--get-text);
      box-shadow: 0 0 0 3px rgba(74, 222, 128, 0.18);
      flex-shrink: 0;
    }
    .gh-link {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      font-size: 13px;
      font-weight: 500;
      color: var(--text-2);
      text-decoration: none;
      padding: 6px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface);
      transition: border-color 0.15s, color 0.15s, background 0.15s;
    }
    .gh-link:hover {
      color: var(--text);
      border-color: var(--border-strong);
      background: var(--surface-2);
    }

    .container {
      max-width: 1040px;
      margin: 0 auto;
      padding: 48px 24px 80px;
    }

    .hero {
      padding: 16px 0 36px;
      border-bottom: 1px solid var(--border);
    }
    .hero-kicker {
      font-family: var(--mono);
      font-size: 12px;
      color: var(--accent-2);
      margin-bottom: 14px;
    }
    .hero h1 {
      font-size: clamp(2rem, 4.4vw, 3rem);
      font-weight: 700;
      letter-spacing: -0.03em;
      line-height: 1.1;
      margin-bottom: 14px;
    }
    .hero h1 span {
      background: linear-gradient(90deg, #a5b4fc, var(--accent-2));
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      background-clip: text;
    }
    .hero p {
      max-width: 60ch;
      color: var(--text-2);
      font-size: 15.5px;
      margin-bottom: 24px;
    }
    .hero-meta {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      align-items: center;
    }
    .meta-chip {
      font-size: 12.5px;
      color: var(--text-2);
      background: var(--surface);
      border: 1px solid var(--border);
      padding: 6px 12px;
      border-radius: var(--radius-sm);
    }
    .meta-chip strong { color: var(--text); font-weight: 600; }
    .meta-chip a { color: var(--accent-2); text-decoration: none; font-weight: 500; }
    .meta-chip a:hover { text-decoration: underline; }

    .controls {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      flex-wrap: wrap;
      margin: 28px 0 22px;
    }
    .tabs {
      display: inline-flex;
      background: var(--surface);
      border: 1px solid var(--border);
      padding: 4px;
      border-radius: 10px;
      gap: 4px;
      flex-wrap: wrap;
    }
    .tab {
      border: 0;
      background: transparent;
      color: var(--text-2);
      padding: 7px 14px;
      border-radius: 7px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      transition: background 0.15s, color 0.15s;
    }
    .tab:hover { color: var(--text); }
    .tab[aria-pressed="true"] { background: var(--surface-3); color: var(--text); }

    .search-box {
      position: relative;
      flex: 1;
      min-width: 220px;
      max-width: 340px;
    }
    .search-box input {
      width: 100%;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 9px 14px 9px 36px;
      font-size: 13.5px;
      color: var(--text);
      transition: border-color 0.15s;
    }
    .search-box input::placeholder { color: var(--text-3); }
    .search-box input:focus { border-color: var(--accent); outline: none; }
    .search-box svg {
      position: absolute;
      left: 12px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--text-3);
      pointer-events: none;
    }

    .group-title {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-family: var(--mono);
      font-size: 11.5px;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      color: var(--text-3);
      margin: 28px 0 12px;
    }

    .endpoint {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      margin-bottom: 12px;
      overflow: hidden;
      transition: border-color 0.15s;
    }
    .endpoint:hover { border-color: var(--border-strong); }
    .endpoint.open { border-color: #3a4a6b; }

    .ep-toggle {
      width: 100%;
      display: flex;
      align-items: center;
      gap: 14px;
      padding: 16px 20px;
      background: transparent;
      border: 0;
      text-align: left;
      cursor: pointer;
    }
    .method {
      flex-shrink: 0;
      font-family: var(--mono);
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.06em;
      padding: 4px 9px;
      border-radius: 6px;
      background: var(--get-bg);
      border: 1px solid var(--get-border);
      color: var(--get-text);
    }
    .ep-main { flex: 1; min-width: 0; }
    .ep-path {
      font-family: var(--mono);
      font-size: 14px;
      font-weight: 500;
      color: var(--text);
      word-break: break-word;
    }
    .ep-path .param { color: var(--accent-2); }
    .ep-desc { font-size: 13px; color: var(--text-2); margin-top: 2px; }
    .ep-source {
      font-family: var(--mono);
      font-size: 11px;
      color: var(--text-3);
      background: var(--surface-2);
      border: 1px solid var(--border);
      padding: 3px 8px;
      border-radius: 6px;
      flex-shrink: 0;
    }
    .chevron { flex-shrink: 0; color: var(--text-3); transition: transform 0.2s; }
    .endpoint.open .chevron { transform: rotate(180deg); }

    .ep-body {
      display: none;
      padding: 0 20px 20px;
      border-top: 1px solid var(--border);
    }
    .endpoint.open .ep-body { display: block; }

    .sub-label {
      font-family: var(--mono);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      color: var(--text-3);
      margin: 18px 0 10px;
    }

    .params-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
      gap: 10px;
    }
    .param-field {
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 10px 12px;
    }
    .param-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 6px;
    }
    .param-name { font-family: var(--mono); font-size: 12.5px; color: var(--accent-2); font-weight: 500; }
    .badge-req, .badge-opt {
      font-size: 10px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      padding: 1px 6px;
      border-radius: 4px;
    }
    .badge-req { color: #fb923c; background: rgba(251, 146, 60, 0.14); }
    .badge-opt { color: var(--text-3); background: var(--surface-3); }
    .param-field input {
      width: 100%;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 6px 9px;
      font-family: var(--mono);
      font-size: 12.5px;
      color: var(--text);
    }
    .param-field input:focus { border-color: var(--accent-2); outline: none; }
    .param-hint { font-size: 11.5px; color: var(--text-3); margin-top: 5px; }

    .url-bar {
      display: flex;
      align-items: center;
      gap: 8px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      padding: 8px 10px;
      flex-wrap: wrap;
    }
    .url-text {
      flex: 1;
      min-width: 180px;
      font-family: var(--mono);
      font-size: 12.5px;
      color: var(--text);
      word-break: break-all;
    }
    .btn {
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      border-radius: 7px;
      padding: 6px 12px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
      transition: background 0.15s, border-color 0.15s;
      white-space: nowrap;
    }
    .btn:hover { background: var(--surface-3); border-color: var(--border-strong); }
    .btn-primary { background: var(--accent); border-color: var(--accent); color: #ffffff; }
    .btn-primary:hover { background: #5558e6; border-color: #5558e6; }
    .btn-sm { padding: 4px 10px; font-size: 11.5px; border-radius: 999px; }
    .btn.copied { color: var(--get-text); border-color: var(--get-border); }

    .resp-box {
      margin-top: 12px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
      overflow: hidden;
      display: none;
    }
    .resp-box.visible { display: block; }
    .resp-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 8px 12px;
      background: var(--surface-2);
      border-bottom: 1px solid var(--border);
      font-family: var(--mono);
      font-size: 12px;
    }
    .resp-status.ok { color: var(--get-text); }
    .resp-status.err { color: var(--err-text); }
    .resp-meta { color: var(--text-3); }
    .resp-pre {
      padding: 14px;
      max-height: 360px;
      overflow: auto;
      font-family: var(--mono);
      font-size: 12px;
      line-height: 1.55;
      color: #cbd5e1;
      white-space: pre-wrap;
      word-break: break-word;
    }

    .empty {
      text-align: center;
      padding: 40px 20px;
      color: var(--text-3);
      border: 1px dashed var(--border);
      border-radius: var(--radius);
      display: none;
    }

    footer {
      border-top: 1px solid var(--border);
      margin-top: 56px;
      padding: 28px 24px 40px;
    }
    .footer-inner {
      max-width: 1040px;
      margin: 0 auto;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
      font-size: 13px;
      color: var(--text-2);
    }
    .footer-inner a { color: var(--accent-2); text-decoration: none; font-weight: 500; }
    .footer-inner a:hover { text-decoration: underline; }
    .footer-links { display: flex; align-items: center; gap: 18px; }

    @media (max-width: 640px) {
      .container { padding: 32px 16px 60px; }
      .topbar-inner { padding: 12px 16px; }
      .ep-source { display: none; }
      .origin-pill { max-width: 100%; overflow: hidden; text-overflow: ellipsis; }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="/">
        <span class="brand-mark">M</span>
        <span>Manga API</span>
        <span class="version-tag">v1.0.0</span>
      </a>
      <div class="topbar-right">
        <div class="origin-pill" title="Auto-detected base URL from current browser origin">
          <span class="dot"></span>
          <span id="origin-text">Detecting...</span>
          <button type="button" class="btn btn-sm" id="copy-origin">Copy</button>
        </div>
        <a class="gh-link" href="https://github.com/Nystic-Shadow" target="_blank" rel="noopener noreferrer">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.57.11.78-.25.78-.55 0-.27-.01-1.17-.02-2.12-3.2.7-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.04-.71.08-.7.08-.7 1.15.08 1.76 1.18 1.76 1.18 1.02 1.75 2.68 1.25 3.33.95.1-.74.4-1.25.73-1.53-2.55-.29-5.24-1.28-5.24-5.68 0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.76 0c2.2-1.49 3.16-1.18 3.16-1.18.63 1.58.24 2.75.12 3.04.74.8 1.18 1.83 1.18 3.08 0 4.41-2.69 5.38-5.25 5.67.41.35.78 1.05.78 2.12 0 1.53-.01 2.76-.01 3.14 0 .31.21.67.79.55A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z"/></svg>
          <span>Nystic Shadow</span>
        </a>
      </div>
    </div>
  </header>

  <main class="container">
    <section class="hero">
      <div class="hero-kicker">REST API &middot; JSON &middot; Interactive Docs</div>
      <h1>Explore <span>Manga API</span></h1>
      <p>
        Unified REST endpoints for manga discovery, search, metadata, chapters, and panel images.
        Every URL below automatically adapts to the host you open this page from.
      </p>
      <div class="hero-meta">
        <span class="meta-chip"><strong>12</strong> Endpoints</span>
        <span class="meta-chip"><strong>3</strong> Sources (Nato, Atsu, Comix)</span>
        <span class="meta-chip">Schema: <a href="/openapi.json" target="_blank" rel="noopener">/openapi.json</a></span>
        <span class="meta-chip">Developed by <a href="https://github.com/Nystic-Shadow" target="_blank" rel="noopener noreferrer">Nystic Shadow</a></span>
      </div>
    </section>

    <div class="controls">
      <div class="tabs" role="tablist" aria-label="Filter endpoints by source">
        <button type="button" class="tab" data-filter="all" aria-pressed="true">All</button>
        <button type="button" class="tab" data-filter="nato" aria-pressed="false">Nato</button>
        <button type="button" class="tab" data-filter="atsu" aria-pressed="false">Atsu</button>
        <button type="button" class="tab" data-filter="comix" aria-pressed="false">Comix</button>
      </div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;flex:1;justify-content:flex-end;">
        <div class="search-box" style="max-width:220px;min-width:170px;">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/></svg>
          <input type="password" id="api-key-input" placeholder="API key (optional)" aria-label="API key" autocomplete="off" />
        </div>
        <div class="search-box" style="max-width:240px;min-width:180px;">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
          <input type="search" id="search-input" placeholder="Filter endpoints..." aria-label="Filter endpoints" />
        </div>
      </div>
    </div>

    <div id="endpoints-root"></div>
    <div id="empty-state" class="empty">No endpoints match your filter.</div>
  </main>

  <footer>
    <div class="footer-inner">
      <div><strong>Manga API</strong> &middot; Developed by <a href="https://github.com/Nystic-Shadow" target="_blank" rel="noopener noreferrer">Nystic Shadow</a></div>
      <div class="footer-links">
        <a href="/openapi.json" target="_blank" rel="noopener">OpenAPI JSON</a>
        <a href="/docs" target="_blank" rel="noopener">Swagger UI</a>
        <a href="https://github.com/Nystic-Shadow" target="_blank" rel="noopener noreferrer">GitHub</a>
      </div>
    </div>
  </footer>

  <script>
    const BASE_URL = window.location.origin;

    const ENDPOINTS = [
      { id: "nato-home", source: "nato", sourceLabel: "Nato", path: "/nato/home", desc: "Fetch popular carousel and latest manga releases.", params: [] },
      { id: "nato-details", source: "nato", sourceLabel: "Nato", path: "/nato/manga/{slug}/details", desc: "Get metadata and full chapter list for a title.", params: [
        { name: "slug", in: "path", required: true, value: "god-of-blackfield", hint: "Manga slug from /nato/home" }
      ]},
      { id: "nato-images", source: "nato", sourceLabel: "Nato", path: "/nato/manga/{manga_slug}/{chapter_slug}/images", desc: "Get ordered panel image URLs for a chapter.", params: [
        { name: "manga_slug", in: "path", required: true, value: "god-of-blackfield", hint: "Manga slug" },
        { name: "chapter_slug", in: "path", required: true, value: "chapter-1", hint: "Chapter ID from details" }
      ]},
      { id: "atsu-home", source: "atsu", sourceLabel: "Atsu", path: "/atsu/home", desc: "Fetch trending and latest homepage sections.", params: [] },
      { id: "atsu-search", source: "atsu", sourceLabel: "Atsu", path: "/atsu/search", desc: "Search manga titles by keyword.", params: [
        { name: "keyword", in: "query", required: true, value: "solo leveling", hint: "Search query" },
        { name: "limit", in: "query", required: false, value: "12", hint: "Max results (default: 12)" }
      ]},
      { id: "atsu-details", source: "atsu", sourceLabel: "Atsu", path: "/atsu/manga/{manga_id}/details", desc: "Get manga metadata and full chapter list.", params: [
        { name: "manga_id", in: "path", required: true, value: "v8Kbg", hint: "Manga ID" }
      ]},
      { id: "atsu-images", source: "atsu", sourceLabel: "Atsu", path: "/atsu/manga/{manga_id}/chapter/{chapter_id}/images", desc: "Get panel image URLs for a chapter.", params: [
        { name: "manga_id", in: "path", required: true, value: "v8Kbg", hint: "Manga ID" },
        { name: "chapter_id", in: "path", required: true, value: "SRw28", hint: "Chapter ID" }
      ]},
      { id: "comix-home", source: "comix", sourceLabel: "Comix", path: "/comix/home", desc: "Fetch trending, popular, and recently added titles.", params: [] },
      { id: "comix-search", source: "comix", sourceLabel: "Comix", path: "/comix/search", desc: "Search manga with optional sorting and genre filters.", params: [
        { name: "keyword", in: "query", required: true, value: "martial arts", hint: "Search query" },
        { name: "limit", in: "query", required: false, value: "20", hint: "Default: 20" },
        { name: "page", in: "query", required: false, value: "1", hint: "Default: 1" },
        { name: "order", in: "query", required: false, value: "relevance", hint: "Sort order" },
        { name: "genres", in: "query", required: false, value: "", hint: "Comma-separated genre IDs" }
      ]},
      { id: "comix-details", source: "comix", sourceLabel: "Comix", path: "/comix/manga/{id_or_slug}/details", desc: "Get metadata for a specific manga.", params: [
        { name: "id_or_slug", in: "path", required: true, value: "q9w8x", hint: "Manga ID or slug" }
      ]},
      { id: "comix-chapters", source: "comix", sourceLabel: "Comix", path: "/comix/manga/{hash_id}/chapters", desc: "Get paginated chapter list for a manga.", params: [
        { name: "hash_id", in: "path", required: true, value: "q9w8x", hint: "Manga hash ID" },
        { name: "page", in: "query", required: false, value: "1", hint: "Default: 1" },
        { name: "limit", in: "query", required: false, value: "20", hint: "Default: 20" },
        { name: "order", in: "query", required: false, value: "desc", hint: "asc or desc" }
      ]},
      { id: "comix-images", source: "comix", sourceLabel: "Comix", path: "/comix/manga/{hash_id}/{chapter_id}/{chapter_number}/images", desc: "Get panel image URLs for a chapter.", params: [
        { name: "hash_id", in: "path", required: true, value: "q9w8x", hint: "Manga hash ID" },
        { name: "chapter_id", in: "path", required: true, value: "7217264", hint: "Chapter ID" },
        { name: "chapter_number", in: "path", required: true, value: "0", hint: "Chapter number" }
      ]}
    ];

    const originText = document.getElementById("origin-text");
    const copyOriginBtn = document.getElementById("copy-origin");
    const apiKeyInput = document.getElementById("api-key-input");
    originText.textContent = BASE_URL;
    try {
      apiKeyInput.value = sessionStorage.getItem("manga_api_key") || "";
      apiKeyInput.addEventListener("input", () => {
        sessionStorage.setItem("manga_api_key", apiKeyInput.value.trim());
      });
    } catch {}
    fetch(BASE_URL + "/health")
      .then(r => r.json())
      .then(h => {
        if (h && h.auth_required) {
          apiKeyInput.placeholder = "API key (required)";
        }
      })
      .catch(() => {});

    function copyText(text, btn) {
      const done = () => {
        const orig = btn.textContent;
        btn.textContent = "Copied";
        btn.classList.add("copied");
        setTimeout(() => { btn.textContent = orig; btn.classList.remove("copied"); }, 1500);
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(done).catch(() => {});
      } else {
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        ta.remove();
        done();
      }
    }

    copyOriginBtn.addEventListener("click", () => copyText(BASE_URL, copyOriginBtn));

    function formatPathHtml(path) {
      return path.replace(/\{([^}]+)\}/g, '<span class="param">{$1}</span>');
    }

    function buildUrl(ep, values) {
      let path = ep.path;
      const qs = new URLSearchParams();
      for (const p of ep.params) {
        const raw = (values[p.name] ?? "").trim();
        if (p.in === "path") {
          path = path.replace("{" + p.name + "}", encodeURIComponent(raw || p.value));
        } else if (raw !== "") {
          qs.set(p.name, raw);
        }
      }
      const query = qs.toString();
      return BASE_URL + path + (query ? "?" + query : "");
    }

    function createEndpointCard(ep) {
      const card = document.createElement("article");
      card.className = "endpoint";
      card.dataset.source = ep.source;

      const values = {};
      for (const p of ep.params) values[p.name] = p.value;

      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "ep-toggle";
      toggle.setAttribute("aria-expanded", "false");
      toggle.innerHTML =
        '<span class="method">GET</span>' +
        '<div class="ep-main">' +
          '<div class="ep-path">' + formatPathHtml(ep.path) + '</div>' +
          '<div class="ep-desc">' + ep.desc + '</div>' +
        '</div>' +
        '<span class="ep-source">' + ep.sourceLabel + '</span>' +
        '<svg class="chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';

      const body = document.createElement("div");
      body.className = "ep-body";

      const urlLabel = document.createElement("div");
      urlLabel.className = "sub-label";
      urlLabel.textContent = "Request URL (Auto-detected)";

      const urlBar = document.createElement("div");
      urlBar.className = "url-bar";

      const urlText = document.createElement("span");
      urlText.className = "url-text";
      urlText.textContent = buildUrl(ep, values);

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "btn";
      copyBtn.textContent = "Copy URL";

      const tryBtn = document.createElement("button");
      tryBtn.type = "button";
      tryBtn.className = "btn btn-primary";
      tryBtn.textContent = "Send Request";

      urlBar.append(urlText, copyBtn, tryBtn);

      if (ep.params.length > 0) {
        const pLabel = document.createElement("div");
        pLabel.className = "sub-label";
        pLabel.textContent = "Parameters";
        body.appendChild(pLabel);

        const grid = document.createElement("div");
        grid.className = "params-grid";
        for (const p of ep.params) {
          const field = document.createElement("div");
          field.className = "param-field";
          const head = document.createElement("div");
          head.className = "param-head";
          const nameEl = document.createElement("span");
          nameEl.className = "param-name";
          nameEl.textContent = p.name;
          const badge = document.createElement("span");
          badge.className = p.required ? "badge-req" : "badge-opt";
          badge.textContent = p.required ? "required" : "optional";
          head.append(nameEl, badge);

          const input = document.createElement("input");
          input.type = "text";
          input.value = p.value;
          input.placeholder = p.in === "path" ? p.value : "empty";
          input.setAttribute("aria-label", p.name);
          input.addEventListener("input", () => {
            values[p.name] = input.value;
            urlText.textContent = buildUrl(ep, values);
          });

          const hint = document.createElement("div");
          hint.className = "param-hint";
          hint.textContent = p.hint;

          field.append(head, input, hint);
          grid.appendChild(field);
        }
        body.appendChild(grid);
      }

      const respBox = document.createElement("div");
      respBox.className = "resp-box";
      respBox.innerHTML =
        '<div class="resp-head">' +
          '<span class="resp-status"></span>' +
          '<span class="resp-meta"></span>' +
          '<button type="button" class="btn btn-sm resp-copy">Copy JSON</button>' +
        '</div>' +
        '<pre class="resp-pre"></pre>';

      const respStatus = respBox.querySelector(".resp-status");
      const respMeta = respBox.querySelector(".resp-meta");
      const respPre = respBox.querySelector(".resp-pre");
      const respCopy = respBox.querySelector(".resp-copy");

      respCopy.addEventListener("click", () => copyText(respPre.textContent, respCopy));
      copyBtn.addEventListener("click", () => copyText(urlText.textContent, copyBtn));

      tryBtn.addEventListener("click", async () => {
        const target = urlText.textContent;
        tryBtn.disabled = true;
        tryBtn.textContent = "Loading...";
        respBox.classList.add("visible");
        respStatus.className = "resp-status";
        respStatus.textContent = "Requesting...";
        respMeta.textContent = "";
        respPre.textContent = "";
        const t0 = performance.now();
        try {
          const headers = {};
          const apiKey = (apiKeyInput.value || "").trim();
          if (apiKey) headers["X-API-Key"] = apiKey;
          const res = await fetch(target, { headers });
          const ms = Math.round(performance.now() - t0);
          const text = await res.text();
          respStatus.className = "resp-status " + (res.ok ? "ok" : "err");
          respStatus.textContent = "HTTP " + res.status + " " + res.statusText;
          respMeta.textContent = ms + " ms";
          try {
            respPre.textContent = JSON.stringify(JSON.parse(text), null, 2);
          } catch {
            respPre.textContent = text;
          }
        } catch (err) {
          respStatus.className = "resp-status err";
          respStatus.textContent = "Network Error";
          respMeta.textContent = "";
          respPre.textContent = String(err);
        } finally {
          tryBtn.disabled = false;
          tryBtn.textContent = "Send Request";
        }
      });

      toggle.addEventListener("click", () => {
        const isOpen = card.classList.toggle("open");
        toggle.setAttribute("aria-expanded", String(isOpen));
      });

      body.append(urlLabel, urlBar, respBox);
      card.append(toggle, body);
      return card;
    }

    const root = document.getElementById("endpoints-root");
    const emptyState = document.getElementById("empty-state");
    const searchInput = document.getElementById("search-input");
    const tabs = Array.from(document.querySelectorAll(".tab"));
    let activeFilter = "all";

    const GROUP_NAMES = {
      nato: "Nato Endpoints (/nato)",
      atsu: "Atsu Endpoints (/atsu)",
      comix: "Comix Endpoints (/comix)"
    };

    function render() {
      const q = searchInput.value.trim().toLowerCase();
      root.innerHTML = "";
      let total = 0;

      for (const src of ["nato", "atsu", "comix"]) {
        if (activeFilter !== "all" && activeFilter !== src) continue;
        const list = ENDPOINTS.filter(ep => {
          if (ep.source !== src) return false;
          if (!q) return true;
          return (ep.path + " " + ep.desc + " " + ep.sourceLabel).toLowerCase().includes(q);
        });
        if (list.length === 0) continue;
        total += list.length;

        const heading = document.createElement("div");
        heading.className = "group-title";
        heading.innerHTML = "<span>" + GROUP_NAMES[src] + "</span><span>" + list.length + " routes</span>";
        root.appendChild(heading);

        for (const ep of list) root.appendChild(createEndpointCard(ep));
      }

      emptyState.style.display = total === 0 ? "block" : "none";
    }

    tabs.forEach(tab => {
      tab.addEventListener("click", () => {
        activeFilter = tab.dataset.filter;
        tabs.forEach(t => t.setAttribute("aria-pressed", String(t === tab)));
        render();
      });
    });

    searchInput.addEventListener("input", render);
    render();
  </script>
</body>
</html>"""

@app.get("/", response_class=HTMLResponse)
def docs():
    return DOCS_HTML

@app.get("/health")
def health():
    return {"status": "ok", "auth_required": bool(get_configured_api_key())}

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)

@app.get("/nato/home")
def nato_home():
    start_time = time.time()
    try:
        html = nato.fetch_url(nato.BASE_URL)
        data = nato.parse_home(html)
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/nato/manga/{slug}/details")
def nato_details(slug: str):
    start_time = time.time()
    try:
        data = nato.get_manga_details(slug)
        if data is None:
            raise HTTPException(status_code=404, detail=f"Manga not found: {slug}")
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/nato/manga/{manga_slug}/{chapter_slug}/images")
def nato_images(manga_slug: str, chapter_slug: str):
    start_time = time.time()
    try:
        data = nato.get_chapter_images(manga_slug, chapter_slug)
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/comix/home")
def comix_home():
    start_time = time.time()
    try:
        html = comix.fetch_page("/home")
        data = comix.parse_home(html)
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/comix/manga/{id_or_slug}/details")
def comix_details(id_or_slug: str):
    start_time = time.time()
    try:
        data = comix.fetch_manga_details(id_or_slug)
        if isinstance(data, dict) and "error" in data:
            raise HTTPException(status_code=502, detail=data["error"])
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/comix/manga/{hash_id}/chapters")
def comix_chapters(hash_id: str, page: int = 1, limit: int = 20, order: str = "desc"):
    start_time = time.time()
    try:
        data = comix.fetch_chapters(hash_id, page=page, limit=limit, order=order)
        if isinstance(data, dict) and "error" in data:
            raise HTTPException(status_code=502, detail=data["error"])
        if "result" in data and "items" in data["result"]:
            manga_slug = hash_id
            for item in data["result"]["items"]:
                chapter_id = item.get("chapter_id") or item.get("id")
                number = item.get("number")
                if chapter_id and number is not None:
                    item["url"] = f"/comix/manga/{manga_slug}/{chapter_id}/{number}/images"
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/comix/manga/{hash_id}/{chapter_id}/{chapter_number}/images")
def comix_images(hash_id: str, chapter_id: str, chapter_number: str):
    start_time = time.time()
    try:
        data = comix.fetch_chapter_images_by_id(hash_id, chapter_id, chapter_number)
        if isinstance(data, dict) and "error" in data:
            raise HTTPException(status_code=502, detail=data["error"])
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/comix/search")
def comix_search(keyword: str, limit: int = 20, page: int = 1, order: str = "relevance", genres: Optional[str] = None):
    start_time = time.time()
    try:
        genre_list = [g.strip() for g in genres.split(",") if g.strip()] if genres else None
        data = comix.search_manga(keyword, limit=limit, page=page, order=order, genres=genre_list)
        if isinstance(data, dict) and "error" in data:
            raise HTTPException(status_code=502, detail=data["error"])
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/atsu/home")
def atsu_home():
    start_time = time.time()
    try:
        data = atsu.parse_home()
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/atsu/search")
def atsu_search(keyword: str, limit: int = 12):
    start_time = time.time()
    try:
        data = atsu.parse_search(keyword, limit=limit)
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/atsu/manga/{manga_id}/details")
def atsu_details(manga_id: str):
    start_time = time.time()
    try:
        data = atsu.parse_manga_details(manga_id)
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/atsu/manga/{manga_id}/chapter/{chapter_id}/images")
def atsu_images(manga_id: str, chapter_id: str):
    start_time = time.time()
    try:
        data = atsu.parse_chapter_images(manga_id, chapter_id)
        elapsed = time.time() - start_time
        return {"success": True, "took": float(f"{elapsed:.2f}"), "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import os
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")
    uvicorn.run("api:app", host=host, port=port, reload=False)
