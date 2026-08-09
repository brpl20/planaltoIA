# Fase 02 — Parser

**Dias:** D6–D20 (3 semanas)
**Objetivo:** HTML do Planalto → estrutura de artigos, separando texto vigente de texto revogado, com metadados e citações.

> **Esta é a fase cara do projeto.** Não pelo custo de máquina — pelo tempo de engenharia. Tudo depois herda a qualidade do que sai daqui. Embeddings, grafo, busca e MCP são construções relativamente diretas sobre um parser bom, e inúteis sobre um parser ruim.

---

## O problema

O HTML do Planalto é exportação de Word acumulada ao longo de 80 anos. Não existe um formato — existem dezenas.

### O caso `<strike>`

Levantado na sessão de 2026-04-07 e ainda em aberto. O que baixamos é a **versão base consolidada**: contém o histórico legislativo inline. O texto original vive dentro de `<strike>`; o vigente aparece ao lado com anotação.

Resultado visível em `downloads/leis_ordinarias_html/2002/L10406.htm`:

```
Art. 3 o São absolutamente incapazes de exercer pessoalmente os atos da vida civil:
  I - os menores de dezesseis anos;
  II - os que, por enfermidade ou deficiência mental...
  III - os que, mesmo por causa transitória, não puderem exprimir sua vontade.

Art. 3º São absolutamente incapazes de exercer pessoalmente os atos da vida
civil os menores de 16 (dezesseis) anos. (Redação dada pela Lei nº 13.146, de 2015)
  I - (Revogado)
  II - (Revogado)
  III - (Revogado)
```

Dois "Art. 3º". O primeiro está em `<strike>`. Um parser ingênuo indexa os dois e a busca devolve direito revogado como se fosse vigente — o pior erro possível num produto jurídico.

Contagem confirmada: `L10406.htm` tem 322 tags `<strike>`; a versão compilada tem 1.

### Existe versão compilada, mas não resolve

`L10406compilada.htm` traz só o vigente (~metade do tamanho). Dois problemas:

1. O sufixo é inconsistente — `compilada`, `compilado`, `-Compilada`. Não existe padrão `*original.htm`.
2. **Perde o histórico**, que é justamente o que um advogado precisa para responder "qual era a redação em 2015?"

### Decisão

**Parsear a versão base e modelar versões de artigo.** Extrair a informação do `<strike>` custa pouco a mais do que descartá-la; descartar é irreversível sem reparsear 3,2 GB.

---

## Modelo de saída

```
lei
  id, tipo, numero, ano, data, ementa, situacao, url_origem, nivel_triagem

artigo
  id, lei_id, numero ("3", "3-A", "927"), ordem, caput_vigente

artigo_versao
  id, artigo_id, texto, vigente (bool), data_inicio, data_fim,
  lei_alteradora_id, tipo_alteracao (redacao|revogacao|inclusao)

dispositivo            -- parágrafos, incisos, alíneas
  id, artigo_versao_id, tipo, rotulo ("§ 1º", "I", "a"), texto, ordem
```

Ponto central: `artigo_versao` é a unidade real. Um artigo é uma sequência de versões no tempo. O "texto atual" é a versão com `vigente = true`.

---

## Variações a tratar

Catálogo do que quebra o parser, a ser completado durante D6:

| Variação | Exemplo |
|---|---|
| Numeração ordinal | `Art. 1º`, `Art. 1o`, `Art. 1º`, `Art. 1.º` |
| Espaçamento corrompido | `Art. 3 o`, `Art . 5º` |
| Artigos inseridos | `Art. 5º-A`, `Art. 5º-B` |
| Numeração romana em normas antigas | `Art. XV` |
| Parágrafo único vs numerado | `Parágrafo único.` / `§ 1º` |
| Incisos | `I -`, `I –`, `I.`, `I)` |
| Alíneas | `a)`, `a -`, `a.` |
| Anexos e tabelas | estruturas fora do fluxo de artigos |
| Normas sem artigo | decretos de efeito concreto (nível C) |
| Encoding | latin-1, cp1252, UTF-8 no mesmo corpus |
| Tabelas do Word | `<table>` usada como layout, não como dado |

---

## Tarefas

### Semana 1 (D6–D10) — amostra e núcleo

