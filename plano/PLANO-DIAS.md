# Plano Dia a Dia

**65 dias úteis · 13 semanas · ~3 meses**

Legenda: 🤖 automatizável · 👤 programador · ⚖️ advogado · 🚀 marco público

---

## Visão em uma tela

```
S1   ████ Fase 00  Triagem                    ⚖️D3
S2   ████ Fase 02  Parser — amostra e núcleo  ⚖️D7
S3   ████ Fase 02  Parser — versionamento
S4   ████ Fase 02  Parser — robustez          👤D17
S5   ████ Fase 03  Banco e ingestão
S6   ████ Fase 04  Referências tipadas        ⚖️D27
S7   ████ Fase 04  Citações e validação       ⚖️D33
S8   ████ Fase 05  Entrega estática
S9   ████ Fase 06  Taxonomia  + 07 Deploy     ⚖️D42  👤D44  🚀D45
S10  ████ Fase 08  Gabarito e chunking        ⚖️D47-48
S11  ████ Fase 08  Bake-off e indexação       👤⚖️D53
S12  ████ Fase 09  Busca e MCP                ⚖️D60  🚀D60
S13  ████ Fase 10  Frontend + 11 Pipeline           🚀D65
```

---

## Semana 1 — Triagem do corpus

| Dia | Quem | Tarefa |
|---|---|---|
| D1 | 🤖 | Extrair ementa e marcações de cabeçalho dos 68.132 → `triagem/inventario.jsonl` |
| D1 | 🤖 | Relatório: as 200 ementas-padrão mais frequentes |
| D2 | 🤖 | Classificador A/B/C/D por regras |
| D2 | 🤖 | Amostra estratificada de 300 documentos → planilha |
| **D3** | **⚖️** | **VALIDAÇÃO #1 (2 h)** — revisar os 300 |
| D4 | 🤖 | Recalibrar; medir precisão; rodada completa |
| D5 | 🤖 | Relatório final e lista de exceções |

## Semana 2 — Parser: amostra e núcleo

| Dia | Quem | Tarefa |
|---|---|---|
| D6 | 🤖 | Selecionar 30 leis de teste estratificadas por era e categoria |
| D6 | 🤖 | Catálogo de variações de formato |
| **D7** | **⚖️** | **VALIDAÇÃO #2 (3 h)** — conferir a amostra. **O ponto mais crítico do projeto** |
| D8 | 🤖 | Normalização: encoding, limpeza de markup do Word |
| D9 | 🤖 | Detecção de fronteiras de artigo |
| D10 | 🤖 | Numeração e ordenação de artigos |

## Semana 3 — Parser: versionamento

| Dia | Quem | Tarefa |
|---|---|---|
| D11 | 🤖 | Separar `<strike>` do texto vigente |
| D12 | 🤖 | Parear versões do mesmo artigo |
| D13 | 🤖 | Extrair anotações: `Redação dada por`, `Revogado por`, `Vide`, `Vide ADIN` |
| D14 | 🤖 | Ligar versão à lei alteradora; derivar datas de vigência |
| D15 | 🤖 | Parágrafos, incisos, alíneas com hierarquia |

## Semana 4 — Parser: robustez

| Dia | Quem | Tarefa |
|---|---|---|
| D16 | 🤖 | Suíte de testes contra as 30 leis validadas |
| **D17** | **👤** | **REVISÃO DE CÓDIGO (4 h)** |
| D18 | 🤖 | Rodada exploratória em 2.000 documentos aleatórios |
| D19 | 🤖 | Correções |
| D20 | 🤖 | Segunda amostra de 30 leis — verificar sobreajuste |

## Semana 5 — Banco e ingestão

| Dia | Quem | Tarefa |
|---|---|---|
| D21 | 🤖 | PostgreSQL 16 + pgvector local; modelos SQLAlchemy |
| D22 | 🤖 | `ingest.py` idempotente e retomável |
| D23 | 🤖 | Rodada completa (3–6 h de processamento) |
| D24 | 🤖 | Índices, VACUUM, consultas de sanidade |
| D25 | 🤖 | Relatório de ingestão e fila de exceções |

## Semana 6 — Referências tipadas

