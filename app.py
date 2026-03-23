from flask import Flask, render_template, request, redirect
from decoder import decode_save
import os
import base64
import zlib
import shutil
import json
import pandas as pd
import matplotlib.pyplot as plt
import hashlib

app = Flask(__name__)

GAME_SAVE_FOLDER = r"C:\Users\Rafael\AppData\LocalLow\Playsaurus\Clicker Heroes\export"
LOCAL_SAVE_FOLDER = "game_saves"
DECODED_FOLDER = "decoded_saves"
EXPORTED_FOLDER = "exported_saves"

os.makedirs(LOCAL_SAVE_FOLDER, exist_ok=True)
os.makedirs("static/graphs", exist_ok=True)
os.makedirs(DECODED_FOLDER, exist_ok=True)
os.makedirs(EXPORTED_FOLDER, exist_ok=True)


# ---------------- IMPORT SAVES ----------------

def import_saves():

    for file in os.listdir(GAME_SAVE_FOLDER):

        if file.endswith(".txt"):

            src = os.path.join(GAME_SAVE_FOLDER, file)
            dst = os.path.join(LOCAL_SAVE_FOLDER, file)

            if not os.path.exists(dst):
                shutil.copy(src, dst)


# ---------------- GET LATEST SAVE ----------------

def get_latest_save():

    files = [
        f for f in os.listdir(LOCAL_SAVE_FOLDER)
        if f.endswith(".txt") and "edited" not in f
    ]

    if not files:
        return None

    files.sort()

    return os.path.join(LOCAL_SAVE_FOLDER, files[-1])


# ---------------- DECODE SAVE → JSON ----------------

def generate_json(save_path):

    try:

        data = decode_save(save_path)

    except Exception as e:

        print("Erro ao decodificar save:", e)
        return None

    json_path = os.path.join(DECODED_FOLDER, "latest_save.json")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    return json_path


# ---------------- LOAD JSON ----------------

def load_json():

    json_path = os.path.join(DECODED_FOLDER, "latest_save.json")

    if not os.path.exists(json_path):
        return None

    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------- PARSE DATA ----------------

def parse_data(data):

    heroes = []
    ancients = []
    outsiders = []

    # ---------------- HEROES ----------------

    hero_collection = data.get("heroCollection", {})
    heroes_raw = hero_collection.get("heroes", {})

    if isinstance(heroes_raw, dict):

        for hero_id, hero_data in heroes_raw.items():

            hero = {
                "id": hero_data.get("id", hero_id),
                "level": hero_data.get("level", 0),
                "epicLevel": hero_data.get("epicLevel", 0),
                "damageMultiplier": hero_data.get("damageMultiplier", 0),
                "upgradeDamageMultiplier": hero_data.get("upgradeDamageMultiplier", 0),
                "locked": hero_data.get("locked", False)
            }

            heroes.append(hero)

    # ---------------- ANCIENTS ----------------

    ancients_container = data.get("ancients", {})
    ancients_raw = ancients_container.get("ancients", {})

    if isinstance(ancients_raw, dict):

        for ancient_id, ancient_data in ancients_raw.items():

            ancient = {
                "id": ancient_data.get("id", ancient_id),
                "level": ancient_data.get("level", 0),
                "spentHeroSouls": ancient_data.get("spentHeroSouls", 0)
            }

            ancients.append(ancient)

    # ---------------- OUTSIDERS ----------------

    outsiders_container = data.get("outsiders", {})
    outsiders_raw = outsiders_container.get("outsiders", {})

    if isinstance(outsiders_raw, dict):

        for outsider_id, outsider_data in outsiders_raw.items():

            outsider = {
                "id": outsider_data.get("id", outsider_id),
                "level": outsider_data.get("level", 0),
                "spentAncientSouls": outsider_data.get("spentAncientSouls", 0)
            }

            outsiders.append(outsider)

    # ---------------- STATS ----------------

    stats = {
        "zone": data.get("highestFinishedZonePersist", 0),
        "heroSouls": data.get("heroSouls", 0),
        "ancientSouls": data.get("ancientSoulsTotal", 0),
        "gold": data.get("gold", 0),
        "dps": data.get("dps", 0)
    }

    return stats, heroes, ancients, outsiders


# ---------------- GENERATE GRAPHS ----------------

