#!/usr/bin/env python3
"""Mostra il nome con cui un file compare dentro bbs.mself.

Esempio: python nome_hash.py event/en/cd/cd_101.exa
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import hash_nome

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
for n in sys.argv[1:]:
    print(hash_nome(n), n)