| Dia | Quem | Tarefa |
|---|---|---|
| D26 | 🤖 | Converter anotações em `referencia` com `mecanismo='tipada'` |
| D26 | 🤖 | Investigar LexML (2 h) — ver [FONTES-EXTERNAS](FONTES-EXTERNAS.md) |
| **D27** | **⚖️** | **VALIDAÇÃO #3 (3 h)** — tabela de apelidos |
| D28 | 🤖 | Regex de citações numéricas |
| D29 | 🤖 | Resolver citação → `lei.id`, com desambiguação temporal |
| D30 | 🤖 | Captura de referência em nível de artigo |

## Semana 7 — Citações e validação

| Dia | Quem | Tarefa |
|---|---|---|
| D31 | 🤖 | Rodada completa; relatório de resolução |
| D32 | 🤖 | Amostrar 150 referências por mecanismo e confiança |
| **D33** | **⚖️** | **VALIDAÇÃO #4 (2 h)** — validar as 150 |
| D34 | 🤖 | Recalibrar; medir precisão; ampliar apelidos |
| D35 | 🤖 | Rodada final; materializar visões de grafo |

## Semana 8 — Entrega estática

| Dia | Quem | Tarefa |
|---|---|---|
| D36 | 🤖 | Estender `sitegen/` com gerador a partir do banco |
| D37 | 🤖 | `.md` e `.json` por artigo (~1 M arquivos) |
| D38 | 🤖 | `.md`, `.json` e `historico.md` por lei; `/index.json` |
| D39 | 🤖 | `llms.txt`, `sitemap.xml`, Content-Type do markdown |
| D40 | 🤖 | Verificar 100 artigos; medir redução de tokens |

## Semana 9 — Taxonomia e deploy

| Dia | Quem | Tarefa |
|---|---|---|
| D41 | 🤖 | Preparar material: 500 leis mais citadas + esqueleto YAML |
| **D42** | **⚖️** | **VALIDAÇÃO #5 (4 h)** — taxonomia e microssistemas |
| D43 | 🤖 | Aplicar taxonomia; propagação; páginas de área |
| **D44** | **👤** | Conta Hetzner, CX42, DNS, `setup.sh` |
| **D45** | **👤🚀** | SSL, nginx, rsync — **SITE NO AR** |

> 🚀 **Marco 1 (D45).** Legislação federal brasileira consumível por IA com eficiência de ~1250× em tokens. **Sem nenhum embedding.**

## Semana 10 — Gabarito e chunking

| Dia | Quem | Tarefa |
|---|---|---|
| D46 | 🤖 | Preparar material: 500 artigos representativos por área |
| **D47** | **⚖️** | **VALIDAÇÃO #6, parte 1** — gabarito de queries |
| **D48** | **⚖️** | **VALIDAÇÃO #6, parte 2** — concluir as 200 |
| D49 | 🤖 | `chunker.py`: artigo → chunk com prefixo de contexto |
| D50 | 🤖 | Chunking do corpus nível A; distribuição de tamanhos |

## Semana 11 — Bake-off e indexação

| Dia | Quem | Tarefa |
|---|---|---|
| D51 | 🤖 | `embedder.py`: interface única, lote, retomada |
| D52 | 🤖 | Indexar subconjunto de 50k com os 4 candidatos |
| D53 | 🤖 | Rodar o gabarito; tabela comparativa |
| **D53** | **👤⚖️** | **DECISÃO (1 h)** — escolher o modelo pelos números |
| D54 | 🤖 | int8 vs float32; confirmar perda < 1% |
| D55 | 🤖 | Indexar corpus completo; índice HNSW |

## Semana 12 — Busca e MCP

| Dia | Quem | Tarefa |
|---|---|---|
| D56 | 🤖 | FastAPI; busca vetorial em pgvector |
| D57 | 🤖 | BM25 + fusão RRF + reranking jurídico |
| D58 | 🤖 | Rodar gabarito contra a híbrida; comparar com baseline |
| D58 | 🤖 | Endpoints de lei, artigo, correlações, grafo |
| D59 | 🤖 | Servidor MCP com 6 ferramentas; teste com cliente real |
| **D60** | **⚖️🚀** | **VALIDAÇÃO #7 (4 h)** — aceitação; publicar — **BUSCA NO AR** |

> 🚀 **Marco 2 (D60).** Busca semântica para advogados e servidor MCP para agentes.

