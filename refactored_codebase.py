"""
=============================================================
  CLICKER HEROES SAVE EDITOR — REFACTORED CODEBASE
  Full project structure with all services, calculators,
  routes, models, and utilities.
=============================================================

FOLDER STRUCTURE:
─────────────────
clicker-heroes-editor/
├── app/
│   ├── __init__.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── dashboard.py
│   │   ├── editor.py
│   │   ├── export.py
│   │   └── api.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── decoder.py
│   │   ├── encoder.py
│   │   ├── save_manager.py
│   │   ├── graph_service.py
│   │   └── validator.py
│   ├── calculators/
│   │   ├── __init__.py
│   │   ├── hero_calc.py
│   │   ├── ancient_calc.py
│   │   └── outsider_calc.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── save_data.py
│   │   ├── hero.py
│   │   ├── ancient.py
│   │   └── outsider.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── numbers.py
│   │   └── cache.py
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── css/main.css
│       └── js/
│           ├── clipboard.js
│           ├── optimizer.js
│           └── charts.js
├── save_history/
├── exported_saves/
├── decoded_saves/
├── config.py
├── requirements.txt
└── run.py
"""

# ═══════════════════════════════════════════════════════════
# FILE: config.py
# ═══════════════════════════════════════════════════════════

CONFIG_PY = '''
import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    SAVE_HISTORY_FOLDER = "save_history"
    EXPORTED_FOLDER = "exported_saves"
    DECODED_FOLDER = "decoded_saves"
    LOCAL_SAVE_FOLDER = "game_saves"

class DevelopmentConfig(Config):
    DEBUG = True
    GAME_SAVE_FOLDER = os.environ.get(
        "CH_SAVE_FOLDER",
        os.path.expanduser(
            "~/AppData/LocalLow/Playsaurus/Clicker Heroes/export"
        )
    )

class ProductionConfig(Config):
    DEBUG = False
'''

# ═══════════════════════════════════════════════════════════
# FILE: run.py
# ═══════════════════════════════════════════════════════════

RUN_PY = '''
from app import create_app

app = create_app("config.DevelopmentConfig")

if __name__ == "__main__":
    app.run(debug=True)
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/__init__.py
# ═══════════════════════════════════════════════════════════

APP_INIT_PY = '''
from flask import Flask
import os

def create_app(config_object="config.DevelopmentConfig"):
    app = Flask(__name__)
    app.config.from_object(config_object)

    # Create required directories
    for folder in [
        app.config["SAVE_HISTORY_FOLDER"],
        app.config["EXPORTED_FOLDER"],
        app.config["DECODED_FOLDER"],
        app.config["LOCAL_SAVE_FOLDER"],
        "static/graphs",
    ]:
        os.makedirs(folder, exist_ok=True)

    # Register blueprints
    from .routes.dashboard import dashboard_bp
    from .routes.editor import editor_bp
    from .routes.export import export_bp
    from .routes.api import api_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(editor_bp, url_prefix="/edit")
    app.register_blueprint(export_bp, url_prefix="/export")
    app.register_blueprint(api_bp, url_prefix="/api")

    return app
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/services/decoder.py
# ═══════════════════════════════════════════════════════════

DECODER_PY = '''
import base64
import zlib
import json
import logging

logger = logging.getLogger(__name__)

MAGIC_PREFIX = "7e8bb5a89f2842ac4af01b3b7e228592"

def decode_save(save_path: str) -> dict:
    """
    Decodes a Clicker Heroes save file.
    Format: [32-char magic prefix] + base64(raw_deflate(json_utf8))
    """
    with open(save_path, "r", encoding="utf-8") as f:
        encoded = f.read().strip()

    if encoded.startswith(MAGIC_PREFIX):
        encoded = encoded[32:]

    try:
        compressed = base64.b64decode(encoded)
    except Exception as e:
        raise ValueError(f"Base64 decode failed: {e}") from e

    try:
        decompressed = zlib.decompress(compressed, wbits=-15)
    except zlib.error as e:
        raise ValueError(f"Zlib decompress failed: {e}") from e

    try:
        data = json.loads(decompressed.decode("utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON parse failed: {e}") from e

    logger.info("Save decoded successfully from %s", save_path)
    return data

def decode_save_string(encoded: str) -> dict:
    """Decode from a raw encoded string (not a file path)."""
    if encoded.startswith(MAGIC_PREFIX):
        encoded = encoded[32:]
    compressed = base64.b64decode(encoded)
    decompressed = zlib.decompress(compressed, wbits=-15)
    return json.loads(decompressed.decode("utf-8"))
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/services/encoder.py
# ═══════════════════════════════════════════════════════════

ENCODER_PY = '''
import base64
import zlib
import json
import logging

