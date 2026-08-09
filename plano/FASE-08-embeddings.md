# Fase 08 — Embeddings

**Dias:** D46–D55 (2 semanas)
**Objetivo:** índice vetorial para descoberta semântica.

---

## O custo de indexar é irrelevante

Corpus: ~400 MB de texto limpo após a triagem ≈ **110 M tokens**.

| Modelo | Preço | Corpus inteiro |
|---|---|---|
| `text-embedding-3-small` | $0,02/1M | **~$2** |
| `text-embedding-3-large` | $0,13/1M | **~$15** |
| `voyage-3-large` | ~$0,18/1M | **~$20** |
| BGE-m3 self-hosted | GPU ~30 min | **~$1** |

Indexar a legislação federal brasileira inteira custa o preço de um almoço. Rodar o bake-off com 4 modelos: ~$60.

**Consequência prática:** não gaste tempo otimizando custo de embedding. Escolha por qualidade, medida. O orçamento do projeto vai para o parser (Fase 02) e para a curadoria (Fase 06).

---

## Chunking

**Unidade = artigo com seus parágrafos, incisos e alíneas.**

Três razões:

1. É a unidade semântica natural do direito — advogado pensa em artigos
2. Alinha com a camada de entrega: o chunk indexado **é** o arquivo servido em `/lei/{id}/art/{n}.md`
3. Tamanho médio compatível com janela de embedding

Regras:

- Indexar **apenas versões vigentes**. Texto revogado fica no banco, consultável, fora do índice
- Indexar **apenas nível A** (Fase 00). Ato de efeito concreto não entra
- Artigo longo demais (> 2.000 tokens) é dividido por parágrafo, mantendo o caput em todos os pedaços
- Norma sem artigos (nível C) não gera chunk
- Cada chunk carrega prefixo de contexto: `"Lei nº 8.245/1991 (Lei do Inquilinato) — Art. 22"` — melhora recall e custa ~15 tokens

Estimativa após triagem: **600k a 900k chunks** (bem menos que os 1,5 M pré-triagem).

---

## Bake-off

A escolha do modelo é por medição, não por nome. `voyage-law-2` parece feito sob medida, mas seu treino é predominantemente **common law anglo-americano** — direito civil brasileiro em português é outro universo lexical e conceitual. Pode funcionar bem; pode não funcionar. **Meça.**

| Candidato | Dims | Por quê |
|---|---|---|
| `text-embedding-3-large` (truncado 1024) | 1024 | baseline barato, multilíngue decente |
| `voyage-3-large` | 1024 | forte em retrieval geral |
| `voyage-law-2` | 1024 | domínio jurídico — hipótese a testar |
| BGE-m3 (self-hosted) | 1024 | independência de API, reindexação livre, denso + esparso no mesmo modelo |

Protocolo: indexar o **mesmo subconjunto de ~50k chunks** com os quatro, rodar as 200 queries do gabarito, medir:

- **recall@10** — a resposta certa está entre as 10 primeiras?
- **MRR** — quão alto ela aparece?
- **recall@10 em queries lexicais** ("Art. 927", "Lei 8.245") — onde denso costuma falhar
- latência de encoding de query
- custo por 1M tokens

Critério de desempate: se a diferença de recall for < 3 pontos, escolher o self-hosted (BGE-m3) por independência de API e liberdade de reindexação.

---

## Quantização

int8 desde o início.

| Formato | 800k chunks × 1024 dims |
|---|---|
| float32 | 3,3 GB |
| int8 | 820 MB |
| binário + rescoring | 100 MB |

int8 tipicamente perde < 1% de recall. Medir no D54 e confirmar.

---

## Tarefas

### Semana 1 (D46–D50)

- [ ] **D46** — Preparar material do gabarito: exportar 500 artigos representativos por área, para o advogado usar de referência
- [ ] **D47–D48** — ⚖️ **VALIDAÇÃO HUMANA #6** — 200 queries + gabarito
- [ ] **D49** — `pipeline/chunker.py`: artigo → chunk com prefixo de contexto. Testar em Código Penal (muitos artigos), lei de artigo único, lei com anexo
- [ ] **D50** — Rodar chunking no corpus nível A; relatório de distribuição de tamanho

### Semana 2 (D51–D55)

- [ ] **D51** — `pipeline/embedder.py`: interface única para OpenAI, Voyage e local. Lote, rate limit, retomada
- [ ] **D52** — Indexar subconjunto de 50k com os 4 candidatos
- [ ] **D53** — `pipeline/avaliar.py`: rodar o gabarito, gerar tabela comparativa
- [ ] **D53** — 👤⚖️ **DECISÃO CONJUNTA** — escolher o modelo pelos números
- [ ] **D54** — Testar int8 vs float32 no modelo escolhido; confirmar perda < 1%
- [ ] **D55** — Indexar corpus completo; criar índice HNSW em pgvector

---

## Ponto de validação humana

### ⚖️ VALIDAÇÃO #6 — D47–D48, 1 a 2 dias

**O maior pedido ao advogado em todo o projeto, e o mais importante.**

Ele produz 200 linhas:

| # | query (como um advogado escreveria) | artigos corretos | área |
|---|---|---|---|
| 1 | despejo por falta de pagamento | `lei-8245-1991:9`, `lei-8245-1991:59`, `lei-8245-1991:62` | civil |
| 2 | responsabilidade objetiva por dano de empregado | `lei-10406-2002:932`, `lei-10406-2002:933`, `lei-10406-2002:927` | civil |
| 3 | prazo prescricional cobrança de aluguel | `lei-10406-2002:206` | civil |
| 4 | art 157 | `decreto-lei-2848-1940:157` | penal |

Composição pedida:

- ~140 queries em linguagem natural (o caso normal)
- ~40 queries lexicais — número de artigo, número de lei, nome de instituto. Estas medem a necessidade de BM25
- ~20 queries difíceis — matéria que atravessa várias leis, para testar microssistemas

Distribuir por área proporcionalmente ao uso real, não uniformemente.

**Por que não dá para terceirizar isso:** eu não sei o que um advogado brasileiro realmente busca, nem como ele escreve a busca. Sem esse gabarito, a escolha de modelo é chute com nome bonito.

---

## Critério de conclusão

- [ ] Gabarito de 200 queries versionado em `plano/dados/gabarito.yaml`
- [ ] Tabela comparativa dos 4 candidatos com recall@10 e MRR
- [ ] Modelo escolhido, com a justificativa registrada em `DECISOES.md`
- [ ] Corpus nível A indexado, quantizado em int8
- [ ] Perda de recall por quantização medida e < 1%
- [ ] Baseline de recall registrado — referência para qualquer melhoria futura

---

## Riscos

| Risco | Mitigação |
|---|---|
| Gabarito enviesado para uma área | Distribuição por área definida antes de escrever as queries |
| Nenhum modelo atinge recall aceitável | Busca híbrida da Fase 09 é a rede de segurança; e fine-tuning fica como Fase futura |
| `voyage-law-2` decepciona em PT-BR | Por isso são 4 candidatos, não 1 |
| Reindexar tudo por troca de modelo | Custa ~$20 e algumas horas — barato, não é trava |
