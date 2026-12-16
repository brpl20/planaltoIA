# Fase 00b — Relevância por citação nos tribunais

**Feita em:** 2026-12-16 (D-14 a D-16)
**Código:** [`pipeline/relevancia/`](../pipeline/relevancia/)
**Saídas:** `triagem/relevancia_{normas,artigos,inventario,lacunas}.jsonl`

---

## Por que

A triagem da Fase 00 separava por vigência e idade (níveis A/B/C/D). Isso não diz o que importa: uma lei revogada pode ser aplicada todo dia, porque rege fatos anteriores à revogação. O CPC/73, o CC/1916 e a Lei 8.666/93 estão no nível B e no núcleo do uso.

A pergunta passou a ser **o que os tribunais citam desde 2022**. O peso de cada norma, artigo ou dispositivo é o número de **processos distintos** que o citam em acórdão ou sentença. Decisão monocrática fica fora.

## Fontes

| Fonte | O que entra | Volume |
|---|---|---:|
| STJ, espelho de acórdãos | Campo de referências legislativas, já estruturado pelo tribunal | 52.129 acórdãos |
| STJ, íntegra de acórdãos (jur_crawler no h2, só leitura) | Texto completo, lido pelo extrator | 646.782 acórdãos, 524 mil processos |
| DJEN, amostra | 6 dias úteis sorteados de 2022 a 2026, página 1 e mais uma página aleatória por tribunal; só sentenças e acórdãos | 11.450 decisões em 56 tribunais (6 páginas falharam) |

A amostra do DJEN é uma sonda, não um censo. A Justiça do Trabalho entrou com 3.377 decisões, quase todas dos TRTs; o TST quase não publica texto de decisão no DJEN.

## Como se marca

- **Norma:** URN do LexML (`urn:lex:br:federal:lei:2015-03-16;13105`). Tipo, número e ano são resolvidos pela lista de legislação do Senado.
- **Dispositivo:** id do LexML (`art121_par2_inc4`, `art1022_par1u`, `art216-1` para 216-A). Também é guardado o artigo (`art121`), para agregar.
- **Extrator de texto** (`extrator.py`): pega "art. 121 do CP", "Artigo 121 do Código Penal", "CP, art. 121", "arts. 421 e 422 do CC", "art. 41 da Lei 11.343/06", "§ 2º, IV", "c/c" e listas. Lei estadual e municipal vira `LOC` e não entra no ranking federal.

### Validação do extrator contra o espelho do STJ

Medido em 1.322 acórdãos sorteados, comparando o texto com as referências que o próprio STJ cadastrou.

| Métrica | Valor |
|---|---:|
| Recall por artigo | 88,5% |
| Recall por dispositivo | 81,9% |
| Precisão (40 "extras" conferidos à mão) | ~95% |

Cerca de 30% das faltas são artigos que o espelho cita e o texto não. O extrator acha em média 6 artigos por acórdão que o espelho não traz. Na amostra, esses extras são quase sempre citações reais.

## Resultado

**Concentração (só normas federais, todos os grupos):**

| Cobertura das citações | Normas |
|---:|---:|
| 80% | 8 |
| 90% | 33 |
| 95% | 96 |
| 99% | 551 |

Foram citadas 3.427 normas federais e 35.719 artigos. Os 10 primeiros, por processos distintos:

1. CPC/2015
2. Constituição
3. RISTJ
4. CPC/73
5. CPP
6. CC/2002
7. CP
8. Lei de Drogas
9. CDC
10. CTN

Entre os artigos, o topo é processual: CPC art. 1.022, CPC art. 932 e CF art. 105.

**Inventário do Planalto (68.456 arquivos, já com as 174 normas que faltavam) por faixa:**

| Faixa | Regra | A | B | C | D |
|---|---|---:|---:|---:|---:|
| núcleo | dentro dos 95% de cobertura | 112 | 9 | — | — |
| citada | citada em ≥ 2 processos | 2.066 | 336 | 36 | — |
| rara | citada em 1 processo | 1.036 | 203 | 55 | — |
| não citada | — | 29.855 | 14.292 | 20.373 | 19 |

Cerca de 3.850 arquivos (6%) aparecem em pelo menos uma decisão. Os outros 94% não apareceram em nenhuma desde 2022. Pela regra D-01, nada é apagado: a faixa decide prioridade de parser, embedding e curadoria.