## Semana 13 — Frontend e pipeline

| Dia | Quem | Tarefa |
|---|---|---|
| D61 | 🤖 | SvelteKit; `/busca` |
| D62 | 🤖 | Páginas de lei e artigo com SSR; linha do tempo de versões |
| D63 | 🤖 | `/microssistema/{slug}`; responsivo; build |
| D64 | 🤖 | Scraper incremental (só ano corrente) |
| **D65** | **🤖🚀** | Pipeline incremental, cron, notificação — **AUTOMATIZADO** |

> 🚀 **Marco 3 (D65).** Sistema completo, atualizando sozinho toda segunda-feira.

---

## Por que 13 semanas e não 5

A estimativa anterior de 5 semanas era otimista. O que mudou:

| Item | Antes | Agora | Motivo |
|---|---|---|---|
| Fase 00 Triagem | não existia | 1 semana | Amostrei o corpus e a fatia de lixo é grande |
| Parser | 1 semana | **3 semanas** | Versionamento de artigo é o item difícil; 80 anos de formatos de HTML |
| Referências | dentro do parser | 2 semanas | Três mecanismos, apelidos, desambiguação temporal |
| Entrega estática | 1 semana | 1 semana | — |
| Embeddings | 1 semana | 2 semanas | Bake-off honesto exige gabarito, e gabarito exige advogado |
| Busca e MCP | 2 dias | 1 semana | Híbrida + reranking + MCP não é 2 dias |
| Frontend e pipeline | fora | 1 semana | Estavam faltando |

A subestimativa concentrava-se no parser. Ele é 3 semanas porque é onde vive a complexidade real: `<strike>`, versionamento, e um corpus com décadas de formatos inconsistentes.

---

## Folgas e caminho crítico

**Sem folga embutida.** 65 dias é o caminho feliz. Reserve 2 semanas de margem para um prazo comprometido com terceiros — 15 semanas no total.

**Caminho crítico:** Fase 02 (parser) → Fase 03 (banco) → Fase 04 (referências) → tudo o mais.

Um atraso no parser empurra tudo. Um atraso no frontend não empurra nada.

**O que dá para paralelizar** com uma segunda pessoa:

- Fase 07 (deploy) pode rodar em paralelo a partir da Semana 5
- Fase 10 (frontend) pode começar na Semana 11, com dados de teste
- A preparação do material de cada validação pode ser antecipada

---

## No formato resumido

```
1  — BUSCA DE LEGISLAÇÃO ......................... ✅ FEITO
2  — COMPLEMENTAÇÃO / DOWNLOAD ................... ✅ FEITO
3  — TRIAGEM DO CORPUS ........................... 🤖  D1-D5
4  — HUMANO VALIDA A TRIAGEM ..................... ⚖️  D3    (2 h)
5  — PARSER (vigente vs revogado, versões) ....... 🤖  D6-D20
6  — HUMANO VALIDA O PARSER ...................... ⚖️  D7    (3 h) ← crítico
7  — BANCO E INGESTÃO ............................ 🤖  D21-D25
8  — GRAFO DE REFERÊNCIAS ........................ 🤖  D26-D35
9  — HUMANO DÁ APELIDOS E VALIDA LINKS ........... ⚖️  D27,D33 (5 h)
10 — ENTREGA ESTÁTICA (.md por artigo) ........... 🤖  D36-D40
11 — HUMANO DEFINE TAXONOMIA / MICROSSISTEMAS .... ⚖️  D42   (4 h)
12 — DEPLOY ...................................... 👤  D44-D45  🚀
13 — HUMANO CRIA O GABARITO DE BUSCA ............. ⚖️  D47-D48 (1-2 d)
14 — EMBEDDINGS (bake-off + indexação) ........... 🤖  D49-D55
15 — BUSCA HÍBRIDA + MCP ......................... 🤖  D56-D59
16 — HUMANO VALIDA A BUSCA ....................... ⚖️  D60   (4 h)
17 — DISPONIBILIZAR PARA ADVOGADOS ............... 🚀  D60
18 — FRONTEND .................................... 🤖  D61-D63
19 — PIPELINE DE ATUALIZAÇÃO ..................... 🤖  D64-D65  🚀
```
