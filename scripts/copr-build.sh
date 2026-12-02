#!/bin/bash
# Submit a COPR build of this repository at a given git ref (SCM source, make_srpm method).
# Creates the COPR project if it is missing and keeps its chroots at all current Fedora
# releases plus rawhide, for x86_64 and aarch64.
#
# Usage: scripts/copr-build.sh <git-ref> [<clone-url>]
# Needs copr-cli with a valid ~/.config/copr.
set -euo pipefail

project=ttf-meslo-nerd-font-powerlevel10k
ref=${1:?usage: $0 <git-ref> [<clone-url>]}
clone_url=${2:-https://github.com/mschabhuettl/$project.git}
owner=$(copr-cli whoami)

mapfile -t chroots < <(copr-cli list-chroots | grep -E '^fedora-([0-9]+|rawhide)-(x86_64|aarch64)$' | sort -V)
if [ "${#chroots[@]}" -eq 0 ]; then
    echo "error: no Fedora chroots found" >&2
    exit 1
fi
chroot_args=()
for c in "${chroots[@]}"; do chroot_args+=(--chroot "$c"); done
echo "chroots: ${chroots[*]}"

description="MesloLGS NF (Regular, Bold, Italic, Bold Italic), the Meslo Nerd Font patched for Powerlevel10k, packaged for Fedora, with the same name as the AUR package. Source: ${clone_url%.git}"
instructions="sudo dnf copr enable $owner/$project && sudo dnf install $project"

if curl -fsS -o /dev/null "https://copr.fedorainfracloud.org/api_3/project?ownername=$owner&projectname=$project"; then
    copr-cli modify "${chroot_args[@]}" --description "$description" --instructions "$instructions" "$project"
else
    copr-cli create "${chroot_args[@]}" --description "$description" --instructions "$instructions" "$project"
fi

copr-cli buildscm --clone-url "$clone_url" --commit "$ref" --method make_srpm "$project"
