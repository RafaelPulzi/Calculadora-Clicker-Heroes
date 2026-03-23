import base64
import zlib
import json

def decode_save(save_path):
    with open(save_path, "r") as f:
        encoded = f.read().strip()

    # Se o save começa com o prefixo do jogo, nós ignoramos os primeiros 32 caracteres
    if encoded.startswith("7e8bb5a89f2842ac4af01b3b7e228592"):
        encoded = encoded[32:]

    compressed = base64.b64decode(encoded)
    decompressed = zlib.decompress(compressed, -15)

    return json.loads(decompressed.decode("utf-8"))