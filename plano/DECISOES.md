# Registro de Decisões

Decisões arquiteturais e o porquê. Formato: contexto → decisão → consequência.
Novas decisões vão no fim, com data.

---

## D-01 — Nada é apagado do disco

**Contexto:** a triagem da Fase 00 classifica grande parte do corpus como ato de efeito concreto ou norma revogada.

**Decisão:** a triagem controla o que entra no índice, nunca o que existe em disco. Nível D não gera página; nenhum nível apaga arquivo.

**Consequência:** reverter uma classificação errada custa um reprocessamento, não um novo download de 3,2 GB. Custo: ~3,2 GB de disco permanentemente ocupados. Barato.

---

## D-02 — Versionar artigo, não guardar só o texto vigente

**Contexto:** o HTML do Planalto traz o histórico legislativo inline, com o texto antigo dentro de `<strike>`. Existe versão compilada só com o vigente, mas o sufixo da URL é inconsistente e ela descarta o histórico.

**Decisão:** parsear a versão base e modelar `artigo_versao` com data de início, data de fim e lei alteradora.

**Consequência:** parser mais complexo (o item mais caro do projeto). Em troca: `historico_artigo` no MCP responde "qual era a redação em 2014?", que nenhuma IA responde hoje com confiança. Descartar o `<strike>` seria irreversível sem reparsear 3,2 GB.

---

## D-03 — Camada de entrega antes da camada de descoberta

**Contexto:** a spec original ia do parser direto para embeddings.

**Decisão:** inserir a Fase 05 (artefatos estáticos por artigo) antes da Fase 08 (embeddings).

**Consequência:** adia embeddings em ~1 semana. Em troca, entrega o ganho de ~1250× em eficiência de tokens sem depender de nenhum vetor. Embedding serve para *descoberta*; para *entrega* o que resolve é estrutura e endereçamento.

---

## D-04 — Sem LLM no caminho de serving

**Contexto:** o objetivo é o melhor consumo por IA com o menor custo marginal.

**Decisão:** a API devolve trechos, não respostas geradas. Quem consome paga a própria geração.

**Consequência:** custo marginal por consulta cai a essencialmente CPU. O produto escala sem receita por consulta. Perde-se a possibilidade de oferecer "resposta pronta" — que é justamente o que os concorrentes cobram caro para fazer e o que os consumidores já sabem fazer sozinhos.

---

## D-05 — Busca híbrida, não puramente vetorial

**Contexto:** advogado busca "Art. 927" e "Lei 8.245" o tempo todo. Embedding denso erra sistematicamente em busca lexical exata.

**Decisão:** vetorial + BM25, fundidos por RRF, com reranking por sinais jurídicos (vigência, hierarquia, especificidade).

**Consequência:** mais complexidade na Fase 09. O gabarito da Fase 08 inclui ~40 queries lexicais especificamente para medir se o ganho justifica.

---

## D-06 — Três mecanismos de ligação, visualmente distintos

**Contexto:** relação tipada (~99% de confiança), citação (~90%) e correlação semântica (variável) têm confiabilidades muito diferentes.

**Decisão:** `referencia` carrega `mecanismo` e `confianca`. A interface separa referência oficial de sugestão de IA, sempre.

**Consequência:** se um advogado vir sugestão de IA misturada a citação oficial, perde a confiança no produto inteiro na primeira sugestão errada. A separação não é estética; é o que preserva a credibilidade.

---

## D-07 — Tabela de referências genérica desde o início

**Contexto:** jurisprudência está fora do escopo da v1, mas súmulas são candidato natural à v2.

**Decisão:** `origem_tipo` e `destino_tipo` como texto livre, não enum, aceitando `lei | artigo | sumula | acordao`.

**Consequência:** súmulas e acórdãos conectam sem migração de esquema. Custo agora: zero.

---

## D-08 — Curadoria humana para legislação espalhada

**Contexto:** Código Penal, Lei de Drogas, Maria da Penha, Crimes Hediondos etc. em grande parte não se citam. Nenhum mecanismo automático os agrupa de forma confiável.

**Decisão:** taxonomia de áreas e microssistemas definida por advogado (Fase 06), armazenada em YAML versionado.

**Consequência:** ~4 h de trabalho de especialista. É o item mais difícil de replicar por um concorrente, porque exige conhecimento jurídico e não engenharia.

---

## D-09 — CX42, não CX22

