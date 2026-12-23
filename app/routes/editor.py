# -*- coding: utf-8 -*-
"""Edição do save — todas as rotas respondem JSON."""
import logging

from flask import Blueprint, jsonify, request

from app.calculators.ancient_calc import ancient_cost, ancient_summon_cost
from app.calculators.outsider_calc import outsider_cost
from app.routes.parsing import build_view_model
from app.services.save_manager import load_current_save, save_current
from app.utils.numbers import clean_number, to_float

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



def _entity_id(key, entry) -> int:
    """ID da entidade, preferindo o campo do save e caindo na chave."""
    try:
        return int(to_float(entry.get("id", key)))
    except (TypeError, ValueError):
        return int(to_float(key))


def _hs_text(value: float) -> str:
    """Hero Souls são gravados como texto no save (valores gigantes)."""
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def _resync_outsiders(data: dict) -> dict:
    """Reescreve ``spentAncientSouls`` e o saldo de Ancient Souls.

    O jogo mantém a identidade ``ancientSouls + Σ spentAncientSouls =
    ancientSoulsTotal``. Gravar só o nível quebra essa conta: na importação o
    jogo ou devolve as AS de graça ou recalcula por cima dos níveis.
    """
    collection = (data.get("outsiders") or {}).get("outsiders") or {}
    total_spent = 0
    for key, entry in collection.items():
        if not isinstance(entry, dict):
            continue
        level = int(to_float(entry.get("level", 0)))
        cost = outsider_cost(_entity_id(key, entry), level)
        entry["spentAncientSouls"] = cost
        total_spent += cost

    earned = to_float(data.get("ancientSoulsTotal"), 0.0)
    if earned <= 0:
        earned = to_float(data.get("ancientSouls"), 0.0) + total_spent
        data["ancientSoulsTotal"] = earned

    data["ancientSouls"] = max(0.0, earned - total_spent)
    return {"spent": total_spent, "available": data["ancientSouls"],
            "budget": earned, "over_budget": total_spent > earned}


def _resync_ancients(data: dict) -> dict:
    """Reescreve ``spentHeroSouls`` e o saldo de Hero Souls.

    Mesma ideia dos outsiders: o total ganho (livres + gastos) não muda,
    só a divisão entre o que está no banco e o que está investido.

    ``spentHeroSouls`` de um ancient é ``custo de invocação + custo
    cumulativo dos níveis``. O custo de invocação depende da ordem em que
    o ancient foi invocado (1, 2, 4, 8, 16, 35 … HS), por isso ele é lido
    do save — e não recalculado — a partir do que já estava gravado.
    """
    collection = (data.get("ancients") or {}).get("ancients") or {}
    entries = [(key, entry) for key, entry in collection.items()
               if isinstance(entry, dict)]

    # Ordem de invocação: o save guarda ``purchaseTime``; quando todos têm
    # o mesmo carimbo (save importado de uma vez), o desempate é pelo ID,
    # que é a ordem em que o jogo grava os custos 1, 2, 4, 8, 16, 35…
    order = sorted(
        entries,
        key=lambda kv: (to_float(kv[1].get("purchaseTime"), 0.0),
                        _entity_id(kv[0], kv[1])),
    )
    summon_of = {key: ancient_summon_cost(position)
                 for position, (key, _entry) in enumerate(order, start=1)}

    old_spent = sum(to_float(entry.get("spentHeroSouls"), 0.0)
                    for _key, entry in entries)
    earned = to_float(data.get("heroSouls"), 0.0) + old_spent

    total_spent = 0.0
    for key, entry in entries:
        level = int(to_float(entry.get("level", 0)))
        cost = ancient_cost(_entity_id(key, entry), level) + summon_of[key]
        entry["spentHeroSouls"] = _hs_text(cost)
        total_spent += cost

    data["heroSouls"] = _hs_text(max(0.0, earned - total_spent))
    if data.get("heroSoulsSpent") is not None:
        data["heroSoulsSpent"] = _hs_text(total_spent)
    return {"spent": total_spent, "available": to_float(data["heroSouls"]),
            "budget": earned, "over_budget": total_spent > earned}


_RESYNC = {"ancient": _resync_ancients, "outsider": _resync_outsiders}


def _resync(data: dict, kinds) -> dict:
    """Refaz a contabilidade das coleções tocadas nesta edição."""
    return {kind: _RESYNC[kind](data) for kind in kinds if kind in _RESYNC}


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

    # Mexer no total de Ancient Souls muda o saldo livre; refaz a conta para
    # o jogo não recusar (ou presentear) AS na importação.
    if "ancientSoulsTotal" in changed:
        _resync_outsiders(data)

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
    budget = _resync(data, [kind])
    save_current(data)

    return jsonify({"ok": True, "id": int(key), "level": level_int,
                    "budget": budget, "save": build_view_model(data)})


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
    touched = set()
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
            touched.add(kind)
            applied += 1

    if not applied:
        return jsonify({"ok": False, "error": "Nenhuma mudança válida."}), 400

    budget = _resync(data, touched)
    save_current(data)
    logger.info("Atualização em lote: %d entidades", applied)
    return jsonify({"ok": True, "applied": applied, "budget": budget,
                    "save": build_view_model(data)})
