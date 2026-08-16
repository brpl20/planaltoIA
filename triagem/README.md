# triagem/ — Fase 00

Artefatos da triagem do corpus (D1–D2) e o cockpit de validação humana.

## Cockpit

Abrir `cockpit/index.html` direto no navegador (duplo clique — não precisa de
servidor). Filtros: busca textual, categoria, nível A/B/C/D, **date range**,
regra de classificação e flags (revogado, convertida, duplicata, lixo).

- **▤** abre a norma num drawer lateral (Esc fecha); **↔** abre o comparador
  em nova aba: renderizado × HTML cru lado a lado, com os `<strike>/<s>/<del>`
  destacados nos dois painéis e navegação sincronizada entre riscados
  (◀ ▶ ou setas do teclado) — é a visão para validar a questão do versionamento
  (decisão D-02).
- O comparador precisa do servidor local: dois cliques em
  `cockpit/servir.command` (sobe `servidor.py` na porta 8742, com charset
  correto por arquivo, e abre o cockpit). Todo o resto funciona via `file://`.
- Clicar numa letra da coluna **nível** corrige a classificação da linha
  (override). Fica salvo no navegador (localStorage).
- **Exportar overrides** baixa `overrides.jsonl` — mover para este diretório
  e versionar. A rodada final da classificação (D4) aplica esses overrides
  por cima das regras.
- A ementa é um link para o HTML original em `downloads/`.

Regenerar os dados depois de mudar o pipeline:

```bash
python3 pipeline/triagem/extrair_ementa.py   # → inventario.jsonl (~3 min)
python3 pipeline/triagem/classificar.py      # → classificacao.jsonl
python3 pipeline/triagem/gerar_cockpit.py    # → cockpit/dados.js
```

## Arquivos

| Arquivo | O quê |
|---|---|
| `inventario.jsonl` | 1 linha por HTML: numero, data, ementa, marcações de revogação/vide/conversão, flags de qualidade |
| `classificacao.jsonl` | nível A/B/C/D por arquivo + regra que decidiu |
| `duplicatas.jsonl` | grupos de duplicatas (conteúdo idêntico, âncora de URL, redownload de códigos) com arquivo canônico |
| `faltantes.jsonl` / `faltantes_resolucao.jsonl` | itens dos JSONs sem arquivo em disco e como cada um foi resolvido (baixado / coberto por variante / indisponível no Planalto) |
| `erros_pagina.jsonl` | os 19 arquivos que eram página de erro do Planalto → PDFs/DOC reais baixados ao lado |
| `urls_fora_planalto.jsonl` | URLs dos índices que apontam para fora do planalto.gov.br (fora do pipeline) |
| `cockpit/` | frontend de validação (`index.html` + `dados.js` gerado) |

## Níveis

| Nível | Significado | Site | Índice vetorial | Banco |
|---|---|:---:|:---:|:---:|
| A | norma vigente de conteúdo geral | ✅ | ✅ | ✅ |
| B | norma revogada / MP convertida ou sem eficácia | ✅ | ❌ | ✅ |
| C | ato de efeito concreto (desapropriação, crédito, radiodifusão…) | ✅ | ❌ | metadado |
| D | stub, página de erro, duplicata não-canônica | ❌ | ❌ | ❌ |

Decisão D-01: **nada é apagado de `downloads/`** — a triagem controla o que
entra no índice, não o que existe em disco.
