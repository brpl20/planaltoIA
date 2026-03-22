# PlanaltoIA — Remaining Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete all remaining phases of planalto.ia.com.br — from deploying the static site to a fully operational AI-powered legal search engine.

**Current State (end of 2026-03-22 session):**
- [x] Scraper (Go): all 10 categories scraped, 68k+ legislation items mapped to JSON
- [x] Downloads: 68,150 HTMLs downloaded (3.2 GB) organized by category/period
- [x] Sitegen (Go): generates 68,161 static pages with ProcStudio branding, schema.org, robots.txt, llms.txt, sitemap.xml, catalog navigation pages
- [x] Spec and plans committed to GitHub (github.com/brpl20/planaltoIA)
- [ ] Everything below

**Architecture decided:**
- Single domain: planalto.ia.com.br
- VPS: Hetzner CX22 (€4.35/mês, 2 vCPU, 4 GB RAM, 40 GB disk)
- Static site served by Nginx
- API served by FastAPI (Python), same VPS
- Database: PostgreSQL + pgvector, same VPS
- Frontend: SvelteKit
- Cloudflare DNS (proxy/CDN in front of VPS)

---

## Phase 1.5: Deploy Static Site to VPS

**Goal:** Get planalto.ia.com.br live and accessible.

**Files:**
- Create: `deploy/nginx.conf`
- Create: `deploy/setup.sh`
- Create: `.github/workflows/deploy.yml`

### Task 1: Provision Hetzner VPS

- [ ] Create Hetzner account (if not exists) at https://console.hetzner.cloud
- [ ] Create CX22 server (Ubuntu 24.04, Ashburn or Nuremberg)
- [ ] Note the IP address
- [ ] Add SSH key for access
- [ ] SSH in and verify: `ssh root@<IP>`

### Task 2: Server setup script

- [ ] Create `deploy/setup.sh` with:

```bash
#!/bin/bash
# Run on fresh Hetzner CX22 (Ubuntu 24.04)
set -e

apt update && apt upgrade -y
apt install -y nginx certbot python3-certbot-nginx rsync

# Create site directory
mkdir -p /var/www/planalto-ia

# Nginx config
cat > /etc/nginx/sites-available/planalto-ia << 'NGINX'
server {
    listen 80;
    server_name planalto.ia.com.br;
    root /var/www/planalto-ia;
    index index.html;

    # Gzip for HTML
    gzip on;
    gzip_types text/html text/css text/xml application/xml;
    gzip_min_length 1000;

    # Cache static content
    location ~* \.(htm|html|css|xml|txt)$ {
        expires 1d;
        add_header Cache-Control "public, immutable";
    }

    # Try files, fallback to 404
    location / {
        try_files $uri $uri/ =404;
    }
}
NGINX

ln -sf /etc/nginx/sites-available/planalto-ia /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

echo "Server ready. Point DNS then run: certbot --nginx -d planalto.ia.com.br"
```

- [ ] Commit: `git add deploy/ && git commit -m "deploy: VPS setup script with Nginx config"`

### Task 3: DNS configuration

- [ ] In Cloudflare (or domain registrar): create A record `planalto.ia.com.br` → VPS IP
- [ ] If using Cloudflare proxy: set to DNS-only initially for certbot, then enable proxy after

### Task 4: SSL certificate

- [ ] On VPS: `certbot --nginx -d planalto.ia.com.br`
- [ ] Verify HTTPS: `curl -I https://planalto.ia.com.br`

### Task 5: Deploy site content

- [ ] On local machine, build site: `cd /path/to/planaltoIA && ./sitegen-bin`
- [ ] rsync to VPS: `rsync -avz --delete site/ root@<IP>:/var/www/planalto-ia/`
- [ ] Verify: open `https://planalto.ia.com.br` in browser

### Task 6: GitHub Actions deploy workflow

- [ ] Create `.github/workflows/deploy.yml`:

```yaml
name: Deploy Site
on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  build-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-go@v5
        with:
          go-version: '1.22'

      # Note: This workflow needs the downloaded HTMLs.
      # Option A: Store them as a GitHub release artifact
      # Option B: Build on the VPS directly
      # Option C: Use rsync from a self-hosted runner
      # For now, deploy manually via rsync. Automate in Phase 2.

      - name: Build sitegen
        run: cd sitegen && go build -o ../sitegen-bin .
```

- [ ] Commit and push

### Task 7: Verify everything works

- [ ] Homepage loads at https://planalto.ia.com.br
- [ ] A sample law loads: https://planalto.ia.com.br/ccivil_03/_ato2023-2026/2026/lei/L15356.htm
- [ ] robots.txt accessible: https://planalto.ia.com.br/robots.txt
- [ ] llms.txt accessible: https://planalto.ia.com.br/llms.txt
- [ ] sitemap.xml accessible: https://planalto.ia.com.br/sitemap.xml
- [ ] Category pages work: https://planalto.ia.com.br/leis-ordinarias/
- [ ] ProcStudio branding visible in header/footer

---

## Phase 2: Update Pipeline