def generate_graphs(data):

    try:
        zone = float(data.get("highestFinishedZonePersist", 0))
    except:
        zone = 0

    try:
        heroSouls = float(data.get("heroSouls", 0))
    except:
        heroSouls = 0

    try:
        dps = float(data.get("dps", 0))
    except:
        dps = 0

    df = pd.DataFrame({
        "metric": ["zone", "heroSouls", "dps"],
        "value": [zone, heroSouls, dps]
    })

    plt.figure()
    plt.bar(df["metric"], df["value"])
    plt.title("Game Stats")
    plt.savefig("static/graphs/stats.png")
    plt.close()

# ---------------- ENCODE SAVE ----------------

def encode_save(data):
    # 1. JSON compacto
    json_string = json.dumps(data, separators=(",", ":"))
    
    # 2. RAW DEFLATE
    compressor = zlib.compressobj(level=9, method=zlib.DEFLATED, wbits=-15)
    compressed = compressor.compress(json_string.encode("utf-8"))
    compressed += compressor.flush()
    
    # 3. Base64
    encoded = base64.b64encode(compressed).decode("utf-8")
    
    # 4. Adiciona a "Magic String" do Unity no começo
    unity_magic_prefix = "7e8bb5a89f2842ac4af01b3b7e228592"
    
    return unity_magic_prefix + encoded

# ---------------- ROUTE ----------------



@app.route("/")
def index():

    import_saves()

    latest_save = get_latest_save()

    if latest_save:
        generate_json(latest_save)

    data = load_json()

    if not data:
        return "Nenhum save encontrado."

    stats, heroes, ancients, outsiders = parse_data(data)

    generate_graphs(data)

    return render_template(
        "index.html",
        stats=stats,
        heroes=heroes,
        ancients=ancients,
        outsiders=outsiders
    )


@app.route("/export_save", methods=["POST"])
def export_save():

    json_path = os.path.join(DECODED_FOLDER, "latest_save.json")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    encoded_save = encode_save(data)

    os.makedirs("exported_saves", exist_ok=True)

    save_path = os.path.join("exported_saves", "edited_save.txt")

    with open(save_path, "w", encoding="utf-8") as f:
        f.write(encoded_save)

    print("Save válido gerado em:", save_path)

    return redirect("/")



@app.route("/update_stats", methods=["POST"])
def update_stats():
    json_path = os.path.join(DECODED_FOLDER, "latest_save.json")

    if not os.path.exists(json_path):
        return "Erro: JSON não encontrado", 404

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Função auxiliar para converter input em número (int ou float/científico)
    def clean_number(value):
        try:
            # Tenta converter para float (aceita 1000, 1e100, 1.5e25)
            val = float(value)
            # Se for um número inteiro (sem decimais), salva como int para economizar espaço
            if val.is_integer():
                return int(val)
            return val
        except ValueError:
            return 0

    # Atualizando os dados com a tipagem correta
    data["heroSouls"] = clean_number(request.form["heroSouls"])
    data["ancientSoulsTotal"] = clean_number(request.form["ancientSouls"])
    data["highestFinishedZonePersist"] = clean_number(request.form["zone"])

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    return redirect("/")




@app.route("/update_hero", methods=["POST"])
def update_hero():

    hero_id = request.form["hero_id"]
    level = request.form["level"]

    json_path = os.path.join(DECODED_FOLDER, "latest_save.json")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    data["heroCollection"]["heroes"][hero_id]["level"] = level

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    return redirect("/")




@app.route("/update_ancient", methods=["POST"])
def update_ancient():

    ancient_id = request.form["ancient_id"]
    level = int(request.form["level"])

    json_path = os.path.join(DECODED_FOLDER, "latest_save.json")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    data["ancients"]["ancients"][ancient_id]["level"] = level

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    return redirect("/")



@app.route("/update_outsider", methods=["POST"])
def update_outsider():

    outsider_id = request.form["outsider_id"]
    level = int(request.form["level"])

    json_path = os.path.join(DECODED_FOLDER, "latest_save.json")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    data["outsiders"]["outsiders"][outsider_id]["level"] = level

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    return redirect("/")

@app.route("/update_gold", methods=["POST"])
def update_gold():

    json_path = os.path.join(DECODED_FOLDER, "latest_save.json")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    gold_value = request.form["gold"]

    # 🔥 aceita números gigantes
    data["gold"] = gold_value

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)


