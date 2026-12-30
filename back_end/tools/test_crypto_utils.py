import pytest


def test_encrypt_decrypt_roundtrip():
    from back_end.tools.crypto_utils import encrypt, decrypt

    key = "my-key-123"
    plain = "hello world"
    enc = encrypt(plain, key=key)
    assert isinstance(enc, str)
    dec = decrypt(enc, key=key)
    assert dec == plain


def test_add_to_16_padding():
    from back_end.tools.crypto_utils import add_to_16

    b = add_to_16("abc")
    assert isinstance(b, (bytes, bytearray))
    assert len(b) % 16 == 0