**Goal:** Automatically detect and download new legislation weekly.

**Files:**
- Create: `scraper/update.go` — incremental scraper (current year pages only)
- Modify: `.github/workflows/deploy.yml` — add cron trigger

### Task 1: Incremental scraper

- [ ] Create `scraper/update.go` that:
  - Reads existing JSON for each category
  - Uses chromedp to fetch only current year pages (2026-leis-ordinarias, 2026-decretos, etc.)
  - Compares found items with existing JSON
  - Downloads only new HTMLs
  - Updates JSON files
  - Runs sitegen for new pages only
- [ ] Test locally: run update, verify it detects "0 new" (nothing changed)
- [ ] Commit

### Task 2: Cron workflow

- [ ] Add cron schedule to deploy workflow: `schedule: - cron: '0 6 * * 1'` (every Monday 6am UTC)
- [ ] Workflow: runs incremental scraper → builds new pages → rsync to VPS
- [ ] Commit and push

### Task 3: Notification

- [ ] Add simple notification (GitHub Actions summary or email) when new laws are detected
- [ ] Commit

---

## Phase 3: Parsing & Database

**Goal:** Extract clean text, structure metadata, store in PostgreSQL.

**Files:**
- Create: `pipeline/requirements.txt`
- Create: `pipeline/parser.py` — HTML to clean text
- Create: `pipeline/models.py` — SQLAlchemy models
- Create: `pipeline/db.py` — database connection
- Create: `pipeline/ingest.py` — parse all HTMLs and insert into DB
- Create: `pipeline/references.py` — extract cross-references between laws
- Create: `deploy/setup-db.sh` — PostgreSQL + pgvector setup on VPS

### Task 1: PostgreSQL setup on VPS

- [ ] Create `deploy/setup-db.sh`:
  ```bash
  apt install -y postgresql postgresql-contrib
  sudo -u postgres createuser planalto
  sudo -u postgres createdb planalto_ia -O planalto
  # Install pgvector extension
  apt install -y postgresql-16-pgvector
  sudo -u postgres psql -d planalto_ia -c "CREATE EXTENSION vector;"
  ```
- [ ] Run on VPS
- [ ] Commit

### Task 2: Python pipeline scaffolding

- [ ] Create `pipeline/requirements.txt`:
  ```
  beautifulsoup4
  lxml
  sqlalchemy
  psycopg2-binary
  ```
- [ ] Create `pipeline/models.py` with SQLAlchemy models:
  - `Legislacao` (id, tipo, numero, data, ementa, texto_completo, url_original, url_site, status, created_at)
  - `Referencia` (id, lei_origem_id, lei_destino_id, artigo_origem, tipo_referencia, texto_citacao)
- [ ] Create `pipeline/db.py` — engine + session
- [ ] Commit

### Task 3: HTML parser

- [ ] Create `pipeline/parser.py`:
  - Read HTML file
  - Extract clean text (strip all tags, navigation, styles)
  - Extract title/number/date from content
  - Return structured dict
- [ ] Test with a few sample HTMLs from different categories/eras
- [ ] Commit

### Task 4: Ingestion pipeline

- [ ] Create `pipeline/ingest.py`:
  - Walk all downloaded HTMLs
  - Parse each with parser.py
  - Match with JSON metadata
  - Insert into PostgreSQL
  - Progress reporting
- [ ] Run on VPS: `python pipeline/ingest.py`
- [ ] Verify: `psql -c "SELECT tipo, count(*) FROM legislacao GROUP BY tipo;"`
- [ ] Commit

### Task 5: Cross-reference extraction

- [ ] Create `pipeline/references.py`:
  - Regex patterns for: "Lei nº X.XXX", "Art. X da Lei nº X.XXX", "Decreto nº X.XXX", etc.
  - Classify reference type: "altera", "revoga", "regulamenta", "referencia"
  - Resolve to legislacao.id in database
  - Insert into referencias table
- [ ] Run on full corpus
- [ ] Verify: `psql -c "SELECT tipo_referencia, count(*) FROM referencia GROUP BY tipo_referencia;"`
- [ ] Commit

---

## Phase 4: AI Vectorization

**Goal:** Generate embeddings for semantic search.

**Files:**
- Create: `pipeline/chunker.py` — split laws into article-level chunks
- Create: `pipeline/embedder.py` — generate embeddings
- Create: `pipeline/vectorize.py` — orchestrate chunking + embedding + pgvector storage
- Modify: `pipeline/models.py` — add LegislacaoChunk model

### Task 1: Chunking by article

- [ ] Create `pipeline/chunker.py`:
  - Split law text by "Art." boundaries
  - Each chunk = one article with its paragraphs/items
  - Preserve metadata: law ID, article number, chunk position
  - Handle edge cases: laws without articles, preambles, annexes
- [ ] Test with Código Penal (many articles) and a simple 1-article law
- [ ] Commit

### Task 2: Embedding generation

- [ ] Create `pipeline/embedder.py`:
  - Support OpenAI `text-embedding-3-large` (API key via env var)
  - Support local `e5-large-v2` as fallback
  - Batch processing with rate limiting
  - Cost estimate before running (for OpenAI)
