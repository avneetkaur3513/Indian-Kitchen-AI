#!/bin/zsh
cd -- "${0:A:h}" || exit 1
python3 run_app.py
printf '\nPress Enter to close...'
read -r
