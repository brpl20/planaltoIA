# PlanaltoIA — Plano de Implementação

Índice mestre. Cada fase tem arquivo próprio com tarefas, critérios de conclusão e pontos de validação humana.

**Horizonte:** ~13 semanas (65 dias úteis) — ver [PLANO-DIAS.md](PLANO-DIAS.md)
**Objetivo final:** legislação federal brasileira servida de forma que uma IA consuma com o menor custo de tokens possível, e um advogado encontre o que precisa por busca semântica.

---

## Princípio econômico do projeto

Aceitamos custo inicial alto (parser, curadoria, indexação) para chegar a custo marginal de serving próximo de zero.

Isso leva a três decisões que atravessam todo o plano:

1. **Sem LLM no serving.** A API devolve trechos, não respostas geradas. Quem consome paga a própria geração.
2. **Tudo previsível é pré-computado.** A legislação muda semanalmente; artefatos estáticos gerados no build eliminam o banco do caminho de leitura.
3. **O custo que otimizamos é o do consumidor.** Servir o Art. 927 isolado (~400 tokens) em vez do Código Civil inteiro (~500k tokens) é um ganho de três ordens de grandeza para quem consome.

---

## Fases

| # | Fase | Arquivo | Status | Dias |
|---|------|---------|--------|------|
| — | Scraper e download | — | ✅ Feito | — |
| 00 | Triagem do corpus | [FASE-00-triagem-corpus.md](FASE-00-triagem-corpus.md) | 🔶 D1–D2 feitos (2026-08-11) — falta Validação #1 | D1–D5 |
| 00b | Relevância por citação | [FASE-00b-relevancia-por-citacao.md](FASE-00b-relevancia-por-citacao.md) | ✅ Feito (2026-12-16) | — |
| 01 | Site estático | [FASE-01-site-estatico.md](FASE-01-site-estatico.md) | ✅ Feito | — |
| 02 | Parser | [FASE-02-parser.md](FASE-02-parser.md) | ⬜ | D6–D20 |
| 03 | Banco e ingestão | [FASE-03-banco-ingestao.md](FASE-03-banco-ingestao.md) | ⬜ | D21–D25 |
| 04 | Grafo de referências | [FASE-04-grafo-referencias.md](FASE-04-grafo-referencias.md) | ⬜ | D26–D35 |
| 05 | Entrega estática | [FASE-05-entrega-estatica.md](FASE-05-entrega-estatica.md) | ⬜ | D36–D40 |
| 06 | Taxonomia e microssistemas | [FASE-06-taxonomia.md](FASE-06-taxonomia.md) | ⬜ | D41–D43 |
| 07 | Deploy | [FASE-07-deploy.md](FASE-07-deploy.md) | ⬜ | D44–D45 |
| 08 | Embeddings | [FASE-08-embeddings.md](FASE-08-embeddings.md) | ⬜ | D46–D55 |
| 09 | Busca e MCP | [FASE-09-busca-mcp.md](FASE-09-busca-mcp.md) | ⬜ | D56–D60 |
| 10 | Frontend | [FASE-10-frontend.md](FASE-10-frontend.md) | ⬜ | D61–D63 |
| 11 | Pipeline de atualização | [FASE-11-pipeline-atualizacao.md](FASE-11-pipeline-atualizacao.md) | ⬜ | D64–D65 |

## Documentos de apoio

| Arquivo | Conteúdo |
|---|---|
| [PLANO-DIAS.md](PLANO-DIAS.md) | Cronograma dia a dia, 13 semanas |
| [HUMANO-NO-LOOP.md](HUMANO-NO-LOOP.md) | Os 8 momentos em que o especialista entra, e o que exatamente ele faz |
| [FONTES-EXTERNAS.md](FONTES-EXTERNAS.md) | Código comentado, LexML, jurisprudência — o que dá pra usar e como |
| [DECISOES.md](DECISOES.md) | Registro de decisões arquiteturais e o porquê |
| [CONTINUIDADE.md](CONTINUIDADE.md) | Onde o projeto parou, onde estão os dados e os próximos passos |

---

## Estado atual do corpus

Levantado em 2026-08-09 sobre `downloads/`.

| Categoria | Arquivos | Tamanho |
|---|---:|---:|
| Decretos | 27.695 | 1,7 GB |
| Leis Ordinárias | 14.603 | 722 MB |
| Decretos não numerados | 14.520 | 496 MB |
| Medidas Provisórias | 7.475 | 251 MB |
| Decretos-Leis | 3.522 | 71 MB |
| Leis Complementares | 230 | 18 MB |
| PECs / Emendas | 45 | 1,1 MB |
| Estatutos | 15 | 4,2 MB |
| Códigos | 14 | 14 MB |
| Leis Delegadas | 13 | 460 KB |
| **Total** | **68.132** | **3,2 GB** |

Atualizações de 2026-08-11 (ver `triagem/README.md`):

- **Constituição adicionada**: `constituicao_html/` — CF/1988 (base + compilada), 139 ECs, 6 ECRs (147 arquivos, 6,3 MB)
- **Deduplicação**: 60 grupos / 82 arquivos não-canônicos em `triagem/duplicatas.jsonl` (nada apagado, D-01)
- **Faltantes resolvidos**: dos 24 itens mapeados sem arquivo, 3 baixados, 10 já cobertos por variante em disco, 11 indisponíveis no Planalto (`triagem/faltantes_resolucao.jsonl`)
- **19 páginas de erro** de MPs substituídas pelos PDFs/DOC reais, baixados ao lado
- **Triagem D1–D2 executada**: A 48,2% · B 21,7% · C 30,0% · D 0,1% — dentro das faixas estimadas. Cockpit de validação em `triagem/cockpit/index.html`

---

## Arquitetura em duas camadas

```
              PIPELINE (offline)
  HTML bruto → parser → PostgreSQL (canônico)
                            ├→ artefatos estáticos (.md/.json)
                            └→ embeddings → índice vetorial

              SERVING (online, custo ~zero)
  nginx    → /ccivil_03/...        HTML humano
             /lei/{id}.md          texto limpo
             /lei/{id}/art/{n}.md  artigo isolado
             /lei/{id}.json        metadados + correlações
  FastAPI  → /api/busca            híbrida (vetorial + BM25)
             /mcp                  servidor MCP
```

**Camada de entrega** (Fase 05): arquivos estáticos, resolve o consumo por IA sem nenhum embedding.
**Camada de descoberta** (Fases 08–09): embeddings, resolve "me ache leis sobre X".

A entrega vem antes da descoberta porque entrega mais valor por esforço.
