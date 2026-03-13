from flask import Flask, render_template
from decoder import decode_save
import os
import shutil
import json
import pandas as pd
import matplotlib.pyplot as plt

app = Flask(__name__)

GAME_SAVE_FOLDER = r"C:\Users\Rafael\AppData\LocalLow\Playsaurus\Clicker Heroes\export"
LOCAL_SAVE_FOLDER = "game_saves"
DECODED_FOLDER = "decoded_saves"

os.makedirs(LOCAL_SAVE_FOLDER, exist_ok=True)
os.makedirs("static/graphs", exist_ok=True)
os.makedirs(DECODED_FOLDER, exist_ok=True)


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

    files = [f for f in os.listdir(LOCAL_SAVE_FOLDER) if f.endswith(".txt")]

    if not files:
        return None

    files.sort()

    return os.path.join(LOCAL_SAVE_FOLDER, files[-1])


# ---------------- DECODE SAVE → JSON ----------------

def generate_json(save_path):

    data = decode_save(save_path)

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


if __name__ == "__main__":
    app.run(debug=True)