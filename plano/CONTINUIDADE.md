# Continuidade — onde o projeto parou

Atualizado em 2026-12-17. Leia isto antes de retomar o planaltoIA.

## Estado

- **Fase 00b, relevância por citação: feita** (ver [FASE-00b-relevancia-por-citacao.md](FASE-00b-relevancia-por-citacao.md)).
  - Base: o STJ de 2022 em diante (647 mil acórdãos e 52 mil espelhos, 4,6 milhões de citações) e uma amostra do DJEN (11,4 mil decisões, 56 tribunais).
  - Resultado: `triagem/relevancia_*.jsonl`. Cada arquivo do inventário ganhou uma faixa: `nucleo`, `citada`, `rara` ou `nao_citada`.
  - Cerca de 3.850 arquivos são citados pelo menos uma vez, 121 deles no núcleo. Uns 64 mil nunca aparecem nas decisões.
- **Lacunas:** 232 normas citadas não estavam no corpus, porque os índices do Planalto não as listam.
  - 195 foram baixadas (92 do Planalto e 103 da Câmara) e mescladas ao corpus, aos JSONs de `downloads/` e à triagem: 68.456 registros.
  - Ficam 41 de peso baixo, em `triagem/relevancia_lacunas.jsonl`.
- **Fase 00, validação humana #1:** continua pendente. Com a relevância, a amostra para o advogado pode sair só das faixas `nucleo` e `citada`.

## Onde estão os dados

| O quê | Onde |
|---|---|
| Código, plano, triagem, JSONs de mapeamento | git (`brpl20/planaltoIA`, público) |
| HTMLs das 195 lacunas | git, em `downloads/<categoria>_html/` (adicionados com `git add -f`; o resto da pasta segue fora do git) |
| Corpus HTML completo (~68 mil arquivos, ~3 GB) | **não localizado**: não está no macMini nem na debian. Achar a máquina onde o `download_all.go` rodou, ou baixar de novo com o scraper |
| Bancos da relevância (`dados/relevancia/`, 2,5 GB: SQLite, textos do STJ, cache do Senado) | macMini e cópia na debian, em `~/dados/planaltoIA/dados/relevancia/` |
| Índice do STJ (fonte) | h2, container do jur_crawler. Só leitura, com nice. `h2/rodar.sh` exige `H2_SSH` e `H2_CHAVE` no ambiente |

## Cuidados

- **Não rode `pipeline/triagem/extrair_ementa.py` numa máquina sem o corpus completo.** Ele reescreve `triagem/inventario.jsonl` só com os arquivos que encontrar. Para acrescentar normas, use `pipeline/relevancia/mesclar_lacunas.py`, que só faz append.
- **Planalto:** use o User-Agent completo de Chrome e HTTP/1.1. Com UA curto, o servidor aceita a conexão e não responde; parece bloqueio de IP, mas não é.
- **normas.leg.br:** o `api/binario` devolve 404. O texto alternativo vem da Câmara (legin), achada pela página da URN no LexML.
- **O repositório é público:** IP, host e caminho de chave não entram no git.

## Próximos passos

1. **Achar ou refazer o corpus HTML completo** e copiar para lá os 195 HTMLs das lacunas, que já estão no git. Sem o corpus, a Fase 02 só roda sobre o que estiver em disco.
2. **Validação #1 (Fase 00):** gerar a amostra a partir das faixas `nucleo` e `citada` e passar para revisão do advogado.
3. **Fase 02, parser:** começar pelas 121 normas do núcleo e depois as `citada`. Os arquivos `_camara.html` (`fonte: camara` no inventário) não têm o tachado de texto revogado do Planalto e precisam de tratamento próprio.
4. **Índice por dispositivo:** `triagem/relevancia_artigos.jsonl` já traz a contagem por artigo e dispositivo, com id no padrão do LexML. Pode ordenar o que o parser e os embeddings priorizam (Fases 02 e 08).
5. **Atualização periódica (Fase 11):** refazer a carga do STJ e a amostra do DJEN a cada trimestre (`FASE-00b`, seção "Como refazer").
6. Opcional: resolver à mão as 41 lacunas restantes (números citados errado, Império, decretos legislativos).