**TJs e TRFs mudam pouco.** Nos TJs, o segundo lugar é a Lei dos Juizados (9.099/95), que não chega ao STJ, e depois o Estatuto da Pessoa com Deficiência, a EC 113 e a LOAS. Nos TRFs aparecem custas da Justiça Federal (Lei 9.289/96), a Lei 8.620/93, a EC 103 e a MP 2.180-35. Na Justiça do Trabalho, a CLT vem antes do CPC, seguida de custeio da Seguridade (8.212/91), Lei 8.177/91 (TR), Lei 7.713/88, FGTS e o Regulamento da Previdência. Todas já estão em "citada". Basta somá-las ao núcleo; não vale contratar API de TJ.

## Lacunas: normas citadas que não estavam no corpus

A primeira rodada achou 232 URNs federais citadas sem arquivo no inventário, 24 delas em 10 ou mais processos. O scraper Go não errou: os índices do Planalto não listam essas normas.

1. **Decretos-leis 1 a 292 (1965–1967):** a página do índice começa no DL 293. Entre os que faltavam:
   - DL 201/67, crimes de responsabilidade de prefeitos (873 processos);
   - DL 167/67, cédula rural;
   - DL 37/66, aduaneiro;
   - DL 70/66, execução hipotecária;
   - DL 73/66, seguros;
   - DL 200/67, administração federal;
   - DL 288/67, Zona Franca.
2. **Decretos anteriores a 1960:** o índice tem só 918. Faltavam, por exemplo:
   - Decreto 20.910/32, prescrição quinquenal contra a Fazenda (5.159 processos, 17º lugar geral);
   - Decreto 22.626/33, Lei de Usura.

`pipeline/relevancia/baixar_lacunas.py` resolveu 195 das 232:

| Origem | Normas | Arquivo |
|---|---:|---|
| Planalto, URL adivinhada pelos padrões do próprio site e conferida pelo número no cabeçalho | 92 | nome igual ao do Planalto |
| Câmara (legin, versão atualizada), achada pela página da URN no LexML | 103 | sufixo `_camara.html` |

`mesclar_lacunas.py` pôs os arquivos na pasta da categoria e acrescentou cada norma ao JSON da categoria, com a ementa "lacuna: fora do índice do Planalto". Também acrescentou os registros a `triagem/inventario.jsonl` e `classificacao.jsonl`.

Restam 41 lacunas (`triagem/relevancia_lacunas.jsonl`), nenhuma citada em mais de 6 processos. São em geral números citados errado, decretos legislativos ou normas do Império.

Os 404 de `downloads/erros_download.json` (Leis 9.656/98, 8.212/91, 8.213/91 e 6.015/73) não são lacuna: o corpus tem a versão consolidada de cada uma.

O texto da Câmara é a compilação atualizada, mas não traz o tachado do Planalto. Na Fase 02, o parser precisa tratar `fonte: camara` à parte.

## Limitações

- O STJ domina o total (99,5% das citações). O ranking geral é, na prática, o ranking do STJ. Por isso RISTJ e súmulas aparecem no topo; o relatório os mantém, mas não são legislação federal do corpus.
- `federais_nao_resolvidas_no_senado`: 2.064 chaves que o Senado não resolveu. São em geral números lidos errado no texto ou normas antigas fora da lista. O peso é baixo, mas inclui ruído.
- Ano errado na fonte ("Lei 8.112/91" escrito como "/90") é corrigido quando só existe uma norma com aquele tipo e número.
- A amostra do DJEN é pequena por tribunal (TJSP com 74 decisões). Serve para ver se os TJs mudam o quadro, não para ranquear dentro deles.

## Como refazer

```sh
cd pipeline/relevancia
python3 -m unittest test_extrator test_stj_refs
python3 carregar_stj.py                   # espelhos (dados/relevancia/stj_espelhos_2022.jsonl.gz)
h2/carregar_stj_texto.sh                  # íntegras, mês a mês; baixa uma vez para dados/relevancia/textos/stj/
python3 djen_amostra.py --tribunais TJAC,...  # amostra DJEN, com cache por página
python3 resolver_urns.py
python3 baixar_lacunas.py && python3 baixar_lacunas.py 1 --so-camara  # normas citadas fora do corpus
python3 mesclar_lacunas.py                # move para downloads/<categoria>_html e faz append no inventário
python3 relatorio.py
python3 avaliar_extrator.py               # recall contra o gabarito
```

Para re-extrair depois de mudar o extrator, apague as linhas `stj_integra` do banco e rode `carregar_texto.py` sobre os arquivos de `textos/stj/`, sem voltar ao h2.
