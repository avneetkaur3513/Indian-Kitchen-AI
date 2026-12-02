#!/bin/zsh
cd -- "${0:A:h}" || exit 1
python3 setup_local_ai.py
printf '\nPress Enter to close...'
read -r