**Contexto:** a spec original previa Hetzner CX22 (2 vCPU, 4 GB, 40 GB).

**Decisão:** CX42 (8 vCPU, 16 GB, 160 GB), ~€16/mês.

**Consequência:** o índice vetorial precisa caber em RAM. Com 4 GB não cabe índice + PostgreSQL + FastAPI + nginx. €9 a mais por mês evita uma migração no meio da Fase 08.

---

## D-10 — Escolha do modelo de embedding por medição

**Contexto:** `voyage-law-2` é treinado em corpus jurídico, mas predominantemente common law anglo-americano. Direito civil brasileiro em português é outro universo lexical.

**Decisão:** bake-off de 4 candidatos contra gabarito de 200 queries reais. Desempate por independência de API quando a diferença for < 3 pontos de recall.

**Consequência:** custa ~$60 e 3 dias. Evita escolher modelo pelo nome. Indexar o corpus inteiro custa ~$15–20, então trocar de modelo depois também é barato — a decisão não é irreversível.

---

## D-11 — MCP antes do frontend

**Contexto:** a spec original terminava no frontend SvelteKit.

**Decisão:** servidor MCP na Fase 09, frontend na Fase 10.

**Consequência:** o MCP é o diferencial competitivo e entrega mais valor por esforço. Frontend é vitrine.

---

## D-12 — Grafo D3.js fora da v1

**Contexto:** previsto na spec original como Fase 5.

**Decisão:** adiado. Referências em lista, agrupadas por origem.

**Consequência:** grafo interativo demonstra bem e é pouco usado no trabalho real. Volta quando o advogado pedir na Validação #8.

---

## D-13 — Obra doutrinária como ferramenta do especialista, não fonte de dados

**Contexto:** códigos comentados trazem exatamente as remissões que a Fase 04 tenta extrair.

**Decisão:** o advogado consulta as obras ao validar (#3, #4, #5); nada de texto ou tabela de remissões é ingerido no corpus.

**Consequência:** acelera a curadoria sem risco autoral. Fato jurídico não é protegido; expressão e compilação são. Detalhes em [FONTES-EXTERNAS.md](FONTES-EXTERNAS.md).

---

## D-14 — Triagem por uso nos tribunais, não por vigência

**Contexto:** a triagem da Fase 00 por vigência e idade emperrou. Revogação não diz relevância: CPC/73, CC/1916 e Lei 8.666/93 são revogados e estão no núcleo do que o STJ aplica.

**Decisão:** a prioridade de cada norma, artigo e dispositivo é o número de processos distintos que o citam em acórdão ou sentença desde 2022. Decisões monocráticas ficam fora. O histórico antigo fica para depois. Detalhes em [FASE-00b-relevancia-por-citacao.md](FASE-00b-relevancia-por-citacao.md).

**Consequência:** 96 normas federais cobrem 95% das citações, e cerca de 5% dos arquivos do Planalto são citados. Nada é apagado (D-01); a faixa (núcleo, citada, rara, não citada) ordena parser, embedding e curadoria.

---

## D-15 — URN do LexML como chave de norma e id LexML como chave de dispositivo

**Contexto:** cada fonte escreve a norma de um jeito (STJ: `LEG:FED LEI:013105 ANO:2015`; texto: "Lei 13.105/15"; Planalto: `L13105.htm`).

**Decisão:** toda citação é resolvida para URN do LexML (via lista do Senado) e id de dispositivo do LexML (`art121_par2_inc4`). É o mesmo padrão da API normas.leg.br.

**Consequência:** cruza tribunal, corpus e normas.leg.br sem tabela própria. Normas sem URN resolvida ficam marcadas e fora do ranking federal.

---

## D-16 — STJ como base; TJs só por amostra do DJEN

**Contexto:** o STJ tem tudo estruturado no jur_crawler. Os TJs exigiriam crawler ou API paga.

**Decisão:** ranking pelo STJ (espelho + íntegra pelo extrator), validado com amostra aleatória do DJEN em 56 tribunais. Sem API paga de TJ.

**Consequência:** a amostra acrescentou ao núcleo cerca de 15 normas que o STJ não vê, como Juizados (9.099/95), EPD, LOAS, custas da Justiça Federal e EC 103, e não mudou o resto. Na Justiça do Trabalho, a CLT lidera, e as demais normas já estavam entre as citadas.
