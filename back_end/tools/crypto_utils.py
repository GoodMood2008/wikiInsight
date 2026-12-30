from __future__ import annotations

import base64
from Crypto.Cipher import AES


def add_to_16(value: str) -> bytes:
    while len(value) % 16 != 0:
        value += "\0"
    return value.encode("utf-8")


def encrypt(text: str, key: str = "asdklfasdf") -> str:
    aes = AES.new(add_to_16(key), AES.MODE_ECB)
    encrypt_aes = aes.encrypt(add_to_16(text))
    return str(base64.encodebytes(encrypt_aes), encoding="utf-8")


def decrypt(text: str, key: str = "asdklfasdf") -> str:
    aes = AES.new(add_to_16(key), AES.MODE_ECB)
    base64_decrypted = base64.decodebytes(text.encode("utf-8"))
    return str(aes.decrypt(base64_decrypted), encoding="utf-8").replace("\0", "")

