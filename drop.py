"""A one-way letterbox. Anyone can lock a deals list with the public half in inbox.pub; only WORLD_KEY can open it.

python drop.py lock FILE OUT      python drop.py open FILE OUT
"""
import base64
import gzip
import os
import sys

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

RAW = dict(encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)
stretch = lambda secret, info: HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=info).derive(secret)
mine = lambda: X25519PrivateKey.from_private_bytes(stretch(base64.urlsafe_b64decode(os.environ["WORLD_KEY"] + "="), b"world-live inbox"))

if __name__ == "__main__":
    what, source, target = sys.argv[1:]
    if what == "public":
        data = base64.b64encode(mine().public_key().public_bytes(**RAW))
    elif what == "lock":
        there = X25519PublicKey.from_public_bytes(base64.b64decode(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "inbox.pub")).read()))
        once = X25519PrivateKey.generate()
        front = once.public_key().public_bytes(**RAW)
        nonce = os.urandom(12)
        data = front + nonce + AESGCM(stretch(once.exchange(there), b"deals" + front)).encrypt(nonce, gzip.compress(open(source, "rb").read(), 9), None)
    else:
        box = open(source, "rb").read()
        secret = mine().exchange(X25519PublicKey.from_public_bytes(box[:32]))
        data = gzip.decompress(AESGCM(stretch(secret, b"deals" + box[:32])).decrypt(box[32:44], box[44:], None))
    open(target, "wb").write(data)
