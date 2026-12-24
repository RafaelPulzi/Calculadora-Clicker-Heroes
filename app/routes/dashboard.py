# -*- coding: utf-8 -*-
"""Página principal."""
import logging

from flask import Blueprint, current_app, render_template

from app.routes.parsing import build_view_model
from app.services.save_manager import (
    current_save_name,
    generate_json,
    get_history,
    get_latest_save_path,
    import_saves,
    load_current_save,
)

logger = logging.getLogger(__name__)
dashboard_bp = Blueprint("dashboard", __name__)

EMPTY_VIEW_MODEL = {
    "zone": 0, "highestZone": 0, "pretransHZ": 0, "heroSouls": "0",
    "heroSoulsSpent": "0", "ancientSouls": 0, "gold": "0", "transcensions": 0,
    "ascensions": 0, "rubies": 0, "totalHeroLevels": 0, "ownedHeroes": 0,
    "gilds": 0, "autoclickers": 0,
    "heroes": [], "ancients": [], "outsiders": [],
}


@dashboard_bp.route("/")
def index():
    try:
        import_saves()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Importação falhou: %s", exc)

    # Só regenera o JSON quando o arquivo do jogo é mais novo que ele —
    # senão um F5 descartaria tudo o que foi editado na interface.
    latest = get_latest_save_path()
    if latest:
        generate_json(latest)

    error = None
    try:
        data = load_current_save()
        view_model = build_view_model(data)
    except FileNotFoundError:
        view_model = dict(EMPTY_VIEW_MODEL)
        error = (
            "Nenhum save encontrado. Exporte o save no jogo (Options → Export Save) "
            "e cole na aba Save Editor, ou ajuste a pasta em CH_SAVE_FOLDER."
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Falha ao carregar o save")
        view_model = dict(EMPTY_VIEW_MODEL)
        error = f"Falha ao ler o save: {exc}"

    try:
        history = get_history()
    except Exception:  # noqa: BLE001
        history = []

    return render_template(
        "index.html",
        save_data=view_model,
        history=history,
        save_name=current_save_name(),
        load_error=error,
        game_folder=current_app.config.get("GAME_SAVE_FOLDER", ""),
    )
