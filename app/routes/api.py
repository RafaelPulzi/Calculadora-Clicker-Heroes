# -*- coding: utf-8 -*-
"""API JSON: histórico, validação e otimizadores."""
import logging

from flask import Blueprint, jsonify, request

from app.calculators.ancient_calc import optimize_ancients
from app.data.builds import BUILD_ORDER, BUILDS, DEFAULT_BUILD, build_catalog
from app.calculators.hero_calc import optimize_heroes
from app.calculators.outsider_calc import optimize_outsiders
from app.routes.parsing import (
    build_view_model,
    parse_heroes,
    spent_hero_souls_total,
)
from app.services.save_manager import get_history, load_current_save
from app.services.validator import validation_report
from app.utils.numbers import to_float

logger = logging.getLogger(__name__)
api_bp = Blueprint("api", __name__)


def _save_or_error():
    try:
        return load_current_save(), None
    except FileNotFoundError:
        return None, (jsonify({"error": "Nenhum save carregado."}), 404)
    except Exception as exc:  # noqa: BLE001
        return None, (jsonify({"error": str(exc)}), 500)


def _playstyle() -> str | None:
    """Nome da build pedida, ou ``None`` se não existir.

    Aceita ``build`` e o ``playstyle`` legado — as builds clássicas
    continuam valendo pelos mesmos nomes de antes.
    """
    name = request.args.get("build") or request.args.get("playstyle") or DEFAULT_BUILD
    return name if name in BUILDS else None


def _unknown_build():
    return jsonify({
        "error": "Build desconhecida.",
        "builds": sorted(BUILDS),
    }), 400


@api_bp.get("/builds")
def builds():
    """Catálogo de builds, para montar o seletor do otimizador."""
    return jsonify({"builds": build_catalog(), "default": DEFAULT_BUILD})


@api_bp.get("/compare")
def compare():
    """Mesma banca de Hero Souls e Ancient Souls, todas as builds.

    Serve ao gráfico de comparação: mostra o que cada build faz de
    diferente com exatamente o mesmo orçamento.
    """
    data, err = _save_or_error()
    if err:
        return err

    stats = build_view_model(data)
    unspent = to_float(stats.get("heroSouls"), 0.0)
    spent = spent_hero_souls_total(data)
    ancient_souls = to_float(stats.get("ancientSouls"), 0.0)
    hze = int(to_float(stats.get("highestZone"), 0.0))

    rows = []
    for key in BUILD_ORDER:
        anc = optimize_ancients(unspent, {}, key, spent)
        out = optimize_outsiders(ancient_souls, {}, hze, key)
        rows.append({
            "id": key,
            "label": BUILDS[key]["label"],
            "short": BUILDS[key]["short"],
            "experimental": BUILDS[key]["experimental"],
            "ancients": {r["id"]: r["recommended"] for r in anc["recommendations"]
                         if r["in_plan"]},
            "ancient_costs": {r["id"]: r["cost"] for r in anc["recommendations"]
                              if r["in_plan"]},
            "plan_cost": anc.get("plan_cost", 0),
            "total_hs": anc.get("hs_total", 0),
            "outsiders": {r["id"]: r["recommended"] for r in out["recommendations"]},
            "outsider_costs": {r["id"]: r["cost"] for r in out["recommendations"]},
            "total_as": out.get("total_as", 0),
        })

    return jsonify({"builds": rows, "hze": hze})


@api_bp.get("/history")
def history():
    return jsonify(get_history())


@api_bp.get("/save")
def current_save():
    data, err = _save_or_error()
    if err:
        return err
    return jsonify(build_view_model(data))


@api_bp.get("/validate")
def validate():
    data, err = _save_or_error()
    if err:
        return err
    report = validation_report(data)
    return jsonify({"checks": report, "ok": all(c["ok"] for c in report)})


@api_bp.get("/optimize")
def optimize_all():
    """Plano completo: outsiders + ancients + heróis."""
    playstyle = _playstyle()
    if playstyle is None:
        return _unknown_build()

    data, err = _save_or_error()
    if err:
        return err

    ancient_souls = to_float(data.get("ancientSoulsTotal", 0))
    hero_souls = to_float(data.get("heroSouls", 0))
    hze = to_float(data.get("transcendentHighestFinishedZone", 0))

    outsiders = optimize_outsiders(
        ancient_souls,
        (data.get("outsiders", {}) or {}).get("outsiders", {}) or {},
        int(hze),
        playstyle,
    )
    ancients = optimize_ancients(
        hero_souls,
        (data.get("ancients", {}) or {}).get("ancients", {}) or {},
        playstyle,
        spent_hero_souls_total(data),
    )
    heroes = optimize_heroes(parse_heroes(data), playstyle)

    return jsonify({
        "playstyle": playstyle,
        "outsiders": outsiders,
        "ancients": ancients,
        "heroes": heroes,
    })


@api_bp.get("/optimize/outsiders")
def optimize_outsiders_api():
    playstyle = _playstyle()
    if playstyle is None:
        return _unknown_build()
    data, err = _save_or_error()
    if err:
        return err
    return jsonify(optimize_outsiders(
        to_float(data.get("ancientSoulsTotal", 0)),
        (data.get("outsiders", {}) or {}).get("outsiders", {}) or {},
        int(to_float(data.get("transcendentHighestFinishedZone", 0))),
        playstyle,
    ))


@api_bp.get("/optimize/ancients")
def optimize_ancients_api():
    playstyle = _playstyle()
    if playstyle is None:
        return _unknown_build()
    data, err = _save_or_error()
    if err:
        return err
    return jsonify(optimize_ancients(
        to_float(data.get("heroSouls", 0)),
        (data.get("ancients", {}) or {}).get("ancients", {}) or {},
        playstyle,
        spent_hero_souls_total(data),
    ))


@api_bp.get("/optimize/heroes")
def optimize_heroes_api():
    playstyle = _playstyle()
    if playstyle is None:
        return _unknown_build()
    data, err = _save_or_error()
    if err:
        return err
    return jsonify(optimize_heroes(parse_heroes(data), playstyle))
