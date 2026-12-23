# -*- coding: utf-8 -*-
"""Edição do save — todas as rotas respondem JSON."""
import logging

from flask import Blueprint, jsonify, request

from app.routes.parsing import build_view_model
from app.services.save_manager import load_current_save, save_current
from app.utils.numbers import clean_number

logger = logging.getLogger(__name__)
editor_bp = Blueprint("editor", __name__)

_COLLECTIONS = {
    "hero": ("heroCollection", "heroes"),
    "ancient": ("ancients", "ancients"),
    "outsider": ("outsiders", "outsiders"),
}


def _payload() -> dict:
    return request.get_json(silent=True) or request.form.to_dict() or {}


def _load():
    try:
        return load_current_save(), None
    except FileNotFoundError:
        return None, (jsonify({"ok": False, "error": "Nenhum save carregado."}), 404)
    except Exception as exc:  # noqa: BLE001
        return None, (jsonify({"ok": False, "error": str(exc)}), 500)


@editor_bp.post("/stats")
def update_stats():
    data, err = _load()
    if err:
        return err

    body = _payload()
    fields = {
        "heroSouls": "heroSouls",
        "ancientSouls": "ancientSoulsTotal",
        "zone": "highestFinishedZonePersist",
        "gold": "gold",
        "rubies": "rubies",
    }

    changed = []
    for form_key, save_key in fields.items():
        if form_key not in body or body[form_key] in ("", None):
            continue
        value = clean_number(body[form_key])
        # Ouro e Hero Souls ficam como string para suportar valores enormes.
        data[save_key] = str(value) if save_key in ("gold", "heroSouls") else value
        changed.append(save_key)

    if not changed:
        return jsonify({"ok": False, "error": "Nada para atualizar."}), 400

    save_current(data)
    logger.info("Stats atualizados: %s", ", ".join(changed))
    return jsonify({"ok": True, "changed": changed, "save": build_view_model(data)})


@editor_bp.post("/<string:kind>")
def update_entity(kind: str):
    if kind not in _COLLECTIONS:
        return jsonify({"ok": False, "error": f"Tipo desconhecido: {kind}"}), 404

    body = _payload()
    entity_id = body.get("id") or body.get(f"{kind}_id")
    level = body.get("level")

    if entity_id in (None, "") or level in (None, ""):
        return jsonify({"ok": False, "error": "Informe id e level."}), 400

    try:
        level_int = int(float(level))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "O nível precisa ser um número."}), 400

    if level_int < 0:
        return jsonify({"ok": False, "error": "O nível não pode ser negativo."}), 400

    data, err = _load()
    if err:
        return err

    container, inner = _COLLECTIONS[kind]
    collection = (data.setdefault(container, {})).setdefault(inner, {})
    key = str(int(float(entity_id)))

    if key not in collection:
        # O jogo só grava entidades já desbloqueadas; cria a entrada se faltar.
        collection[key] = {"id": int(key), "level": 0}

    entry = collection[key]
    if not isinstance(entry, dict):
        return jsonify({"ok": False, "error": "Entrada corrompida no save."}), 500

    entry["level"] = level_int
    entry.setdefault("id", int(key))
    save_current(data)

    return jsonify({"ok": True, "id": int(key), "level": level_int,
                    "save": build_view_model(data)})


@editor_bp.post("/bulk")
def bulk_update():
    """Aplica várias mudanças de uma vez (usado pelo otimizador)."""
    body = request.get_json(silent=True) or {}
    changes = body.get("changes") or []
    if not isinstance(changes, list) or not changes:
        return jsonify({"ok": False, "error": "Lista de mudanças vazia."}), 400

    data, err = _load()
    if err:
        return err

    applied = 0
    for change in changes:
        kind = change.get("kind")
        if kind not in _COLLECTIONS:
            continue
        try:
            key = str(int(float(change.get("id"))))
            level = int(float(change.get("level")))
        except (TypeError, ValueError):
            continue
        if level < 0:
            continue
        container, inner = _COLLECTIONS[kind]
        collection = (data.setdefault(container, {})).setdefault(inner, {})
        entry = collection.setdefault(key, {"id": int(key), "level": 0})
        if isinstance(entry, dict):
            entry["level"] = level
            entry.setdefault("id", int(key))
            applied += 1

    if not applied:
        return jsonify({"ok": False, "error": "Nenhuma mudança válida."}), 400

    save_current(data)
    logger.info("Atualização em lote: %d entidades", applied)
    return jsonify({"ok": True, "applied": applied, "save": build_view_model(data)})