- [ ] **D6** — Selecionar 30 leis de teste, estratificadas por era (1940/1970/2002/2024) e categoria. Incluir obrigatoriamente: Código Civil, Código Penal, CLT, CDC, CTN, Lei do Inquilinato, Lei Maria da Penha, uma MP, um decreto simples
- [ ] **D6** — Catálogo de variações: rodar detector de padrões sobre as 30 e listar tudo que aparece
- [ ] **D7** — ⚖️ **VALIDAÇÃO HUMANA #2** — advogado confere a amostra
- [ ] **D8** — `pipeline/parser/normalizar.py`: encoding, limpeza de markup do Word, normalização de espaços
- [ ] **D9–D10** — `pipeline/parser/artigos.py`: detecção de fronteiras de artigo, numeração, ordem

### Semana 2 (D11–D15) — versionamento e dispositivos

- [ ] **D11–D12** — `pipeline/parser/versoes.py`: separar `<strike>` do vigente; parear versões do mesmo artigo
- [ ] **D13** — `pipeline/parser/anotacoes.py`: extrair `(Redação dada pela Lei nº X, de AAAA)`, `(Revogado pela ...)`, `(Vide ...)`, `(Vigência)`, `(Vide ADIN ...)`
- [ ] **D14** — Ligar cada `artigo_versao` à lei alteradora e derivar `data_inicio` / `data_fim`
- [ ] **D15** — `pipeline/parser/dispositivos.py`: parágrafos, incisos, alíneas, com hierarquia

### Semana 3 (D16–D20) — robustez

- [ ] **D16** — Suíte de testes contra as 30 leis validadas; medir precisão de contagem de artigos e de classificação vigente/revogado
- [ ] **D17** — 👤 **REVISÃO DE CÓDIGO** — programador revisa o parser
- [ ] **D18** — Rodada exploratória em 2.000 documentos aleatórios; coletar e agrupar falhas
- [ ] **D19** — Correções da rodada exploratória
- [ ] **D20** — Segunda amostra de 30 leis (diferentes das primeiras) para verificar que não houve sobreajuste

---

## Pontos de validação humana

### ⚖️ VALIDAÇÃO #2 — D7, ~3 horas

O advogado recebe, para cada uma das 30 leis, um relatório lado a lado:

```
LEI 10.406/2002 — CÓDIGO CIVIL

Art. 3º
  ┌─ VIGENTE (desde 2016-01-06, alterado pela Lei 13.146/2015)
  │  São absolutamente incapazes de exercer pessoalmente os atos
  │  da vida civil os menores de 16 (dezesseis) anos.
  └─ REVOGADO (2003-01-11 a 2016-01-05)
     São absolutamente incapazes... I - os menores de dezesseis anos;
     II - os que, por enfermidade...  III - os que, mesmo por causa...

  Total de artigos detectados nesta lei: 2.046
```

Perguntas que ele responde:

1. A contagem de artigos bate?
2. O texto marcado como vigente é o vigente?
3. As datas de vigência estão certas?
4. Algum artigo foi partido ou fundido indevidamente?
5. Parágrafos e incisos estão sob o artigo certo?

**Por que este é o ponto mais crítico do projeto inteiro:** se o parser errar aqui, o erro se propaga silenciosamente por banco, grafo, embeddings e busca — e só reaparece na validação final, três meses depois. Três horas no D7 valem semanas de retrabalho.

### 👤 REVISÃO DE CÓDIGO — D17, ~4 horas

Foco em: tratamento de encoding, casos que caem em exceção silenciosa, e cobertura de teste das variações catalogadas.

---

## Critério de conclusão

- [ ] Contagem de artigos correta em ≥ 98% das 30 leis validadas
- [ ] Classificação vigente/revogado correta em ≥ 97% dos artigos amostrados
- [ ] Segunda amostra (D20) confirma os números sem sobreajuste
- [ ] Taxa de falha < 2% na rodada de 2.000 documentos
- [ ] Todo documento que falha é registrado com o motivo, nunca descartado em silêncio

---

## Riscos

| Risco | Mitigação |
|---|---|
| Parser afinado em normas modernas e ruim em normas antigas | Amostra estratificada por década desde o D6 |
| Sobreajuste às 30 leis de teste | Segunda amostra independente no D20 |
| Casos de borda infinitos consomem o cronograma | 98% é o alvo; o resto vira fila de exceções, não bloqueio |
| Pareamento errado de versões | Validação humana no D7 é especificamente sobre isso |
