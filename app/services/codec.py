# -*- coding: utf-8 -*-
"""Decodificação e codificação do save do Clicker Heroes.

Formato: ``[prefixo de 32 chars] + base64(raw_deflate(json_utf8))``
"""
import base64
import json
import logging
import zlib

logger = logging.getLogger(__name__)

MAGIC_PREFIX = "7e8bb5a89f2842ac4af01b3b7e228592"

#: Saves antigos (versão Flash) usavam o esquema "anti-cheat" com
#: caracteres intercalados e hash MD5 no final.
LEGACY_SEPARATOR = "Fe12NAfA3R6z4k0z"
LEGACY_SALT = "af0ik392jrmt0nsfdghy0"


class SaveDecodeError(ValueError):
    """Erro ao decodificar um save."""


def _strip_prefix(encoded: str) -> str:
    encoded = encoded.strip().replace("\n", "").replace("\r", "")
    if encoded.startswith(MAGIC_PREFIX):
        encoded = encoded[len(MAGIC_PREFIX):]
    return encoded


def _decode_legacy(encoded: str) -> dict:
    """Decodifica o formato antigo (Flash/web), usado por saves exportados
    de versões anteriores do jogo."""
    body, _, _hash = encoded.partition(LEGACY_SEPARATOR)
    if not _hash:
        raise SaveDecodeError("Formato legado inválido (separador não encontrado).")
    # Remove cada segundo caractere a partir do índice 1.
    sanitized = body[0::2]
    try:
        raw = base64.b64decode(sanitized + "=" * (-len(sanitized) % 4))
        return json.loads(raw.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise SaveDecodeError(f"Falha ao ler save legado: {exc}") from exc


def decode_save_string(encoded: str) -> dict:
    """Decodifica uma string de save para ``dict``."""
    if not encoded or not encoded.strip():
        raise SaveDecodeError("Save vazio.")

    if LEGACY_SEPARATOR in encoded:
        return _decode_legacy(encoded.strip())

    payload = _strip_prefix(encoded)

    try:
        compressed = base64.b64decode(payload + "=" * (-len(payload) % 4))
    except Exception as exc:  # noqa: BLE001
        raise SaveDecodeError(f"Base64 inválido: {exc}") from exc

    try:
        decompressed = zlib.decompress(compressed, -15)
    except zlib.error:
        try:  # alguns saves vêm com cabeçalho zlib completo
            decompressed = zlib.decompress(compressed)
        except zlib.error as exc:
            raise SaveDecodeError(f"Falha na descompressão: {exc}") from exc

    try:
        return json.loads(decompressed.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise SaveDecodeError(f"JSON inválido: {exc}") from exc


def decode_save(save_path: str) -> dict:
    """Decodifica um arquivo de save."""
    with open(save_path, "r", encoding="utf-8", errors="ignore") as fh:
        data = decode_save_string(fh.read())
    logger.info("Save decodificado: %s", save_path)
    return data


def encode_save(data: dict) -> str:
    """Codifica um ``dict`` de volta para o formato do jogo."""
    json_string = json.dumps(data, separators=(",", ":"), ensure_ascii=False)

    compressor = zlib.compressobj(level=9, method=zlib.DEFLATED, wbits=-15)
    compressed = compressor.compress(json_string.encode("utf-8"))
    compressed += compressor.flush()

    encoded = MAGIC_PREFIX + base64.b64encode(compressed).decode("utf-8")
    logger.info("Save codificado (%d caracteres)", len(encoded))
    return encoded


def round_trip_ok(data: dict) -> bool:
    """Confere se ``encode → decode`` devolve exatamente os mesmos dados."""
    try:
        return decode_save_string(encode_save(data)) == data
    except SaveDecodeError:
        return False
