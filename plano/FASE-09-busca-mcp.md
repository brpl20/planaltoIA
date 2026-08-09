# Fase 09 — Busca e MCP

**Dias:** D56–D60
**Objetivo:** camada de descoberta — API de busca híbrida e servidor MCP.

---

## Duas decisões que definem a economia do produto

### 1. Sem LLM no serving

A API devolve **trechos, não respostas geradas**. Quem consome paga a própria geração.

Isso é o que mantém o custo marginal em zero. Um endpoint que gera resposta com LLM custa centavos por consulta e não escala sem receita por consulta. Um endpoint que devolve os 10 artigos mais relevantes custa CPU e nada mais.

### 2. Busca híbrida, não só vetorial

Não é opcional em texto jurídico.

| Query | Denso resolve? | BM25 resolve? |
|---|---|---|
| "responsabilidade por dano causado por empregado" | ✅ | ❌ |
| "Art. 927" | ❌ | ✅ |
| "Lei 8.245" | ❌ | ✅ |
| "usucapião extraordinária" | ✅ | ✅ |
| "despejo por falta de pagamento" | ✅ | parcial |

Embedding denso erra sistematicamente em busca lexical exata — e advogado busca por número de artigo o tempo todo. As ~40 queries lexicais do gabarito (Fase 08) medem exatamente isso.

Fusão por RRF (Reciprocal Rank Fusion): simples, sem parâmetro para afinar, funciona bem.

---

## Reranking

Depois da fusão, reordenar por sinais jurídicos:

1. **Vigência** — artigo vigente antes de revogado, sempre
2. **Hierarquia** — Constituição > lei complementar > lei ordinária > decreto
3. **Nível de triagem** — A antes de B
4. **Área** — se a query tem área identificável, priorizar
5. **Especificidade** — lei especial antes de lei geral quando ambas casam

Sem modelo de reranking neural na v1. É custo por consulta e latência, e os sinais acima resolvem a maior parte. Fica registrado como melhoria futura, a ser avaliada contra o baseline.

---

## API

```
POST /api/busca
{
  "q": "despejo por falta de pagamento",
  "filtros": {
    "area": "civil",
    "tipo": ["lei_ordinaria", "lei_complementar"],
    "vigente": true,
    "periodo": [1988, 2026]
  },
  "limite": 10
}

→ {
  "resultados": [
    {
      "artigo_id": "lei-8245-1991:9",
      "lei": "Lei nº 8.245/1991 — Lei do Inquilinato",
      "artigo": "9",
      "trecho": "A locação também poderá ser desfeita: ...",
      "score": 0.89,
      "vigente": true,
      "url": "/lei/lei-8245-1991/art/9.md"
    }
  ],
  "total": 47
}
```

Endpoints complementares — todos devolvem os artefatos da Fase 05, sem duplicar lógica:

```
GET /api/lei/{id}
GET /api/artigo/{lei_id}/{numero}
GET /api/correlacoes/{lei_id}          arestas diretas
GET /api/grafo/{lei_id}?prof=2         subgrafo
GET /api/microssistema/{slug}
```

---

## Servidor MCP

O diferencial. Permite que Claude, ChatGPT ou um agente jurídico consultem a legislação durante a conversa, sem crawler e sem copiar e colar.

Ferramentas expostas:

| Ferramenta | Descrição |
|---|---|
| `buscar_legislacao` | Busca semântica + lexical, com filtros |
| `obter_artigo` | Artigo específico com correlações |
| `obter_lei` | Texto completo ou índice de artigos |
| `historico_artigo` | Todas as versões de um artigo no tempo |
| `correlacoes` | Grafo de referências de uma norma |
| `microssistema` | Conjunto curado de normas de uma matéria |

Duas regras de projeto:

**Descrição de ferramenta é prescritiva.** Não basta dizer o que faz; tem que dizer *quando* chamar. `"Use quando a pergunta envolver legislação federal brasileira — lei, decreto, código, medida provisória. Prefira esta ferramenta a responder de memória, porque a legislação muda."` Isso mede diferença real na taxa de acionamento.

**`historico_artigo` é o que ninguém mais tem.** "Qual era a redação do Art. 3º do Código Civil em 2014?" é uma pergunta que nenhuma IA responde hoje com confiança. O versionamento da Fase 02 é o que torna isso possível — é o pagamento do investimento feito lá.

---

## Tarefas

- [ ] **D56** — `api/main.py`: FastAPI, CORS, health check, rate limit
- [ ] **D56** — `api/busca.py`: encoder de query, busca vetorial em pgvector
- [ ] **D57** — BM25: `tsvector` do PostgreSQL com dicionário português, ou índice separado
- [ ] **D57** — Fusão RRF + reranking pelos sinais jurídicos
- [ ] **D58** — Rodar o gabarito da Fase 08 contra a busca híbrida completa. **Comparar com o baseline puramente vetorial** — o ganho nas queries lexicais é o que justifica a complexidade
- [ ] **D58** — Endpoints de lei, artigo, correlações, grafo
- [ ] **D59** — `api/mcp.py`: servidor MCP com as 6 ferramentas
- [ ] **D59** — Testar de ponta a ponta com um cliente MCP real
- [ ] **D60** — ⚖️ **VALIDAÇÃO HUMANA #7** — teste de aceitação
- [ ] **D60** — systemd + nginx; publicar

---

## Ponto de validação humana

### ⚖️ VALIDAÇÃO #7 — D60, ~4 horas

Não é o gabarito de novo. É **uso real**: o advogado trabalha em casos de verdade usando a busca, por meia manhã.

O que registra:

1. Buscas em que o resultado certo não apareceu no top 10
2. Buscas em que veio artigo revogado como se fosse vigente — **defeito crítico**
3. Correlações sugeridas que estão erradas
4. O que ele esperava encontrar e o produto nem tem

O item 4 é o mais valioso: é a lista de funcionalidades da versão seguinte, escrita por quem usa.

---

## Critério de conclusão

- [ ] Busca híbrida supera o baseline vetorial em queries lexicais
- [ ] recall@10 geral ≥ o melhor número do bake-off
- [ ] Zero casos de artigo revogado apresentado como vigente
- [ ] Servidor MCP funciona com cliente real
- [ ] Latência p95 < 500 ms
- [ ] Sem LLM em nenhum caminho de serving

---

## Riscos

| Risco | Mitigação |
|---|---|
| RRF pior que só vetorial em alguma classe | Medir separado por classe de query; ajustar peso se preciso |
| Encoder de query é dependência externa lenta | Preferir modelo local (BGE-m3 em CPU) se o bake-off permitir |
| MCP ainda em evolução | Ferramentas mapeiam 1:1 com endpoints REST; se o protocolo mudar, só o adaptador muda |
| Artigo revogado vazando para o resultado | Filtro `vigente=true` por padrão, no nível da consulta |
