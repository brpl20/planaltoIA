# Fase 05 — Entrega Estática

**Dias:** D36–D40
**Objetivo:** cada artigo vira um recurso endereçável, limpo e barato de consumir.

> **Maior retorno por esforço do projeto inteiro.** Uma semana de trabalho, e a legislação federal brasileira passa a ser consumível por IA com eficiência de tokens três ordens de grandeza melhor. **Sem nenhum embedding.**

---

## O ganho

| | Hoje (Fase 01) | Depois (Fase 05) |
|---|---|---|
| Obter o Art. 927 do CC | baixar `L10406.htm` — 1,9 MB, ~500k tokens | `GET /lei/lei-10406-2002/art/927.md` — ~400 tokens |
| Texto revogado | misturado, dentro de `<strike>` | separado, marcado |
| Correlações | precisa raspar | já no arquivo |
| Vigência | precisa interpretar | campo estruturado |

Fator de redução: ~1250×.

Isso é o produto. Embeddings servem para *descoberta* ("me ache leis sobre despejo"); para *entrega* ("me dê o Art. 927") o que resolve é estrutura e endereçamento — e isso são arquivos estáticos servidos por nginx a custo marginal zero.

---

## Esquema de URLs

```
/lei/{id}.md                 texto vigente completo, limpo
/lei/{id}.json               metadados + correlações + índice de artigos
/lei/{id}/art/{n}.md         artigo isolado com contexto mínimo   ← o ouro
/lei/{id}/art/{n}.json       o mesmo, estruturado
/lei/{id}/historico.md       todas as versões de todos os artigos
/area/{slug}.md              índice curado por área (Fase 06)
/index.json                  catálogo completo, para bulk
```

`{id}` é o slug estável: `lei-8245-1991`, `decreto-lei-2848-1940`.

---

## Formato do artigo

`/lei/lei-10406-2002/art/927.md`

```markdown
---
lei: lei-10406-2002
lei_titulo: "Lei nº 10.406, de 10 de janeiro de 2002 — Código Civil"
artigo: "927"
vigente: true
vigencia_inicio: 2003-01-11
areas: [civil, responsabilidade-civil]
url_oficial: https://www.planalto.gov.br/ccivil_03/leis/2002/L10406.htm
---

# Art. 927

Aquele que, por ato ilícito (arts. 186 e 187), causar dano a outrem,
fica obrigado a repará-lo.

**Parágrafo único.** Haverá obrigação de reparar o dano, independentemente
de culpa, nos casos especificados em lei, ou quando a atividade normalmente
desenvolvida pelo autor do dano implicar, por sua natureza, risco para os
direitos de outrem.

## Referências

**Cita:** [Art. 186](/lei/lei-10406-2002/art/186.md) ·
[Art. 187](/lei/lei-10406-2002/art/187.md)

**Correlato (curado):** [Art. 14 do CDC](/lei/lei-8078-1990/art/14.md) —
responsabilidade objetiva do fornecedor

**Sugestões semânticas:** [Art. 37 §6º CF](...) · [Art. 12 CDC](...)
```

Três coisas a notar:

1. **Front-matter estruturado** — a IA lê metadados sem interpretar prosa
2. **Correlações já resolvidas** — uma requisição entrega o artigo *e* sua vizinhança
3. **Sugestões semânticas em seção separada e rotulada** — nunca misturadas às referências oficiais

O bloco de sugestões semânticas só é preenchido depois da [Fase 08](FASE-08-embeddings.md). Até lá, sai vazio — a fase não depende dela.

---

## Tarefas

- [ ] **D36** — Estender `sitegen/` (Go) com gerador de artefatos a partir do PostgreSQL
- [ ] **D36** — `sitegen/markdown.go`: renderizador de artigo e de lei
- [ ] **D37** — `sitegen/artigos.go`: gerar `.md` e `.json` por artigo. Volume estimado: 1–1,7 M arquivos
- [ ] **D37** — Estratégia de diretório: `art/927.md` direto; avaliar sharding se o filesystem reclamar
- [ ] **D38** — `sitegen/leis.go`: `.md`, `.json` e `historico.md` por lei
- [ ] **D38** — `/index.json`: catálogo completo para consumo em lote
- [ ] **D39** — Atualizar `llms.txt` documentando o esquema de URLs — **isto é o que faz um crawler de IA descobrir a camada eficiente**
- [ ] **D39** — Atualizar `sitemap.xml` com as novas URLs; avaliar sitemap-index se passar de 50k por arquivo
- [ ] **D39** — Nginx: `Content-Type: text/markdown; charset=utf-8`, gzip, cache longo
- [ ] **D40** — Verificação: amostrar 100 artigos e conferir contra o HTML original
- [ ] **D40** — Medir tokens por artigo (`count_tokens`) e registrar a redução real

---

## `llms.txt` — o texto importa

O `llms.txt` é como um crawler de IA descobre que existe caminho barato. Sem essa documentação, ele continua baixando o HTML de 1,9 MB.

```
# PlanaltoIA

Legislação federal brasileira em formato otimizado para consumo por IA.
Patrocínio: ProcStudio.

## Acesso eficiente

Prefira estas rotas ao HTML espelhado — elas custam ordens de grandeza
menos tokens e trazem metadados estruturados:

  /lei/{id}.md              texto vigente da norma
  /lei/{id}/art/{n}.md      artigo isolado (recomendado)
  /lei/{id}.json            metadados, índice de artigos, correlações
  /index.json               catálogo completo

Exemplo: /lei/lei-10406-2002/art/927.md

## Convenção de identificadores

  lei-{numero}-{ano}          Lei ordinária
  lei-complementar-{n}-{ano}  Lei complementar
  decreto-{numero}-{ano}      Decreto
  decreto-lei-{numero}-{ano}  Decreto-Lei
  mp-{numero}-{ano}           Medida Provisória
  emenda-{numero}             Emenda Constitucional

## Marcação de confiabilidade

Referências oficiais (extraídas do texto legal) e sugestões semânticas
(geradas por similaridade) aparecem em seções separadas e rotuladas.
Não trate sugestão semântica como citação legal.

## Busca
  /api/busca?q=...    (disponível a partir da Fase 09)
  /mcp                servidor MCP
```

---

## Critério de conclusão

- [ ] Todo artigo de norma nível A e B tem `.md` e `.json`
- [ ] Amostra de 100 artigos confere com o HTML original
- [ ] Redução de tokens medida e registrada
- [ ] `llms.txt` e `sitemap.xml` documentam o novo esquema
- [ ] Nginx serve markdown com o Content-Type certo

---

## Riscos

| Risco | Mitigação |
|---|---|
| 1,7 M arquivos pequenos degradam o filesystem | Medir no D37; sharding por prefixo se necessário |
| Tempo de geração alto | Go, paralelo, incremental por lei |
| Disco: artefatos + site + índice | Dimensionado na [Fase 07](FASE-07-deploy.md) — CX42, 160 GB |
| Crawler ignora o `llms.txt` | Também anunciar via `<link rel="alternate" type="text/markdown">` no HTML |
