"""Locks and unlocks files with the key in WORLD_KEY: gzip, then AES-256-GCM.

python seal.py lock FILE OUT      python seal.py unlock FILE OUT
"""
import base64
import gzip
import os
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

key = AESGCM(base64.urlsafe_b64decode(os.environ["WORLD_KEY"] + "="))
what, source, target = sys.argv[1:]
data = open(source, "rb").read()
if what == "lock":
    nonce = os.urandom(12)
    data = nonce + key.encrypt(nonce, gzip.compress(data, 9), None)
else:
    data = gzip.decompress(key.decrypt(data[:12], data[12:], None))
open(target, "wb").write(data)
