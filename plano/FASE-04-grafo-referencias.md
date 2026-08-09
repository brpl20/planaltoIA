# Fase 04 — Grafo de Referências

**Dias:** D26–D35 (2 semanas)
**Objetivo:** ligar norma a norma — no nível do artigo, não da lei.

---

## Três mecanismos, três confiabilidades

O erro comum é tratar os três como a mesma coisa. Eles precisam ser distinguíveis no banco e na interface.

| # | Mecanismo | Fonte | Confiança | Marca no grafo |
|---|---|---|---|---|
| 1 | Relação tipada | anotação oficial no HTML | ~99% | linha sólida |
| 2 | Citação explícita | texto da norma + regex | ~90% com apelidos | linha sólida fina |
| 3 | Correlação semântica | embeddings (Fase 08) | variável | linha pontilhada |
| 4 | Curadoria | advogado (Fase 06) | 100% | linha sólida grossa |

**Regra de interface, não negociável:** correlação semântica precisa ser visualmente distinta das demais. Se um advogado vir sugestão de IA misturada a citação oficial, perde a confiança no produto inteiro na primeira sugestão errada.

---

## Mecanismo 1 — Relação tipada

O Planalto já marca as relações estruturais no HTML:

```
(Redação dada pela Lei nº 13.146, de 2015)
(Revogado pela Lei nº 14.195, de 2021)
(Regulamento)
(Vide Lei nº 14.451, de 2022)   (Vigência)
(Vide ADIN 1.234)
```

Isso é dado estruturado de fonte oficial, com o tipo da relação explícito. É a matéria-prima do grafo e o parser da Fase 02 já extraiu. **É a metade mais valiosa do valor prático** — responde "quem alterou o quê" e "o que está revogado".

Mapeamento:

| Anotação | `relacao` |
|---|---|
| `Redação dada por` | `altera` |
| `Revogado por` / `Revogada por` | `revoga` (invertido: origem é quem revogou) |
| `Regulamento` / `Regulamenta` | `regulamenta` |
| `Vide` | `cita` |
| `Vide ADIN/ADPF/ADC` | `cita`, destino_tipo = `acordao` |

---

## Mecanismo 2 — Citação explícita

O texto cita outra norma pelo nome. É o caso Lei do Inquilinato ↔ Código Civil.

### O problema: citação brasileira é caótica

A mesma norma aparece como:

```
Lei nº 8.245, de 18 de outubro de 1991
Lei 8.245/91
Lei nº 8.245/1991
Lei do Inquilinato
Lei de Locações
a Lei nº 8.245
```

Regex resolve as quatro primeiras. As duas últimas exigem **tabela de apelidos**, que é trabalho de advogado.

### Tabela de apelidos

~200 entradas cobrem praticamente tudo que importa:

```yaml
- id: lei-8245-1991
  apelidos: ["Lei do Inquilinato", "Lei de Locações", "LI"]
- id: lei-10406-2002
  apelidos: ["Código Civil", "CC", "CC/2002", "Novo Código Civil"]
- id: lei-8078-1990
  apelidos: ["Código de Defesa do Consumidor", "CDC"]
- id: decreto-lei-2848-1940
  apelidos: ["Código Penal", "CP"]
- id: lei-11340-2006
  apelidos: ["Lei Maria da Penha"]
```

Armadilha real: `Código Civil` sozinho é ambíguo entre 1916 e 2002. A resolução precisa usar a data da norma citante — norma de 1980 citando "Código Civil" refere-se ao de 1916.

### Nível do artigo importa mais que nível da lei

`Código Civil ↔ CDC` é quase inútil — são dois calhamaços que obviamente se relacionam.

`Art. 927 CC ↔ Art. 14 CDC` (ambos sobre responsabilidade objetiva) é o que o advogado quer.

O extrator precisa capturar `Art. 5º da Lei nº 8.078` como referência artigo→artigo, não lei→lei.

---

## O problema da legislação criminal espalhada

Código Penal + Lei de Drogas + Maria da Penha + Crimes Hediondos + ECA + Lavagem + Estatuto do Desarmamento.

**Esses não se citam entre si.** Nenhum dos mecanismos 1–3 resolve isso de forma confiável.

A resposta é o mecanismo 4: **taxonomia curada**, tratada na [Fase 06](FASE-06-taxonomia.md). Um advogado marca as leis-chave por área e define os microssistemas. São ~4 horas de trabalho de especialista e é mais confiável que qualquer clusterização automática — além de ser o que nenhum concorrente tem, porque exige alguém que saiba direito.

---

## Tarefas

### Semana 1 (D26–D30)

- [ ] **D26** — `pipeline/refs/tipadas.py`: converter anotações do parser em linhas de `referencia` com `mecanismo='tipada'`
- [ ] **D26** — Rodar no corpus; relatório por tipo de relação
- [ ] **D27** — ⚖️ **VALIDAÇÃO HUMANA #3** — tabela de apelidos
- [ ] **D28** — `pipeline/refs/citacoes.py`: regex para as formas numéricas de citação
- [ ] **D29** — `pipeline/refs/resolver.py`: resolve citação → `lei.id`, usando apelidos e desambiguação temporal
- [ ] **D30** — Captura de referência em nível de artigo (`Art. X da Lei Y`)

### Semana 2 (D31–D35)

- [ ] **D31** — Rodada completa; relatório de taxa de resolução e de citações não resolvidas
- [ ] **D32** — Amostrar 150 referências extraídas, estratificadas por mecanismo e confiança
- [ ] **D33** — ⚖️ **VALIDAÇÃO HUMANA #4** — advogado valida as 150
- [ ] **D34** — Recalibrar; medir precisão; ampliar apelidos com o que apareceu em não resolvidas
- [ ] **D35** — Rodada final; materializar visões de grafo (`referencia_out`, `referencia_in` por lei e por artigo)

---

## Pontos de validação humana

### ⚖️ VALIDAÇÃO #3 — D27, ~3 horas

Advogado preenche `plano/dados/apelidos.yaml` com ~200 normas. Entregamos pré-preenchido com as 50 mais óbvias e a lista das 300 leis mais citadas no corpus, ordenada por frequência — ele completa e corrige.

### ⚖️ VALIDAÇÃO #4 — D33, ~2 horas

Planilha de 150 referências:

| origem | destino | relação | mecanismo | confiança | trecho literal | **correto?** |
|---|---|---|---|---|---|---|
| Art. 927 CC | Art. 14 CDC | cita | citacao | 0.88 | "...nos termos do art. 14 da Lei 8.078..." | |

Ele marca ✅/❌ e, quando ❌, indica o correto. Isso dá a precisão real por mecanismo, que vira o limiar de exibição na interface.

---

## Critério de conclusão

- [ ] Relações tipadas extraídas em todo o corpus
- [ ] Taxa de resolução de citações ≥ 85%
- [ ] Precisão ≥ 95% (tipadas) e ≥ 90% (citações) contra a amostra validada
- [ ] Referências em nível de artigo funcionando nos códigos principais
- [ ] Citações não resolvidas registradas para revisão, não descartadas

---

## Riscos

| Risco | Mitigação |
|---|---|
| Ambiguidade CC/1916 vs CC/2002 | Desambiguação pela data da norma citante |
| Falso positivo em número solto ("lei 5") | Limiar de confiança + exigir contexto mínimo |
| Explosão combinatória de arestas nos códigos | Limitar grau do nó na visualização, não na extração |
| Apelidos incompletos derrubam a resolução | Lista das 300 mais citadas guia o advogado ao que importa |
