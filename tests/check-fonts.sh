#!/bin/bash
# Check that fontconfig sees exactly the four MesloLGS NF faces of this package.
set -euo pipefail

dir=/usr/share/fonts/ttf-meslo-nerd-font-powerlevel10k
expected=$'MesloLGS NF|Bold\nMesloLGS NF|Bold Italic\nMesloLGS NF|Italic\nMesloLGS NF|Regular'

fc-list --format '%{family}|%{style}|%{file}\n' | grep -F "|$dir/" | sort
actual=$(fc-list --format '%{family}|%{style}|%{file}\n' | grep -F "|$dir/" | cut -d'|' -f1,2 | sort)

if [ "$actual" != "$expected" ]; then
    echo "error: expected the four MesloLGS NF faces in $dir" >&2
    exit 1
fi
echo "ok: fc-list shows the four MesloLGS NF faces"