logger = logging.getLogger(__name__)

MAGIC_PREFIX = "7e8bb5a89f2842ac4af01b3b7e228592"

def encode_save(data: dict) -> str:
    """
    Encodes a save dict back to the Clicker Heroes format.
    JSON → UTF-8 → raw deflate (wbits=-15) → base64 → magic prefix
    """
    json_string = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    
    compressor = zlib.compressobj(
        level=9,
        method=zlib.DEFLATED,
        wbits=-15
    )
    compressed = compressor.compress(json_string.encode("utf-8"))
    compressed += compressor.flush()
    
    encoded = base64.b64encode(compressed).decode("utf-8")
    result = MAGIC_PREFIX + encoded
    
    logger.info("Save encoded successfully (%d chars)", len(result))
    return result

def encode_save_from_path(json_path: str) -> str:
    """Encode directly from a JSON file path."""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return encode_save(data)
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/services/save_manager.py
# ═══════════════════════════════════════════════════════════

SAVE_MANAGER_PY = '''
import os
import json
import shutil
import logging
from datetime import datetime
from flask import current_app
from .decoder import decode_save
from .encoder import encode_save

logger = logging.getLogger(__name__)

# Simple mtime-based in-memory cache
_CACHE: dict = {}


def import_saves() -> int:
    """
    Copies new save files from the game directory to local storage.
    Returns the number of files imported.
    """
    game_folder = current_app.config.get("GAME_SAVE_FOLDER", "")
    local_folder = current_app.config["LOCAL_SAVE_FOLDER"]

    if not os.path.isdir(game_folder):
        logger.warning("Game save folder not found: %s", game_folder)
        return 0

    imported = 0
    for file in os.listdir(game_folder):
        if not file.endswith(".txt"):
            continue
        src = os.path.join(game_folder, file)
        dst = os.path.join(local_folder, file)
        if not os.path.exists(dst):
            shutil.copy(src, dst)
            imported += 1
            logger.info("Imported save: %s", file)

    return imported


def get_latest_save_path() -> str | None:
    """Returns the path to the most recent non-edited save file."""
    local_folder = current_app.config["LOCAL_SAVE_FOLDER"]
    if not os.path.isdir(local_folder):
        return None
    files = [
        f for f in os.listdir(local_folder)
        if f.endswith(".txt") and "edited" not in f
    ]
    if not files:
        return None
    return os.path.join(local_folder, sorted(files)[-1])


def generate_json(save_path: str) -> str | None:
    """
    Decodes a save file and writes it to decoded_saves/latest_save.json.
    Returns the path to the JSON file.
    """
    try:
        data = decode_save(save_path)
    except Exception as e:
        logger.error("Failed to decode save: %s", e)
        return None

    json_path = _get_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    _CACHE.pop(json_path, None)  # Invalidate cache
    logger.info("JSON written to %s", json_path)
    return json_path


def load_current_save() -> dict:
    """
    Loads the decoded JSON from cache or disk.
    Raises FileNotFoundError if not found.
    """
    json_path = _get_json_path()

    if not os.path.exists(json_path):
        raise FileNotFoundError(f"No decoded save found at {json_path}")

    mtime = os.path.getmtime(json_path)
    if json_path in _CACHE and _CACHE[json_path][0] == mtime:
        return _CACHE[json_path][1]

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    _CACHE[json_path] = (mtime, data)
    return data


def save_current(data: dict) -> None:
    """
    Writes modified data back to the decoded JSON and snapshots to history.
    """
    json_path = _get_json_path()
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    _CACHE.pop(json_path, None)
    _snapshot_to_history(data)
    logger.info("Save updated and snapshotted")


def get_history() -> list[dict]:
    """Returns all history snapshot metadata (without full data payloads)."""
    folder = current_app.config["SAVE_HISTORY_FOLDER"]
    if not os.path.isdir(folder):
        return []

    points = []
    for fname in sorted(os.listdir(folder)):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(folder, fname)
        try:
            with open(path, "r", encoding="utf-8") as f:
                snap = json.load(f)
            points.append({
                "ts": snap.get("timestamp", fname.replace(".json", "")),
                "zone": snap.get("zone", 0),
                "heroSouls": snap.get("heroSouls", "0"),
                "ancientSouls": snap.get("ancientSouls", "0"),
                "transcensions": snap.get("transcensions", 0),
            })
        except Exception as e:
            logger.warning("Failed to read history file %s: %s", fname, e)

    return points


def _get_json_path() -> str:
    return os.path.join(
        current_app.config["DECODED_FOLDER"],
        "latest_save.json"
    )


def _snapshot_to_history(data: dict) -> None:
    folder = current_app.config["SAVE_HISTORY_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(folder, f"save_{ts}.json")
    snapshot = {
        "timestamp": ts,
        "zone": data.get("highestFinishedZonePersist", 0),
        "heroSouls": str(data.get("heroSouls", 0)),
        "ancientSouls": str(data.get("ancientSoulsTotal", 0)),
        "transcensions": data.get("numberOfTranscensions", 0),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f)
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/services/validator.py
# ═══════════════════════════════════════════════════════════

VALIDATOR_PY = '''
REQUIRED_FIELDS = [
    "heroCollection",
    "ancients",
    "outsiders",
    "heroSouls",
    "ancientSoulsTotal",
    "highestFinishedZonePersist",
    "gold",
]

