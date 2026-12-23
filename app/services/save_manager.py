# -*- coding: utf-8 -*-
"""Gerência dos saves: importação, decodificação, cache e histórico."""
import json
import logging
import os
import shutil
from copy import deepcopy
from datetime import datetime

from flask import current_app

from app.services.codec import SaveDecodeError, decode_save, decode_save_string

logger = logging.getLogger(__name__)

#: Cache em memória baseado no mtime do JSON.
_CACHE: dict = {}

JSON_FILENAME = "latest_save.json"


def json_path() -> str:
    return os.path.join(current_app.config["DECODED_FOLDER"], JSON_FILENAME)


def import_saves() -> int:
    """Copia saves novos da pasta do jogo para a pasta local."""
    game_folder = current_app.config.get("GAME_SAVE_FOLDER", "")
    local_folder = current_app.config["LOCAL_SAVE_FOLDER"]

    if not game_folder or not os.path.isdir(game_folder):
        logger.warning("Pasta de save do jogo não encontrada: %s", game_folder)
        return 0

    imported = 0
    for name in os.listdir(game_folder):
        if not name.lower().endswith(".txt"):
            continue
        src = os.path.join(game_folder, name)
        dst = os.path.join(local_folder, name)
        if not os.path.exists(dst):
            try:
                shutil.copy2(src, dst)
                imported += 1
                logger.info("Save importado: %s", name)
            except OSError as exc:
                logger.warning("Falha ao copiar %s: %s", name, exc)
    return imported


def get_latest_save_path() -> str | None:
    """Caminho do save local mais recente (ignora os editados)."""
    local_folder = current_app.config["LOCAL_SAVE_FOLDER"]
    if not os.path.isdir(local_folder):
        return None
    files = [
        os.path.join(local_folder, f)
        for f in os.listdir(local_folder)
        if f.lower().endswith(".txt") and "edited" not in f.lower()
    ]
    if not files:
        return None
    return max(files, key=os.path.getmtime)


def generate_json(save_path: str, force: bool = False) -> str | None:
    """Decodifica um save e grava em ``decoded_saves/latest_save.json``.

    Sem ``force``, só reescreve o JSON se o arquivo do jogo for mais novo
    que ele. Caso contrário, qualquer recarregamento da página apagaria as
    edições feitas na interface.
    """
    path = json_path()
    try:
        if not force and os.path.exists(path):
            if os.path.getmtime(save_path) <= os.path.getmtime(path):
                current_save_name(os.path.basename(save_path))
                return path
    except OSError:
        pass

    try:
        data = decode_save(save_path)
    except (SaveDecodeError, OSError) as exc:
        logger.error("Falha ao decodificar save: %s", exc)
        return None

    _write_json(path, data)
    current_save_name(os.path.basename(save_path))
    return path


def import_from_string(encoded: str) -> dict:
    """Decodifica um save colado pelo usuário e o torna o save atual."""
    data = decode_save_string(encoded)
    _write_json(json_path(), data)
    current_save_name("save colado")
    snapshot_to_history(data)
    return data


def load_current_save() -> dict:
    """Carrega o JSON decodificado (cache por mtime)."""
    path = json_path()
    if not os.path.exists(path):
        raise FileNotFoundError("Nenhum save decodificado encontrado.")

    mtime = os.path.getmtime(path)
    cached = _CACHE.get(path)
    if cached and cached[0] == mtime:
        # Cópia: o editor altera o dicionário em memória e uma edição que
        # falha no meio do caminho não pode contaminar o cache.
        return deepcopy(cached[1])

    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    _CACHE[path] = (mtime, data)
    return deepcopy(data)


def has_save() -> bool:
    return os.path.exists(json_path())


def save_current(data: dict, snapshot: bool = True) -> None:
    """Grava as alterações no JSON e registra um ponto no histórico."""
    _write_json(json_path(), data)
    if snapshot:
        snapshot_to_history(data)


def _write_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
    _CACHE.pop(path, None)


# ─────────────────────────────────────────────────────────────
#  Histórico
# ─────────────────────────────────────────────────────────────

def snapshot_to_history(data: dict) -> None:
    folder = current_app.config["SAVE_HISTORY_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    ts = datetime.now()
    snapshot = {
        "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
        "zone": data.get("highestFinishedZonePersist", 0),
        "highestZone": data.get("transcendentHighestFinishedZone", 0),
        "heroSouls": str(data.get("heroSouls", 0)),
        "ancientSouls": str(data.get("ancientSoulsTotal", 0)),
        "transcensions": data.get("numberOfTranscensions", 0),
        "gold": str(data.get("gold", 0)),
        "totalHeroLevels": _total_hero_levels(data),
    }
    stamp = ts.strftime("%Y%m%d_%H%M%S") + f"_{ts.microsecond // 1000:03d}"
    path = os.path.join(folder, f"save_{stamp}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(snapshot, fh, ensure_ascii=False)
    logger.info("Snapshot gravado: %s", path)


def get_history() -> list[dict]:
    """Todos os pontos do histórico, em ordem cronológica."""
    folder = current_app.config["SAVE_HISTORY_FOLDER"]
    if not os.path.isdir(folder):
        return []

    points = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(folder, name), "r", encoding="utf-8") as fh:
                snap = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Snapshot ilegível %s: %s", name, exc)
            continue
        points.append({
            "ts": snap.get("timestamp", name.removesuffix(".json")),
            "zone": snap.get("zone", 0),
            "highestZone": snap.get("highestZone", 0),
            "heroSouls": snap.get("heroSouls", "0"),
            "ancientSouls": snap.get("ancientSouls", "0"),
            "transcensions": snap.get("transcensions", 0),
            "gold": snap.get("gold", "0"),
            "totalHeroLevels": snap.get("totalHeroLevels", 0),
        })
    return points


def _total_hero_levels(data: dict) -> int:
    heroes = (data.get("heroCollection", {}) or {}).get("heroes", {}) or {}
    total = 0
    for hero in heroes.values():
        if isinstance(hero, dict):
            try:
                total += int(float(hero.get("level", 0)))
            except (TypeError, ValueError):
                pass
    return total


# ─────────────────────────────────────────────────────────────
#  Nome do save carregado (só para exibição)
# ─────────────────────────────────────────────────────────────

_CURRENT_NAME = {"value": None}


def current_save_name(value: str | None = None) -> str:
    if value is not None:
        _CURRENT_NAME["value"] = value
    return _CURRENT_NAME["value"] or "nenhum save carregado"
