#!/bin/bash
set -eu
export WINEPREFIX=/var/local/misha-ct5/prefix WINEARCH=win64 WINEDEBUG=-all
export LC_ALL=C.UTF-8 LANG=C.UTF-8 LANGUAGE=en_US
ctdir=/var/local/misha-ct5/CT2
args=()
if [[ $# -gt 0 ]]; then
  f=$(realpath "$1")
  args+=("$(winepath -w "$f")")
fi
cd "$ctdir"
exec wine CrypWin.exe "${args[@]}"

