#!/bin/zsh
set -eu
cd -- "${0:A:h}"
exec python3 scripts/connect_wakatime.py --open-page
