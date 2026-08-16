#!/bin/bash
# Sobe o servidor local do cockpit (charset correto por arquivo) e abre
# o navegador. Necessário só para o comparador; o resto funciona via file://.
cd "$(dirname "$0")" || exit 1
PORTA=8742
URL="http://localhost:$PORTA/triagem/cockpit/index.html"
( sleep 1; open "$URL" 2>/dev/null || xdg-open "$URL" 2>/dev/null ) &
exec python3 servidor.py "$PORTA"
