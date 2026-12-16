#!/bin/bash
# Roda um script de pipeline/relevancia/h2/ no container do jur no h2, via debian, com nice.
# Uso: rodar.sh <script.js> [VAR=valor ...] > saida.jsonl.gz
# Precisa de H2_SSH (usuário@host do h2) e H2_CHAVE (chave ssh na debian), fora do repositório.
set -euo pipefail
: "${H2_SSH:?defina H2_SSH=usuario@host do h2}"
: "${H2_CHAVE:?defina H2_CHAVE=caminho da chave ssh na debian}"
S="$1"; shift
B64=$(base64 < "$S" | tr -d '\n')
ENVS=""; for kv in "$@"; do ENVS="$ENVS -e $kv"; done
ssh -o BatchMode=yes debian "ssh -o BatchMode=yes -o IdentitiesOnly=yes -i $H2_CHAVE $H2_SSH \
  \"docker exec $ENVS jur-jur-1 nice -n 19 node --no-warnings -e \\\"eval(Buffer.from('$B64','base64').toString())\\\"\""
