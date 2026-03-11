import base64
import zlib
import json

with open("clickerHeroSave_2026_03_11_010820am.txt","r") as f:
    save = f.read().strip()

# remover hash MD5
data = save[32:]

# Base64 decode
compressed = base64.b64decode(data)

# RAW DEFLATE (Clicker Heroes usa wbits=-15)
decompressed = zlib.decompress(compressed, -15)

# converter para JSON
json_data = json.loads(decompressed.decode())

# salvar arquivo
with open("clickerHeroesSave.json","w") as f:
    json.dump(json_data, f, indent=4)

print("Save convertido com sucesso!")