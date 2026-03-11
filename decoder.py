import base64
import zlib
import json

def decode_save(file_path):

    with open(file_path, "r") as f:
        save = f.read().strip()

    # remover MD5
    data = save[32:]

    # base64
    compressed = base64.b64decode(data)

    # RAW DEFLATE
    decompressed = zlib.decompress(compressed, -15)

    # JSON
    json_data = json.loads(decompressed.decode())

    return json_data