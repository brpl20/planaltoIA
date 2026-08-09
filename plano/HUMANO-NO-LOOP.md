# Humano no Loop

Os momentos em que o especialista entra, o que exatamente faz, e por que não dá para automatizar.

---

## Resumo

| # | Dia | Quem | Duração | O quê | Destrava |
|---|---|---|---|---|---|
| 1 | D3 | ⚖️ | 2 h | Validar triagem do corpus | Fase 00 |
| 2 | D7 | ⚖️ | 3 h | **Validar parser** ← o mais crítico | Fase 02 |
| — | D17 | 👤 | 4 h | Revisão de código do parser | Fase 02 |
| 3 | D27 | ⚖️ | 3 h | Tabela de apelidos | Fase 04 |
| 4 | D33 | ⚖️ | 2 h | Validar referências extraídas | Fase 04 |
| 5 | D42 | ⚖️ | 4 h | Taxonomia e microssistemas | Fase 06 |
| — | D44 | 👤 | 3 h | Conta Hetzner, DNS | Fase 07 |
| 6 | D47–D48 | ⚖️ | 1–2 dias | **Gabarito de 200 queries** ← o maior pedido | Fase 08 |
| 7 | D53 | 👤⚖️ | 1 h | Escolher modelo de embedding | Fase 08 |
| 8 | D60 | ⚖️ | 4 h | Teste de aceitação | Fase 09 |

**Total do advogado: ~3,5 dias**, distribuídos em 8 momentos ao longo de 13 semanas.
**Total do programador: ~1 dia** além do desenvolvimento.

Nenhum é opcional. Cada um destrava a fase seguinte.

---

## Os dois que mais importam

### #2 — Validar o parser (D7)

**Se só houver tempo para um, é este.**

Se o parser errar, o erro se propaga silenciosamente por banco, grafo, embeddings, busca e MCP — e só reaparece na validação #8, três meses depois. Três horas no D7 valem semanas de retrabalho.

Formato: relatório por lei com vigente e revogado lado a lado, e a contagem de artigos. Ver [FASE-02](FASE-02-parser.md#pontos-de-validação-humana).

### #6 — Gabarito de queries (D47–D48)

**O maior pedido, e o que não dá para terceirizar.**

Um modelo de linguagem não sabe o que um advogado brasileiro realmente busca nem como escreve a busca. Sem gabarito, a escolha do modelo de embedding é chute com nome bonito — e o baseline para medir qualquer melhoria futura não existe.

200 linhas: query + artigos corretos. Ver [FASE-08](FASE-08-embeddings.md#ponto-de-validação-humana).

---

## Como preparamos cada validação

Regra: **o humano nunca começa de folha em branco.** Toda validação chega pré-preenchida, ordenada por importância, e ele corrige em vez de criar.

| Validação | O que entregamos pronto |
|---|---|
| #1 Triagem | 300 documentos amostrados, classificação sugerida preenchida |
| #2 Parser | Relatório lado a lado, contagens calculadas |
| #3 Apelidos | 50 mais óbvios já preenchidos + as 300 leis mais citadas, ordenadas |
| #4 Referências | 150 referências com trecho literal de origem |
| #5 Taxonomia | Áreas pré-definidas + 80 leis-âncora classificadas |
| #6 Gabarito | 500 artigos representativos por área, como material de consulta |
| #8 Aceitação | Roteiro de casos, formulário de registro |

Se ele cansar no meio, a ordenação por importância garante que o esforço já gasto foi no que mais importa.

---

## Formato dos entregáveis

Tudo versionado em git, em `plano/dados/`:

```
plano/dados/
├── triagem-validacao.csv     #1
├── parser-validacao.md       #2
├── apelidos.yaml             #3
├── referencias-validacao.csv #4
├── taxonomia.yaml            #5
├── gabarito.yaml             #6
└── aceitacao.md              #8
```

Planilha para o que é linha a linha; YAML para o que é estrutura. Nada em ferramenta proprietária — esses arquivos são ativos do projeto tanto quanto o código.

---

## Se o advogado for o próprio desenvolvedor

Os prazos assumem pessoas diferentes. Sendo a mesma pessoa, o total continua ~3,5 dias, mas some o custo de coordenação — na prática o cronograma encurta em cerca de uma semana.

O que **não** muda: essas horas continuam sendo trabalho de advogado, não de programador. A tentação de "resolver rápido no código" no lugar de sentar e classificar é exatamente o que degrada o produto. A curadoria é o diferencial competitivo; o código, qualquer um escreve.
