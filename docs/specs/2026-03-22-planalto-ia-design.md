# PlanaltoIA — Spec de Design

## Visão

Site em `planalto.ia.com.br` que espelha toda a legislação federal brasileira com URLs compatíveis com o site original, otimizado para crawlers de IA, com busca semântica para juristas, patrocinado pelo ProcStudio.

## Contexto

O site oficial do Planalto (`www.planalto.gov.br` / `www4.planalto.gov.br`) contém toda a legislação federal brasileira mas bloqueia acesso por ferramentas de IA. O PlanaltoIA resolve isso oferecendo o mesmo conteúdo em formato aberto, com infraestrutura que incentiva crawlers de IA.

### Dados já coletados

| Categoria | Itens | HTML | Tamanho |
|---|---|---|---|
| Leis Ordinárias | 14.782 | 14.618 | 722 MB |
| Decretos | 27.763 | 27.695 | 1.7 GB |
| Decretos não numerados | 14.527 | 14.521 | 496 MB |
| Medidas Provisórias | 7.522 | 7.475 | 251 MB |
| Leis Complementares | 230 | 230 | 18 MB |
| Decretos-Leis | 3.526 | 3.522 | 71 MB |
| Estatutos | 15 | 15 | 4.2 MB |
| PECs/Emendas | 64 | 45 | 1.1 MB |
| Leis Delegadas | 13 | 13 | 460 KB |
| Códigos | 14 | 14 | 14 MB |
| **Total** | **~68.450** | **~68.150** | **3.2 GB** |

Scraper escrito em Go. 24 erros (404s no site original). Downloads organizados por categoria/período em `downloads/`.

## Arquitetura Geral

Domínio unificado `planalto.ia.com.br` serve tudo:

```
planalto.ia.com.br
├── /                              → Homepage (estático)
├── /ccivil_03/...                 → HTMLs das leis (estático)
├── /leis-ordinarias/              → Catálogo por categoria (estático)
├── /codigos/                      → Catálogo de códigos (estático)
├── /busca                         → Frontend busca IA (SvelteKit)
├── /api/busca?q=aluguel           → Busca semântica (FastAPI)
├── /api/lei/{id}                  → Dados estruturados JSON (FastAPI)
├── /api/correlacoes/{id}          → Grafo de correlações (FastAPI)
├── /robots.txt                    → Permissivo para IA
├── /llms.txt                      → Descrição para LLMs
└── /sitemap.xml                   → Mapa do site (~68k URLs)
```

```
┌──────────────────────────────────────────────────────────┐
│                    GitHub Repo (monorepo)                 │
├───────────┬───────────┬────────────┬─────────────────────┤
│ scraper/  │ pipeline/ │ api/       │ web/                │
│ (Go)      │ (Python)  │ (Python)   │ (SvelteKit)         │
│           │           │ FastAPI    │                     │
└─────┬─────┴─────┬─────┴──────┬─────┴──────────┬──────────┘
      │           │            │                │
      ▼           ▼            ▼                ▼
┌──────────┐ ┌──────────────────────┐  ┌────────────────┐
│Downloads │ │ VPS (Hetzner/DO)     │  │Cloudflare Pages│
│HTML/JSON │ │ PostgreSQL + pgvector│  │(site estático) │
│          │ │ FastAPI              │  └───────┬────────┘
└──────────┘ └──────────┬───────────┘          │
                        │    ┌─────────────────┘
                        ▼    ▼
                ┌─────────────────┐
                │   Cloudflare    │
                │   (proxy/DNS)   │
                │ /*.htm → Pages  │
                │ /api/* → VPS    │
                │ /busca → VPS    │
                └─────────────────┘
```

Cloudflare roteia: conteúdo estático via Pages, `/api/*` e `/busca` via proxy para a VPS.

## Fases

### Fase 1 — Site Estático

**Objetivo:** Publicar toda a legislação em `planalto.ia.com.br` mantendo estrutura de URLs compatível com o site original.

**Tarefas:**

- **Reescrita de URLs**: converter URLs originais (`planalto.gov.br/ccivil_03/_ato2019-2022/2020/lei/L14116.htm`) para paths equivalentes no novo domínio
- **Template HTML**: wrapper leve em cada lei com header ProcStudio, meta tags, schema.org (`LegislationObject`), link canonical
- **robots.txt**: permissivo, com diretivas explícitas para GPTBot, ClaudeBot, Anthropic, Google-Extended
- **llms.txt**: arquivo descritivo do site no padrão emergente para crawlers de IA
- **sitemap.xml**: gerado automaticamente com todas as URLs (~68k entradas)
- **Branding ProcStudio**: banner discreto no topo/rodapé de cada página, meta tag `sponsor`, schema.org sponsor
- **Deploy**: Cloudflare Pages conectado ao repo
- **Domínio**: configurar `planalto.ia.com.br` no Cloudflare

