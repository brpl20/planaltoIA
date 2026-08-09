# Fase 00 — Triagem do Corpus

**Dias:** D1–D5
**Objetivo:** separar norma jurídica útil de ato administrativo de efeito concreto, antes de gastar parser, embedding e disco com lixo.

---

## Por que isso vem primeiro

Amostrei o corpus. Uma fatia grande dele não é legislação em sentido útil — é ato administrativo transitório que já cumpriu seu efeito.

Amostra real de `decretos_nao_numerados_html/2015/`:

```
Dsn14130  Declara de utilidade pública, para fins de desapropriação, em favor da...
Dsn14131  Declara de utilidade pública, para fins de desapropriação, em favor da...
Dsn14132  Declara de utilidade pública, para fins de desapropriação, em favor da...
Dsn14133  Reabre, em favor de diversos órgãos do Poder Executivo, de Encargos F...
Dsn14128  Institui Grupo de Trabalho Interministerial para Acompanhamento de...
```

Amostra real de `decretos_html/Anteriores_a_1960/`:

```
D32550  (Vide Decreto nº 38.024, de 1955). Revogado pelo Decreto de 15.2.1991
D32629  Revogado pelo Decreto nº 57.096, de 1965. Aprova...
D32650  Revogado pelo Decreto de 15.2.1991. Autoriza o c...
D32700  Revogado pelo Decreto nº 11 de 1991. Dispõe sobre...
D32750  Revogado pelo Decreto nº 99.999, de 1991. Abre ao...
```

Nenhum advogado busca isso. Nenhuma IA se beneficia de tê-lo no índice. E cada um desses documentos:

- ocupa disco no site estático
- vira chunks no índice vetorial
- **degrada a busca**, porque compete por similaridade com o resultado certo

O último ponto é o que importa mais. Ruído no índice não é neutro — ele piora ativamente o recall.

> **Nota sobre "decretos do Império":** o corpus do Planalto começa na República. A pasta mais antiga é `Anteriores_a_1960`. O peso morto real não é imperial — são os decretos não numerados e os decretos orçamentários/revogados do século XX.

---

## Classificação

Cada documento recebe um `nivel` que decide seu destino:

| Nível | Descrição | Site | Índice vetorial | Banco |
|---|---|:---:|:---:|:---:|
| `A` | Norma vigente de conteúdo geral | ✅ | ✅ | ✅ |
| `B` | Norma revogada de conteúdo geral | ✅ | ❌ | ✅ |
| `C` | Ato de efeito concreto | ✅ | ❌ | ✅ (só metadado) |
| `D` | Stub / erro / vazio | ❌ | ❌ | ❌ |

Decisão importante: **nada é apagado do disco.** A triagem controla o que entra no índice, não o que existe. Reverter uma classificação errada tem que custar um reprocessamento, não um novo download de 3,2 GB.

---

## Sinais de classificação

Detectáveis por regra, todos observados na amostragem:

### Nível C — efeito concreto

| Padrão na ementa | Natureza |
|---|---|
| `Declara de utilidade pública, para fins de desapropriação` | ato individual |
| `Abre ao Ministério ... o crédito` | orçamentário |
| `Reabre, em favor de ...` | orçamentário |
| `Institui Grupo de Trabalho` | administrativo transitório |
| `Autoriza o funcionamento` / `Concede reconhecimento` | ato individual |
| `Declara de interesse social` | ato individual |
| `Homologa` / `Aprova o Regimento Interno de` | administrativo |
| `Transfere` / `Remaneja` (dotação, cargo) | administrativo |
| `Renova a concessão` / `Outorga concessão` (radiodifusão) | ato individual |

### Nível B — revogado

Marcação no cabeçalho do próprio HTML:

- `Revogado pelo Decreto nº X`
- `Revogado pela Lei nº X`
- `Revogada pelo(a) ...`
- `Sem eficácia` / `Prejudicado`
- Revogações em massa de 1991 (`Decreto de 15.2.1991`, `Decreto nº 11 de 1991`, `Decreto nº 99.999 de 1991`) — atingiram milhares de decretos antigos de uma vez

### Nível D — stub

- Arquivo com menos de 3 KB (26 identificados)
- Sem tag `<body>` ou corpo vazio após limpeza
- Página de erro do Planalto

---

## Tarefas

- [ ] **D1** — `pipeline/triagem/extrair_ementa.py`: HTML → `{arquivo, categoria, ano, numero, ementa, marcacoes_cabecalho}`. Rodar nos 68.132 e salvar em `triagem/inventario.jsonl`
- [ ] **D1** — Relatório de frequência: as 200 ementas-padrão mais comuns, com contagem. Isso mostra onde está a massa
- [ ] **D2** — `pipeline/triagem/classificar.py`: aplica as regras acima, gera `nivel` por documento
- [ ] **D2** — Amostragem estratificada: 300 documentos (30 por faixa de confiança), exportados para planilha com ementa + classificação sugerida
- [ ] **D3** — ⚖️ **VALIDAÇÃO HUMANA #1** — advogado revisa os 300 e corrige
- [ ] **D4** — Recalibrar regras com o retorno; medir precisão e recall da classificação contra os 300
- [ ] **D4** — Rodada final no corpus completo → `triagem/classificacao.jsonl`
- [ ] **D5** — Relatório final: quantos A/B/C/D, quanto de disco e de chunks cada nível representa
- [ ] **D5** — Lista de exceções: normas de nível C que devem ser promovidas a A por serem historicamente relevantes (raro, mas existe)

---

## Ponto de validação humana

**⚖️ VALIDAÇÃO #1 — D3, ~2 horas**

O advogado recebe uma planilha com 300 linhas:

| arquivo | categoria | ano | ementa (200 chars) | nível sugerido | **nível correto** | obs |
|---|---|---|---|---|---|---|

Preenche apenas a coluna `nível correto` quando discordar.

**A pergunta que ele está respondendo:** *"Um advogado pesquisando algo alguma vez precisaria deste documento?"*

Casos de borda que precisam de julgamento humano e não de regra:

- Decreto que cria órgão ainda existente → é C pela forma, mas é A pelo efeito
- Decreto orçamentário que instituiu programa permanente → mesma coisa
- Norma revogada mas de aplicação residual (ato jurídico perfeito, direito adquirido) → B, e precisa continuar no site

Esses casos são a razão de existir a validação. A regra pega 90%; o advogado define os 10% que valem dinheiro.

---

## Critério de conclusão

- [ ] `triagem/classificacao.jsonl` cobre 68.132 documentos
- [ ] Precisão ≥ 95% contra a amostra validada
- [ ] Relatório quantificando redução do índice
- [ ] Nenhum arquivo apagado do disco

---

## Estimativa de impacto

Hipótese a confirmar em D5, com base na amostragem:

| Nível | Estimativa | Efeito |
|---|---|---|
| C — efeito concreto | 20–35% dos documentos | sai do índice vetorial |
| B — revogado | 15–25% | sai do índice, permanece consultável |
| A — útil e vigente | 40–60% | entra no índice |

Se confirmado, o índice vetorial encolhe pela metade ou mais. Isso reduz custo de indexação, tamanho do índice, RAM da VPS — e, o que mais importa, **aumenta a precisão da busca**.

---

## Riscos

| Risco | Mitigação |
|---|---|
| Classificar como C algo que um advogado precisa | Nada é apagado; reclassificar custa um reprocessamento |
| Ementa ausente ou malformada em documentos antigos | Cai em `indefinido`, entra como A por segurança |
| Regra boa para 2015 e ruim para 1953 | Amostra estratificada por década, não uniforme |