- [ ] Test with 10 sample chunks
- [ ] Commit

### Task 3: pgvector storage

- [ ] Add to `pipeline/models.py`:
  ```python
  class LegislacaoChunk(Base):
      id, legislacao_id, artigo, texto, embedding (Vector(1536)), posicao
  ```
- [ ] Create `pipeline/vectorize.py`:
  - Read all legislacao from DB
  - Chunk each
  - Generate embeddings
  - Store in pgvector
  - Progress reporting, incremental (skip already vectorized)
- [ ] Run on full corpus
- [ ] Verify: `psql -c "SELECT count(*) FROM legislacao_chunk;"`
- [ ] Commit

---

## Phase 5: Correlation Map

**Goal:** Build and visualize law interconnections.

**Files:**
- Create: `pipeline/correlations.py` — compute semantic similarities
- Create: `api/graph.py` — API endpoints for correlation data
- Create: `web/src/routes/grafo/+page.svelte` — D3.js visualization

### Task 1: Semantic correlation engine

- [ ] Create `pipeline/correlations.py`:
  - For each law, find top-N most similar laws via pgvector cosine similarity
  - Threshold: similarity > 0.75
  - Combine with explicit references from Phase 3
  - Store in `correlacoes` table (lei_a_id, lei_b_id, tipo: "explicita"/"semantica", score)
- [ ] Run on full corpus
- [ ] Commit

### Task 2: Graph API

- [ ] Create `api/graph.py` (FastAPI router):
  - `GET /api/correlacoes/{lei_id}` — returns direct connections
  - `GET /api/grafo/{lei_id}?depth=2` — returns N-depth subgraph
  - Response includes: nodes (id, titulo, tipo) + edges (source, target, tipo, score)
- [ ] Test with a few known laws (Código Civil, Lei de Locações)
- [ ] Commit

### Task 3: D3.js visualization (SvelteKit)

- [ ] Scaffold SvelteKit project in `web/`
- [ ] Create graph component with D3.js force-directed layout
  - Nodes = laws, colored by tipo
  - Solid edges = explicit references
  - Dotted edges = semantic correlations
  - Click node → show details + navigate to law page
  - Zoom, drag, filter by tipo/period
- [ ] Commit

---

## Phase 6: AI-Powered Search Frontend

**Goal:** Semantic search interface for lawyers.

**Files:**
- Create: `api/main.py` — FastAPI app
- Create: `api/search.py` — search endpoint
- Create: `web/src/routes/busca/+page.svelte` — search UI

### Task 1: FastAPI search API

- [ ] Create `api/main.py` — FastAPI app with CORS, health check
- [ ] Create `api/search.py`:
  - `POST /api/busca` with body `{"query": "contrato de aluguel", "filters": {...}}`
  - Generate embedding for query
  - pgvector similarity search
  - Rerank by: relevance score + recency + law status (vigente first)
  - Return: ranked results with highlighted snippets
- [ ] Test with sample queries
- [ ] Commit

### Task 2: Search UI (SvelteKit)

- [ ] Create search page at `/busca`:
  - Search input with debounce
  - Results grouped by category (Leis, Decretos, Códigos...)
  - Each result shows: title, date, relevance score, article snippet
  - Click → opens law page
  - Side panel: correlation graph for selected law
  - Filters: tipo, date range, vigência
- [ ] Commit

### Task 3: Deploy API + Frontend

- [ ] On VPS: install Python 3.11, pip, Node.js
- [ ] Deploy FastAPI with uvicorn + systemd service
- [ ] Build SvelteKit as static/SSR, serve via Nginx
- [ ] Nginx config: proxy `/api/*` and `/busca` to FastAPI/SvelteKit
- [ ] SSL already configured from Phase 1.5
- [ ] Verify full flow: search → results → law page → correlation graph
- [ ] Commit

---

## Key Decisions for Next Session

1. **Hetzner account**: needs to be created by the user (requires payment)
2. **Domain DNS**: `planalto.ia.com.br` needs A record pointing to VPS IP
3. **OpenAI API key**: needed for embeddings in Phase 4 (or use open-source model)
4. **ProcStudio logo**: placeholder SVG used, replace with real asset when available

## Repository Structure (target)

```
planaltoIA/
├── main.go                  — original scraper (done)
├── download_leis.go         — lei downloader (done)
├── download_all.go          — all-category downloader (done)
├── sitegen/                 — static site generator (done)
├── static/                  — CSS, logo (done)
├── downloads/               — JSON mappings (in git) + HTMLs (gitignored)
├── deploy/                  — Nginx config, setup scripts (Phase 1.5)
├── pipeline/                — Python: parser, ingest, embedder, correlations (Phase 3-5)
├── api/                     — Python: FastAPI search + graph API (Phase 5-6)
├── web/                     — SvelteKit: search UI + graph visualization (Phase 5-6)
├── docs/specs/              — Design spec + implementation plans (done)
└── .github/workflows/       — CI/CD (Phase 1.5-2)
```