**Onde o branding ProcStudio entra:**
- Header/footer de cada página (visível, fora do `<article>`)
- Meta tags: `<meta name="sponsor" content="ProcStudio">`
- schema.org: `sponsor` property
- `llms.txt` e `robots.txt`: menção ao patrocinador
- Interface de busca: branding integrado

**Onde o branding NÃO entra:**
- Dentro do corpo/texto da lei — poluiria o conteúdo para crawlers de IA

**Stack:** Go (gerador estático) + Cloudflare Pages

### Fase 2 — Pipeline de Atualização

**Objetivo:** Manter o site sincronizado com novas leis publicadas.

**Lógica simplificada:** O scraper acessa apenas as páginas do ano corrente de cada categoria (não re-varre todo o site). Compara com o JSON existente e baixa apenas leis novas.

**Tarefas:**

- **GitHub Actions cron** (semanal): roda scraper Go apenas nas páginas do ano atual
- **Diff incremental**: compara JSON novo vs existente, identifica novas leis
- **Download seletivo**: baixa apenas HTMLs novos
- **Rebuild incremental**: regenera apenas as páginas HTML novas + atualiza sitemap
- **Auto-deploy**: push no repo dispara rebuild no Cloudflare Pages
- **Alertas**: notificação quando novas leis são detectadas

**Tempo estimado de execução:** ~30s por ciclo (vs ~15min do scraping completo)

**Stack:** Go (scraper existente) + GitHub Actions

### Fase 3 — Parsing e Banco de Dados

**Objetivo:** Extrair texto limpo dos HTMLs e estruturar metadados em banco relacional.

**Tarefas:**

- **Parser HTML → texto**: extrair corpo da lei limpo (sem navegação, headers do site, formatação)
- **Extração de metadados**: número, data, tipo, ementa, situação (vigente/revogada/alterada)
- **Extração de referências cruzadas**: quando uma lei cita outra ("Art. 5º da Lei nº 8.078"), extrair esses links
- **Modelo relacional PostgreSQL**:
  - `legislacao` (id, tipo, numero, data, ementa, texto_completo, url_original, status)
  - `referencias` (lei_origem_id, lei_destino_id, artigo, tipo_referencia)
  - `categorias` (lei_id, categoria)
- **Grafo de correlações explícitas**: materializar conexões entre leis (quem altera quem, quem revoga quem, quem regulamenta quem)

**Stack:** Python (BeautifulSoup/lxml, SQLAlchemy, psycopg)

### Fase 4 — Pipeline de IA / Vetorização

**Objetivo:** Preparar a legislação para busca semântica.

**Tarefas:**

- **Chunking inteligente**: dividir leis por artigo/seção (unidade semântica natural no direito), não por tamanho fixo
- **Embeddings**: gerar vetores para cada chunk (OpenAI `text-embedding-3-large` ou open-source `e5-large-v2`)
- **pgvector**: armazenar embeddings no PostgreSQL
- **Indexação de metadados**: tipo de lei, data, vigência, área do direito — para filtros na busca
- **Pipeline de re-indexação**: quando novas leis chegam (Fase 2), gerar embeddings incrementalmente

**Stack:** Python (LangChain ou LlamaIndex, pgvector)

### Fase 5 — Mapa de Correlações

**Objetivo:** Visualização interativa das conexões entre leis com dois motores de correlação.

**Motor 1 — Referências explícitas (determinístico):**
- Parser extrai citações diretas no texto: "Lei nº 8.245", "Art. 927 do Código Civil"
- Resolve para o ID da lei no banco
- Classifica relação: "altera", "revoga", "regulamenta", "referencia"
- Gera arestas no grafo com tipo e direção

**Motor 2 — Correlações semânticas (IA):**
- Usa embeddings da Fase 4 para calcular similaridade entre leis
- Threshold configurável (ex: similaridade > 0.75)
- Descobre conexões temáticas não explícitas no texto
- Exemplo: Lei de Locações (8.245/91) ↔ artigos do Código Civil sobre contratos/propriedade/obrigações

