#!/bin/bash
# Acórdãos do STJ mês a mês: baixa do h2 uma vez (dados/relevancia/textos/stj/AAAA-MM.jsonl.gz) e
# roda o extrator. Reexecutável: mês já baixado não é baixado de novo; documento já carregado é pulado.
# Para reextrair tudo com um extrator novo: apague os documentos stj_integra do banco e rode de novo.
cd "$(dirname "$0")/.."
DIR=../../dados/relevancia/textos/stj; mkdir -p "$DIR"
for ano in 2022 2023 2024 2025 2026; do for mes in 01 02 03 04 05 06 07 08 09 10 11 12; do
  de="$ano-$mes-01"; ate=$(date -j -v+1m -f %Y-%m-%d "$de" +%Y-%m-%d 2>/dev/null || date -d "$de +1 month" +%F)
  arq="$DIR/$ano-$mes.jsonl.gz"
  if [ ! -s "$arq" ]; then
    h2/rodar.sh h2/exportar_acordaos.js DE=$de ATE=$ate > "$arq.tmp" && gzip -t "$arq.tmp" && mv "$arq.tmp" "$arq" || { echo "$de falhou"; continue; }
  fi
  printf "%s " "$de"; python3 carregar_texto.py stj_integra STJ "$arq" 2>/dev/null
done; done
