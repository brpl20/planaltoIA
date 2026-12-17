# Changelog

Formato: [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões em [SemVer](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Added

- `plano/CONTINUIDADE.md`: estado do projeto, onde estão os dados e próximos passos.
- HTMLs das 195 normas baixadas como lacunas versionados em `downloads/<categoria>_html/`.
- `pipeline/relevancia/`: relevância de normas e dispositivos pela citação nos tribunais (2022 em diante).
  - `stj_refs.py`: parser do campo de referências legislativas dos espelhos de acórdãos do STJ, com
    dispositivo no padrão de id do LexML (`art121_par2_inc4`, `art1022_par1u`, `art216-1`).
  - `extrator.py`: extrator de citações em texto livre ("art. 121, § 2º, IV, do CP", "arts. 421 e 422 do CC",
    "art. 41 da Lei 11.343/06"), validado contra o espelho do STJ (`avaliar_extrator.py`).
  - `urn.py`: resolve tipo, número e ano em URN do LexML pela lista de legislação do Senado.
  - `carregar_stj.py`, `carregar_texto.py`, `djen_amostra.py`: carga dos espelhos e das íntegras do STJ
    (índice do jur_crawler no h2, só leitura) e amostra aleatória do DJEN por tribunal.
  - `baixar_lacunas.py`: baixa as normas citadas que os índices do Planalto não listam (DL 1 a 292, decretos
    antigos). Vêm do Planalto, por URL adivinhada, ou da Câmara (legin), achada pelo LexML.
  - `mesclar_lacunas.py`: move essas normas para a pasta da categoria e faz append nos JSONs de `downloads/` e em
    `triagem/inventario.jsonl` e `classificacao.jsonl`.
  - `relatorio.py`: grava `triagem/relevancia_{normas,artigos,inventario,lacunas}.jsonl`.
- `plano/FASE-00b-relevancia-por-citacao.md` e decisões D-14 a D-16: triagem por citação nos tribunais, URN do
  LexML como chave, STJ como base e DJEN como amostra.
- `triagem/relevancia_*.jsonl`: ranking de normas e artigos, faixa de cada arquivo do inventário e lacunas do corpus.
- `CHANGELOG.md`.

### Changed

- `downloads/decretos.json`, `decretos_leis.json`, `leis_ordinarias.json` e o novo `decretos_legislativos.json`:
  195 normas citadas nos tribunais que estavam fora do corpus, com origem em `downloads/lacunas.json`.
- `triagem/inventario.jsonl`, `classificacao.jsonl` e `cockpit/dados.js`: 174 registros novos (os outros 21 já
  estavam lá e só não casavam com a citação).
- `relatorio.py`: casa arquivo do inventário com a citação também pela URN, o que corrige o tipo errado no STJ
  (DEL 5943/2006 é o Decreto 5.943).

- `.gitignore`: `dados/relevancia/` (bancos, textos e caches) e `__pycache__/` fora do git.