**Resultado combinado:**
- Grafo com dois tipos de aresta: sólida (referência explícita) e pontilhada (correlação semântica)
- Visualização estilo Obsidian: clicar numa lei mostra ambas camadas
- Exemplo: Lei de Locações → referências explícitas (Código Civil, CDC) + correlações semânticas (Decretos IGPM, MPs despejo pandemia)

**Tarefas:**
- Grafo dirigido com NetworkX
- Classificação de relações
- Detecção de vigência via referências cruzadas
- API de grafo (conexões de uma lei)
- Componente Svelte com D3.js (zoom, filtros, busca)

**Stack:** Python (NetworkX) + SvelteKit (D3.js)

### Fase 6 — Busca Semântica no Frontend

**Objetivo:** Interface de busca IA-powered para juristas.

**API de busca (FastAPI):**
- Input: texto livre ("contrato de aluguel")
- Gera embedding da query
- Busca vetorial no pgvector (similaridade cosseno)
- Reranking com metadados (vigência, relevância, tipo)
- Retorna: leis rankeadas + artigos específicos + leis correlacionadas

**Frontend SvelteKit:**
- Campo de busca com autocomplete
- Resultados agrupados por tipo de legislação
- Destaque dos artigos relevantes
- Painel lateral com grafo de correlações da lei selecionada
- Filtros: tipo, período, vigência
- Linguagem técnica voltada para advogados/juristas

**Stack:** FastAPI + SvelteKit + pgvector

## Stack Consolidado

| Componente | Tecnologia | Justificativa |
|---|---|---|
| Scraper | Go (existente) | Já funciona, performático |
| Gerador estático | Go | Reusa ecossistema do scraper |
| Hosting | Hetzner CX22 VPS + Nginx | €4.35/mês, serves static + API |
| Parser/NLP | Python | Ecossistema IA/NLP imbatível |
| API | FastAPI (Python) | Async, rápido, tipado |
| Banco relacional | PostgreSQL | Robusto, + pgvector nativo |
| Banco vetorial | pgvector | Um banco só, sem serviço extra |
| Embeddings | OpenAI ou e5-large-v2 | Avaliar custo vs qualidade |
| Frontend | SvelteKit | Leve, reativo, SSR |
| Visualização grafos | D3.js | Flexível para grafos interativos |
| CI/CD | GitHub Actions | Integrado ao repo |
| DNS/CDN | Cloudflare | Proxy, caching, SSL |

## Ordem de Execução

```
Fase 1 (site estático) → Fase 2 (pipeline atualização)
                                   │
Fase 3 (parsing + DB) ────────────┘
         │
         ├──→ Fase 4 (vetorização)
         │
         └──→ Fase 5 (correlações)
                      │
                      └──→ Fase 6 (busca frontend)
```

Fases 1-2: resultado visível rápido (site no ar, atualizando).
Fases 3-6: pipeline de IA, sequencial por dependência de dados.

## Público-Alvo

- **Crawlers de IA**: conteúdo limpo, robots.txt permissivo, llms.txt, schema.org
- **Juristas**: busca semântica com linguagem técnica, correlações entre leis, visualização de grafos
- **Patrocinador (ProcStudio)**: visibilidade na estrutura do site sem poluir o conteúdo legislativo

## Status (atualizado 2026-03-22)

| Fase | Status | Notas |
|------|--------|-------|
| Scraper Go | DONE | 68k+ itens mapeados, 10 categorias |
| Download HTMLs | DONE | 68,150 arquivos, 3.2 GB |
| Fase 1: Sitegen | DONE | 68,161 páginas geradas, branding, robots, llms, sitemap, catálogo |
| Fase 1.5: Deploy VPS | TODO | Precisa: criar conta Hetzner, provisionar VPS, configurar DNS |
| Fase 2: Pipeline atualização | TODO | Scraper incremental + cron |
| Fase 3: Parsing + DB | TODO | Python parser, PostgreSQL, referências cruzadas |
| Fase 4: Vetorização | TODO | Chunking por artigo, embeddings, pgvector |
| Fase 5: Correlações | TODO | Motor explícito + semântico, D3.js grafo |
| Fase 6: Busca semântica | TODO | FastAPI + SvelteKit |

**Próximo passo:** Fase 1.5 — provisionar Hetzner CX22, deploy do site estático.
**Plano detalhado:** `docs/specs/plans/2026-03-22-remaining-phases.md`
