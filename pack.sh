#!/bin/bash
# Locks the current dashboard code into code.bin. Needs WORLD_KEY.
set -e
cd "$(dirname "$0")"
tar -C .. --exclude=__pycache__ --exclude=config.json --exclude='*.db*' -cf /tmp/code.tar world-dashboard
python3 seal.py lock /tmp/code.tar code.bin && rm /tmp/code.tar
