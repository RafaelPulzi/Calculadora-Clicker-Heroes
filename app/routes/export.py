# -*- coding: utf-8 -*-
"""Exportação do save: clipboard, arquivo e download."""
import logging
import os

from flask import Blueprint, current_app, jsonify, request, send_file

from app.routes.parsing import build_view_model
from app.services.codec import SaveDecodeError, encode_save, round_trip_ok
from app.services.save_manager import import_from_string, load_current_save
from app.services.validator import validate_save

logger = logging.getLogger(__name__)
export_bp = Blueprint("export", __name__)


def _encoded_or_error():
    try:
        data = load_current_save()
    except FileNotFoundError:
        return None, None, (jsonify({"ok": False, "error": "Nenhum save carregado."}), 404)
    except Exception as exc:  # noqa: BLE001
        return None, None, (jsonify({"ok": False, "error": str(exc)}), 500)

    errors = validate_save(data)
    if errors:
        return None, None, (jsonify({
            "ok": False,
            "errors": errors,
            "error": "O save não passou na validação; exportação cancelada.",
        }), 400)

    if not round_trip_ok(data):
        return None, None, (jsonify({
            "ok": False,
            "error": "A verificação de ida e volta falhou — o save não seria aceito pelo jogo.",
        }), 500)

    return data, encode_save(data), None


@export_bp.get("/clipboard")
def clipboard_data():
    """Devolve a string codificada para o botão de copiar."""
    _data, encoded, err = _encoded_or_error()
    if err:
        return err
    return jsonify({"ok": True, "encoded": encoded, "length": len(encoded)})


@export_bp.post("/save")
def export_save():
    """Grava o save codificado em ``exported_saves/``."""
    _data, encoded, err = _encoded_or_error()
    if err:
        return err

    folder = current_app.config["EXPORTED_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "edited_save.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(encoded)

    logger.info("Save exportado para %s (%d caracteres)", path, len(encoded))
    return jsonify({"ok": True, "path": path, "length": len(encoded)})


@export_bp.get("/download")
def download_save():
    """Baixa o save codificado como arquivo .txt."""
    _data, encoded, err = _encoded_or_error()
    if err:
        return err

    folder = current_app.config["EXPORTED_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "edited_save.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(encoded)

    return send_file(
        os.path.abspath(path),
        as_attachment=True,
        download_name="clicker_heroes_edited_save.txt",
        mimetype="text/plain",
    )


@export_bp.post("/import")
def import_save():
    """Importa um save colado pelo usuário."""
    body = request.get_json(silent=True) or request.form.to_dict() or {}
    encoded = (body.get("encoded") or "").strip()

    if not encoded:
        return jsonify({"ok": False, "error": "Cole o save exportado do jogo."}), 400

    try:
        data = import_from_string(encoded)
    except SaveDecodeError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    except Exception as exc:  # noqa: BLE001
        logger.exception("Falha ao importar save colado")
        return jsonify({"ok": False, "error": str(exc)}), 500

    errors = validate_save(data)
    return jsonify({
        "ok": True,
        "save": build_view_model(data),
        "warnings": errors,
    })