def validate_save(data: dict) -> list[str]:
    """
    Validates the structure of a decoded save.
    Returns a list of error strings. Empty list = valid.
    """
    errors = []

    for field in REQUIRED_FIELDS:
        if field not in data:
            errors.append(f"Missing required field: \'{field}\'")

    heroes = data.get("heroCollection", {}).get("heroes", None)
    if heroes is not None and not isinstance(heroes, dict):
        errors.append("heroCollection.heroes must be a dict")

    ancients = data.get("ancients", {}).get("ancients", None)
    if ancients is not None and not isinstance(ancients, dict):
        errors.append("ancients.ancients must be a dict")

    outsiders = data.get("outsiders", {}).get("outsiders", None)
    if outsiders is not None and not isinstance(outsiders, dict):
        errors.append("outsiders.outsiders must be a dict")

    # Check zone is numeric
    zone = data.get("highestFinishedZonePersist", None)
    if zone is not None:
        try:
            float(zone)
        except (TypeError, ValueError):
            errors.append(f"highestFinishedZonePersist must be numeric, got: {zone!r}")

    return errors
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/calculators/outsider_calc.py
# ═══════════════════════════════════════════════════════════

OUTSIDER_CALC_PY = '''
"""
Outsider distribution optimizer for Clicker Heroes.

Outsider IDs:
1=Xyliqil, 2=Chor\'gorloth, 3=Phandoryss, 4=Borb,
5=Ponyboy, 6=Rhageist, 7=K\'Ariqua, 8=Orphalas,
9=Sen-Akana, 10=Dgeography
"""

OUTSIDER_NAMES = {
    1: "Xyliqil",      2: "Chor\'gorloth", 3: "Phandoryss",
    4: "Borb",         5: "Ponyboy",       6: "Rhageist",
    7: "K\'Ariqua",   8: "Orphalas",      9: "Sen-Akana",
    10: "Dgeography"
}

OUTSIDER_EFFECTS = {
    1: "Gilds ×25% per level",
    2: "-5% ancient cost per level (max 9)",
    3: "Transcendent power +25% per level",
    4: "Max zone bonus (requires HZE > 12,000)",
    5: "Hero Souls per ascension",
    6: "AS per zone (transcendent)",
    7: "AS per zone bonus",
    8: "Clickstorm AS bonus",
    9: "Lucky strikes bonus",
    10: "Primal boss AS bonus",
}


def outsider_cost(outsider_id: int, level: int) -> int:
    """Total AS cost from level 0 to target level."""
    if level <= 0:
        return 0
    if outsider_id == 4:  # Borb: n^2
        return level * level
    return level * (level + 1) // 2  # Triangular numbers


def affordable_level(outsider_id: int, budget: int, min_level: int = 0) -> int:
    """Binary search: max level affordable within budget."""
    lo, hi = min_level, 100_000
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if outsider_cost(outsider_id, mid) <= budget:
            lo = mid
        else:
            hi = mid - 1
    return lo


def optimize_outsiders(
    ancient_souls: int,
    current_outsiders: dict,
    hze: int,
    playstyle: str = "idle"
) -> dict:
    """
    Returns optimal outsider levels for given AS and playstyle.

    Args:
        ancient_souls: Total AS available
        current_outsiders: Dict of {str_id: {level, spentAncientSouls}}
        hze: Highest zone ever (transcendent)
        playstyle: "idle" | "active" | "hybrid"

    Returns:
        {recommendations: {id: {current, recommended, delta, cost_delta, name}},
         total_as_spent, as_remaining, playstyle}
    """
    use_borb = hze >= 12_000

    # Fixed low-cost allocations
    fixed = {
        2:  min(9, affordable_level(2, ancient_souls)),
        9:  5,
        10: 5,
        1:  5,
        6:  5,
        7:  5,
        8:  5,
    }
    fixed_cost = sum(outsider_cost(int(oid), lvl) for oid, lvl in fixed.items())
    remaining = max(0, ancient_souls - fixed_cost)

    # Ratio allocations by playstyle
    ratios = {
        "idle":   {"phand": 0.20, "pony": 0.30, "borb": 0.50 if use_borb else 0},
        "active": {"phand": 0.40, "pony": 0.45, "borb": 0.15 if use_borb else 0},
        "hybrid": {"phand": 0.25, "pony": 0.35, "borb": 0.40 if use_borb else 0},
    }
    r = ratios.get(playstyle, ratios["idle"])

    phand_budget = int(remaining * r["phand"])
    pony_budget  = int(remaining * r["pony"])
    borb_budget  = remaining - phand_budget - pony_budget if use_borb else 0

    recommendations_raw = {
        **fixed,
        3: affordable_level(3, phand_budget),
        5: affordable_level(5, pony_budget),
        4: affordable_level(4, borb_budget) if use_borb else 0,
    }

    # Build output with delta info
    deltas = {}
    for oid, new_level in recommendations_raw.items():
        cur_data = current_outsiders.get(str(oid), {})
        cur_level = int(float(cur_data.get("level", 0)))
        cur_cost  = outsider_cost(oid, cur_level)
        new_cost  = outsider_cost(oid, new_level)

        deltas[oid] = {
            "id": oid,
            "name": OUTSIDER_NAMES.get(oid, f"Outsider {oid}"),
            "effect": OUTSIDER_EFFECTS.get(oid, ""),
            "current": cur_level,
            "recommended": new_level,
            "delta": new_level - cur_level,
            "cost_delta": new_cost - cur_cost,
        }

    total_spent = sum(outsider_cost(int(oid), lvl) for oid, lvl in recommendations_raw.items())

    return {
        "recommendations": deltas,
        "total_as_spent": total_spent,
        "as_remaining": ancient_souls - total_spent,
        "playstyle": playstyle,
        "use_borb": use_borb,
    }
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/calculators/ancient_calc.py
# ═══════════════════════════════════════════════════════════

ANCIENT_CALC_PY = '''
"""
Ancient optimizer for Clicker Heroes.
Uses marginal efficiency approach: level based on HS^0.4 formula.
"""

