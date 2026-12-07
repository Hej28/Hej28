#!/bin/zsh
set -eu
cd -- "${0:A:h}"
url='http://127.0.0.1:8741'
if [[ "$(curl --noproxy '*' -fsS --max-time 2 "$url/health" 2>/dev/null)" == 'hej28-workshop-v1' ]]; then
  open "$url/"
else
  python3 scripts/serve_workshop.py --open
fi
