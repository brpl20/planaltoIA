# Fase 06 — Taxonomia e Microssistemas

**Dias:** D41–D43
**Objetivo:** resolver a legislação espalhada, que nenhum mecanismo automático resolve bem.

---

## O problema

Um advogado criminalista trabalha com um conjunto que inclui:

```
Código Penal (DL 2.848/1940)
Código de Processo Penal (DL 3.689/1941)
Lei de Drogas (11.343/2006)
Lei Maria da Penha (11.340/2006)
Crimes Hediondos (8.072/1990)
Lavagem de Dinheiro (9.613/1998)
Estatuto do Desarmamento (10.826/2003)
Lei de Execução Penal (7.210/1984)
Crimes contra a Ordem Tributária (8.137/1990)
ECA (8.069/1990) — parte infracional
Lei de Organização Criminosa (12.850/2013)
```

**Essas normas em grande parte não se citam entre si.** Extração de citação não as conecta. Correlação semântica conecta algumas e inventa outras.

## A resposta: curadoria

Um advogado marca as leis-chave por área e define os agrupamentos. É trabalho de especialista, leva poucas horas, e é mais confiável que qualquer clusterização automática.

Não por acaso, é também o que nenhum concorrente tem — porque exige alguém que saiba direito, não alguém que saiba Python.

---

## Dois níveis

### 1. Áreas — classificação ampla

```yaml
areas:
  - slug: civil
    nome: Direito Civil
    subareas: [obrigacoes, contratos, responsabilidade-civil, familia,
               sucessoes, reais, empresarial]
  - slug: penal
    nome: Direito Penal
    subareas: [parte-geral, parte-especial, processo-penal, execucao-penal,
               penal-economico]
  - slug: trabalho
  - slug: tributario
  - slug: administrativo
  - slug: constitucional
  - slug: consumidor
  - slug: previdenciario
  - slug: ambiental
  - slug: processual-civil
```

Uma norma pode estar em mais de uma área. O ECA é `crianca-adolescente` **e** `penal`.

### 2. Microssistemas — conjuntos de trabalho

O conceito que a doutrina usa e que o produto precisa expor:

```yaml
microssistemas:
  - slug: locacao-urbana
    nome: Locação Urbana
    descricao: >
      Regime das locações de imóveis urbanos: lei especial, regras gerais
      de locação de coisas no Código Civil e proteção contratual do CDC
      quando aplicável.
    nucleo:
      - lei-8245-1991
    complementares:
      - id: lei-10406-2002
        artigos: ["565-578"]
        nota: locação de coisas — regra geral subsidiária
      - id: lei-8078-1990
        nota: aplicável em locação por administradora

  - slug: penal-economico
    nome: Direito Penal Econômico
    nucleo:
      - lei-9613-1998    # lavagem
      - lei-8137-1990    # ordem tributária
      - lei-7492-1986    # sistema financeiro
      - lei-12846-2013   # anticorrupção
      - lei-12850-2013   # organização criminosa
    complementares:
      - id: decreto-lei-2848-1940
        artigos: ["171", "299", "312-327"]

  - slug: tutela-coletiva
    nome: Microssistema de Tutela Coletiva
    nucleo:
      - lei-7347-1985    # ACP
      - lei-8078-1990    # CDC, parte processual
      - lei-4717-1965    # ação popular
      - lei-12016-2009   # MS coletivo
```

O campo `nota` é o que dá valor real: explica *por que* a norma pertence ao conjunto. Isso vira contexto de altíssima qualidade para uma IA — é conhecimento jurídico que não está em lugar nenhum do texto legal.

---

## Tarefas

- [ ] **D41** — Preparar material: lista das 500 leis mais citadas (da Fase 04) + esqueleto YAML com áreas pré-definidas e ~80 leis-âncora já classificadas
- [ ] **D42** — ⚖️ **VALIDAÇÃO HUMANA #5** — advogado preenche a taxonomia
- [ ] **D43** — `pipeline/taxonomia.py`: carregar YAML, popular `lei.areas`, criar `referencia` com `mecanismo='curada'` e `confianca=1.0`
- [ ] **D43** — Propagação: norma não classificada herda área por citação a norma-núcleo classificada (confiança menor, marcada como inferida)
- [ ] **D43** — Gerar `/area/{slug}.md` e `/microssistema/{slug}.md` na camada estática

---

## Ponto de validação humana

### ⚖️ VALIDAÇÃO #5 — D42, ~4 horas

Duas entregas:

**(a) Classificar as ~300 leis mais citadas por área.** Recebe planilha ordenada por frequência de citação; classifica de cima para baixo. Se cansar na 200ª, as 100 restantes ficam para depois — a ordenação por citação garante que o esforço vai para o que mais aparece.

**(b) Definir 10–15 microssistemas.** Um por área principal, com núcleo, complementares e a nota explicando a relação. Este é o item de maior valor da fase.

Alvo mínimo aceitável: 200 leis classificadas e 10 microssistemas. Isso já cobre a maior parte do uso real.

---

## Critério de conclusão

- [ ] ≥ 200 leis com área atribuída
- [ ] ≥ 10 microssistemas definidos com nota explicativa
- [ ] Propagação por citação rodada e marcada como inferida
- [ ] Páginas `/area/` e `/microssistema/` geradas

---

## Riscos

| Risco | Mitigação |
|---|---|
| Advogado tenta classificar 68k leis | Escopo explícito: as 300 mais citadas, nessa ordem |
| Discordância doutrinária sobre limites de microssistema | Não existe resposta única; registra-se a escolha em `DECISOES.md` |
| Taxonomia envelhece | YAML versionado em git, revisão trimestral |