ANCIENT_NAMES = {
    1: "Argaiv",     2: "Mimzee",     3: "Mammon",
    4: "Siyalatas",  5: "Libertas",   6: "Juggernaut",
    7: "Bhaal",      8: "Solomon",    9: "Pluto",
    10: "Atman",     11: "Dogcog",    12: "Dora",
    13: "Fortuna",   14: "Kuma",      15: "Revolc",
    16: "Vaagur",    17: "Khrysos",   18: "Thusia",
    19: "Chawedo",   20: "Hecatoncheir", 21: "Berserker",
    22: "Sniperino", 23: "Morgulis",  24: "Kronos",
    25: "Bubos",     26: "Cumaea"
}

ANCIENT_EFFECTS = {
    4: "+25% idle damage per level",
    5: "+25% idle gold per level",
    3: "+5% all gold per level",
    2: "+50% chest gold per level",
    8: "+X% hero souls per boss",
    1: "Gild efficiency",
    7: "Click damage",
    6: "Click combo damage",
    23: "Hero souls storage",
}


def ancient_cost_at_level(level: int) -> int:
    """HS cost to level from level to level+1."""
    if level <= 0:
        return 1
    return max(1, int(2 ** (level // 5)))


def total_ancient_cost(target_level: int) -> int:
    """Total HS to reach target_level from 0."""
    return sum(ancient_cost_at_level(i) for i in range(target_level))


def siyalatas_optimum(hero_souls: float) -> int:
    """
    Community formula: optimal Siyalatas level for given HS.
    Approximation: level ≈ HS^0.4 × 4
    """
    if hero_souls <= 0:
        return 0
    return max(1, int((hero_souls ** 0.4) * 4))


def optimize_ancients(
    hero_souls: float,
    current_ancients: dict,
    playstyle: str = "idle"
) -> dict:
    """
    Returns ancient level recommendations.

    Args:
        hero_souls: Current unspent HS
        current_ancients: Dict {str_id: {level, spentHeroSouls}}
        playstyle: "idle" | "active" | "hybrid"

    Returns:
        {recommendations: {id: {...}}, total_hs_needed, hs_available, affordable}
    """
    hs = float(hero_souls) if hero_souls else 0.0
    siy = siyalatas_optimum(hs)

    if playstyle == "idle":
        raw = {
            4:  siy,
            5:  siy,
            3:  max(1, siy - 5),
            2:  max(0, siy - 10),
            8:  max(1, siy // 2),
            1:  siy,
            23: max(0, int(hs * 0.01)),
        }
    elif playstyle == "active":
        raw = {
            7:  siy,
            6:  siy,
            3:  siy,
            2:  max(0, siy - 5),
            8:  siy // 2,
            1:  siy,
        }
    else:  # hybrid
        h = max(1, int(siy * 0.7))
        raw = {
            4:  h,
            5:  h,
            7:  h,
            3:  max(1, h - 3),
            8:  max(1, h // 2),
            1:  h,
        }

    deltas = {}
    total_needed = 0

    for aid, new_level in raw.items():
        cur_data  = current_ancients.get(str(aid), {})
        cur_level = int(float(cur_data.get("level", 0)))
        cost_now  = total_ancient_cost(cur_level)
        cost_new  = total_ancient_cost(new_level)
        hs_cost   = max(0, cost_new - cost_now)
        total_needed += hs_cost

        deltas[aid] = {
            "id": aid,
            "name": ANCIENT_NAMES.get(aid, f"Ancient {aid}"),
            "effect": ANCIENT_EFFECTS.get(aid, ""),
            "current": cur_level,
            "recommended": new_level,
            "delta": new_level - cur_level,
            "hs_cost": hs_cost,
            "affordable": hs_cost <= hs,
        }

    return {
        "recommendations": deltas,
        "siy_optimal": siy,
        "total_hs_needed": total_needed,
        "hs_available": hs,
        "affordable": total_needed <= hs,
        "playstyle": playstyle,
    }
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/routes/dashboard.py
# ═══════════════════════════════════════════════════════════

DASHBOARD_PY = '''
import logging
from flask import Blueprint, render_template, current_app
from ..services.save_manager import import_saves, get_latest_save_path, generate_json, load_current_save

logger = logging.getLogger(__name__)
dashboard_bp = Blueprint("dashboard", __name__)


def parse_data(data: dict) -> tuple[dict, list, list, list]:
    """Parse raw save JSON into typed sections."""
    heroes = []
    ancients = []
    outsiders = []

    # Heroes
    for hid, hdata in data.get("heroCollection", {}).get("heroes", {}).items():
        heroes.append({
            "id": hdata.get("id", hid),
            "level": hdata.get("level", 0),
            "epicLevel": hdata.get("epicLevel", 0),
            "damageMultiplier": hdata.get("damageMultiplier", 0),
            "locked": hdata.get("locked", False),
        })

    # Ancients
    for aid, adata in data.get("ancients", {}).get("ancients", {}).items():
        ancients.append({
            "id": adata.get("id", aid),
            "level": adata.get("level", 0),
            "spentHeroSouls": adata.get("spentHeroSouls", 0),
        })

    # Outsiders
    for oid, odata in data.get("outsiders", {}).get("outsiders", {}).items():
        outsiders.append({
            "id": odata.get("id", oid),
            "level": odata.get("level", 0),
            "spentAncientSouls": odata.get("spentAncientSouls", 0),
        })

    stats = {
        "zone":         data.get("highestFinishedZonePersist", 0),
        "heroSouls":    data.get("heroSouls", 0),
        "ancientSouls": data.get("ancientSoulsTotal", 0),
        "gold":         data.get("gold", 0),
        "dps":          data.get("dps", 0),
        "transcensions": data.get("numberOfTranscensions", 0),
        "highestZone":  data.get("transcendentHighestFinishedZone", 0),
        "pretransHZ":   data.get("pretranscendentHighestFinishedZone", 0),
    }

    return stats, heroes, ancients, outsiders


@dashboard_bp.route("/")
def index():
    try:
        import_saves()
    except Exception as e:
        logger.warning("Import failed: %s", e)

    latest = get_latest_save_path()
    if latest:
        generate_json(latest)

    try:
        data = load_current_save()
    except FileNotFoundError:
        return render_template("error.html", message="No save file found. Check your game save folder.")
    except Exception as e:
        logger.error("Load failed: %s", e)
        return render_template("error.html", message=str(e))

    stats, heroes, ancients, outsiders = parse_data(data)

    return render_template(
        "index.html",
        stats=stats,
        heroes=heroes,
        ancients=ancients,
        outsiders=outsiders,
    )
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/routes/editor.py
# ═══════════════════════════════════════════════════════════

EDITOR_PY = '''
import logging
from flask import Blueprint, request, jsonify, redirect
from ..services.save_manager import load_current_save, save_current
from ..utils.numbers import clean_number

logger = logging.getLogger(__name__)
editor_bp = Blueprint("editor", __name__)


@editor_bp.route("/stats", methods=["POST"])
def update_stats():
    try:
        data = load_current_save()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

    data["heroSouls"]                   = clean_number(request.form.get("heroSouls", 0))
    data["ancientSoulsTotal"]           = clean_number(request.form.get("ancientSouls", 0))
    data["highestFinishedZonePersist"]  = clean_number(request.form.get("zone", 0))
    data["gold"]                        = request.form.get("gold", "0")  # kept as-is for big numbers

    save_current(data)
    logger.info("Stats updated")
    return redirect("/")


@editor_bp.route("/hero", methods=["POST"])
def update_hero():
    hero_id = request.form.get("hero_id")
    level   = request.form.get("level")

    if not hero_id or level is None:
        return jsonify({"ok": False, "error": "hero_id and level required"}), 400

    try:
        level_int = int(level)
    except ValueError:
        return jsonify({"ok": False, "error": "level must be an integer"}), 400

    if level_int < 0:
        return jsonify({"ok": False, "error": "level cannot be negative"}), 400

    try:
        data = load_current_save()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

    heroes = data.get("heroCollection", {}).get("heroes", {})
    if str(hero_id) not in heroes:
        return jsonify({"ok": False, "error": f"Hero {hero_id} not found"}), 404

    heroes[str(hero_id)]["level"] = level_int  # BUG FIX: was saved as string
    save_current(data)
    return redirect("/")


@editor_bp.route("/ancient", methods=["POST"])
def update_ancient():
    ancient_id = request.form.get("ancient_id")
    level      = request.form.get("level")

    if not ancient_id or level is None:
        return jsonify({"ok": False, "error": "ancient_id and level required"}), 400

    try:
        level_int = int(level)
    except ValueError:
        return jsonify({"ok": False, "error": "level must be integer"}), 400

    try:
        data = load_current_save()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

    ancients = data.get("ancients", {}).get("ancients", {})
    if str(ancient_id) not in ancients:
        return jsonify({"ok": False, "error": f"Ancient {ancient_id} not found"}), 404

    ancients[str(ancient_id)]["level"] = level_int
    save_current(data)
    return redirect("/")


@editor_bp.route("/outsider", methods=["POST"])
def update_outsider():
    outsider_id = request.form.get("outsider_id")
    level       = request.form.get("level")

    if not outsider_id or level is None:
        return jsonify({"ok": False, "error": "outsider_id and level required"}), 400

    try:
        level_int = int(level)
    except ValueError:
        return jsonify({"ok": False, "error": "level must be integer"}), 400

    try:
        data = load_current_save()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

    outsiders = data.get("outsiders", {}).get("outsiders", {})
    if str(outsider_id) not in outsiders:
        return jsonify({"ok": False, "error": f"Outsider {outsider_id} not found"}), 404

    outsiders[str(outsider_id)]["level"] = level_int
    save_current(data)
    return redirect("/")
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/routes/export.py
# ═══════════════════════════════════════════════════════════

EXPORT_PY = '''
import os
import logging
from flask import Blueprint, jsonify, redirect, current_app
from ..services.save_manager import load_current_save
from ..services.encoder import encode_save
from ..services.validator import validate_save

logger = logging.getLogger(__name__)
export_bp = Blueprint("export", __name__)


@export_bp.route("/clipboard_data", methods=["GET"])
def clipboard_data():
    """
    Returns the encoded save string as JSON for JS clipboard copy.
    This is the primary endpoint for the clipboard export feature.
    """
    try:
        data = load_current_save()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

    errors = validate_save(data)
    if errors:
        return jsonify({"ok": False, "errors": errors}), 400

    encoded = encode_save(data)
    return jsonify({"ok": True, "encoded": encoded, "length": len(encoded)})


@export_bp.route("/save", methods=["POST"])
def export_save():
    """Writes the encoded save to a file in exported_saves/."""
    try:
        data = load_current_save()
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

    errors = validate_save(data)
    if errors:
        return jsonify({
            "ok": False,
            "errors": errors,
            "message": "Validation failed. Export aborted."
        }), 400

    encoded = encode_save(data)
    folder = current_app.config["EXPORTED_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    save_path = os.path.join(folder, "edited_save.txt")

    with open(save_path, "w", encoding="utf-8") as f:
        f.write(encoded)

    logger.info("Save exported to %s (%d chars)", save_path, len(encoded))
    return jsonify({"ok": True, "path": save_path, "length": len(encoded)})
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/routes/api.py
# ═══════════════════════════════════════════════════════════

API_PY = '''
import logging
from flask import Blueprint, jsonify, request
from ..services.save_manager import load_current_save, get_history
from ..calculators.outsider_calc import optimize_outsiders
from ..calculators.ancient_calc import optimize_ancients

logger = logging.getLogger(__name__)
api_bp = Blueprint("api", __name__)


@api_bp.route("/history")
def history():
    """Timeline data for charts, from save_history/ snapshots."""
    try:
        return jsonify(get_history())
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@api_bp.route("/optimize/outsiders")
def optimize_outsiders_api():
    """Outsider allocation recommendations."""
    try:
        data = load_current_save()
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    as_total  = float(data.get("ancientSoulsTotal", 0))
    hze       = int(data.get("transcendentHighestFinishedZone", 0))
    outsiders = data.get("outsiders", {}).get("outsiders", {})
    playstyle = request.args.get("playstyle", "idle")

    if playstyle not in ("idle", "active", "hybrid"):
        return jsonify({"error": "playstyle must be idle|active|hybrid"}), 400

    result = optimize_outsiders(int(as_total), outsiders, hze, playstyle)
    return jsonify(result)


@api_bp.route("/optimize/ancients")
def optimize_ancients_api():
    """Ancient level recommendations."""
    try:
        data = load_current_save()
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    hs        = float(data.get("heroSouls", 0) or 0)
    ancients  = data.get("ancients", {}).get("ancients", {})
    playstyle = request.args.get("playstyle", "idle")

    if playstyle not in ("idle", "active", "hybrid"):
        return jsonify({"error": "playstyle must be idle|active|hybrid"}), 400

    result = optimize_ancients(hs, ancients, playstyle)
    return jsonify(result)


@api_bp.route("/save/current")
def current_save_api():
    """Returns parsed save stats as JSON (for AJAX refresh)."""
    try:
        data = load_current_save()
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({
        "zone":         data.get("highestFinishedZonePersist", 0),
        "heroSouls":    str(data.get("heroSouls", 0)),
        "ancientSouls": data.get("ancientSoulsTotal", 0),
        "gold":         str(data.get("gold", 0)),
        "transcensions": data.get("numberOfTranscensions", 0),
        "highestZone":  data.get("transcendentHighestFinishedZone", 0),
    })
'''

# ═══════════════════════════════════════════════════════════
# FILE: app/utils/numbers.py
# ═══════════════════════════════════════════════════════════

NUMBERS_PY = '''
def clean_number(value) -> float | int:
    """
    Convert input (string or number) to a proper numeric type.
    Accepts: "1000", "1e100", "1.5e25", 42, 3.14
    Returns int if the result is whole, float otherwise.
    """
    try:
        val = float(str(value).replace(",", ".").strip())
        if val.is_integer():
            return int(val)
        return val
    except (ValueError, TypeError):
        return 0


def format_scientific(value) -> str:
    """Format large numbers for display."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return str(value)
    if f >= 1e15:
        return f"{f:.3e}"
    if f >= 1e9:
        return f"{f / 1e9:.1f}B"
    if f >= 1e6:
        return f"{f / 1e6:.1f}M"
    if f >= 1e3:
        return f"{f / 1e3:.1f}K"
    return f"{f:,.0f}"
'''

# ═══════════════════════════════════════════════════════════
# FILE: requirements.txt
# ═══════════════════════════════════════════════════════════

REQUIREMENTS_TXT = """flask>=3.0.0
pandas>=2.0.0
matplotlib>=3.7.0
"""

# ═══════════════════════════════════════════════════════════
# Actual executable file writer
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    import os

    files = {
        "config.py":                         CONFIG_PY,
        "run.py":                            RUN_PY,
        "requirements.txt":                  REQUIREMENTS_TXT,
        "app/__init__.py":                   APP_INIT_PY,
        "app/routes/__init__.py":            "",
        "app/routes/dashboard.py":           DASHBOARD_PY,
        "app/routes/editor.py":              EDITOR_PY,
        "app/routes/export.py":              EXPORT_PY,
        "app/routes/api.py":                 API_PY,
        "app/services/__init__.py":          "",
        "app/services/decoder.py":           DECODER_PY,
        "app/services/encoder.py":           ENCODER_PY,
        "app/services/save_manager.py":      SAVE_MANAGER_PY,
        "app/services/validator.py":         VALIDATOR_PY,
        "app/calculators/__init__.py":       "",
        "app/calculators/outsider_calc.py":  OUTSIDER_CALC_PY,
        "app/calculators/ancient_calc.py":   ANCIENT_CALC_PY,
        "app/utils/__init__.py":             "",
        "app/utils/numbers.py":              NUMBERS_PY,
    }

    base = "clicker-heroes-editor"
    for path, content in files.items():
        full = os.path.join(base, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(content.strip() + "\n")
        print(f"  Written: {full}")

    print("\nProject scaffolded in ./clicker-heroes-editor/")
    print("Run: cd clicker-heroes-editor && pip install -r requirements.txt && python run.py")
