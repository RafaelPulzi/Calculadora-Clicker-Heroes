import pytest

from app.services.codec import (
    MAGIC_PREFIX,
    SaveDecodeError,
    decode_save_string,
    encode_save,
    round_trip_ok,
)


def test_encode_adds_magic_prefix():
    assert encode_save({"a": 1}).startswith(MAGIC_PREFIX)


@pytest.mark.parametrize("payload", [
    {"gold": "1e200"},
    {"heroSouls": "0", "nested": {"list": [1, 2, 3]}},
    {"acentos": "transcensão"},
])
def test_round_trip(payload):
    assert decode_save_string(encode_save(payload)) == payload
    assert round_trip_ok(payload)


def test_decode_accepts_save_without_prefix():
    encoded = encode_save({"x": 1})[len(MAGIC_PREFIX):]
    assert decode_save_string(encoded) == {"x": 1}


@pytest.mark.parametrize("bad", ["", "   ", "não é base64 válido!!!"])
def test_decode_rejects_garbage(bad):
    with pytest.raises(SaveDecodeError):
        decode_save_string(bad)
