# Fase 07 — Deploy

**Dias:** D44–D45
**Objetivo:** colocar no ar. Depende de conta, cartão e DNS — não é automatizável.

---

## Dimensionamento

A spec original previa Hetzner CX22. **Não serve.**

Contas:

| Item | Espaço |
|---|---|
| Site HTML (Fase 01) | 3,2 GB |
| Artefatos estáticos (Fase 05) | ~1,5 GB |
| PostgreSQL | ~4 GB |
| Índice vetorial int8 (Fase 08) | ~1,5 GB |
| Sistema, logs, folga de build | ~10 GB |
| **Total** | **~21 GB, e RAM é o gargalo real** |

O índice vetorial precisa caber em RAM para busca rápida. Com 4 GB de RAM total, não cabe índice + PostgreSQL + FastAPI + nginx.

| Instância | Specs | Preço | Veredito |
|---|---|---|---|
| CX22 | 2 vCPU / 4 GB / 40 GB | €4,35 | Insuficiente |
| CX32 | 4 vCPU / 8 GB / 80 GB | ~€7 | Mínimo viável |
| **CX42** | **8 vCPU / 16 GB / 160 GB** | **~€16** | **Recomendado** |

CX42 pelos €9 de diferença: a indexação da Fase 08 é intensiva em CPU, e 16 GB dá folga para o índice crescer sem migração.

---

## Tarefas

- [ ] **D44** — 👤 Criar conta Hetzner, provisionar CX42 (Ubuntu 24.04), adicionar chave SSH
- [ ] **D44** — `deploy/setup.sh`: nginx, certbot, PostgreSQL 16, pgvector, Python 3.12, rsync
- [ ] **D44** — 👤 DNS: registro A `planalto.ia.com.br` → IP. Cloudflare em modo DNS-only para o certbot
- [ ] **D45** — `certbot --nginx -d planalto.ia.com.br`; ativar proxy Cloudflare depois
- [ ] **D45** — `deploy/nginx.conf`: gzip, cache, Content-Type para markdown, rotas de `/api/` e `/mcp` reservadas
- [ ] **D45** — `deploy/sync.sh`: rsync de `site/` para `/var/www/planalto-ia/`
- [ ] **D45** — Primeira publicação e verificação

## Nginx — pontos específicos

```nginx
# markdown precisa do Content-Type certo, senão vira download
location ~ \.md$ {
    default_type text/markdown;
    charset utf-8;
    add_header Cache-Control "public, max-age=86400";
}

location ~ \.json$ {
    default_type application/json;
    charset utf-8;
    add_header Cache-Control "public, max-age=86400";
}

gzip on;
gzip_types text/html text/markdown text/css application/json application/xml;
gzip_min_length 512;

# reservado para as Fases 09-10
location /api/ { proxy_pass http://127.0.0.1:8000; }
location /mcp  { proxy_pass http://127.0.0.1:8000; }
```

## Verificação

- [ ] `https://planalto.ia.com.br` carrega
- [ ] Lei de amostra: `/ccivil_03/leis/2002/L10406.htm`
- [ ] Artigo em markdown: `/lei/lei-10406-2002/art/927.md` — servido como `text/markdown`
- [ ] `/robots.txt`, `/llms.txt`, `/sitemap.xml` acessíveis
- [ ] Catálogo: `/leis-ordinarias/`
- [ ] Branding ProcStudio visível
- [ ] `curl -I` confirma gzip e cache

---

## Automação (depois)

`.github/workflows/deploy.yml` fica para a [Fase 11](FASE-11-pipeline-atualizacao.md). Os HTMLs não estão no git (3,2 GB), então o build precisa rodar na VPS ou com runner self-hosted. Até lá, publicação manual por rsync.

---

## Riscos

| Risco | Mitigação |
|---|---|
| Proxy Cloudflare quebra o certbot | DNS-only até emitir o certificado, proxy depois |
| rsync de 4,7 GB demora | Primeira vez é lenta; depois é incremental |
| Disco enche na Fase 08 | 160 GB do CX42 dá folga de ~7× |
