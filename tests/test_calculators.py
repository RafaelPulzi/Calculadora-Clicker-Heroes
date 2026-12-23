import pytest

from app.calculators.ancient_calc import ancient_cost, main_level_from_hs, optimize_ancients
from app.calculators.hero_calc import next_milestone, optimize_heroes
from app.calculators.outsider_calc import affordable_level, optimize_outsiders, outsider_cost


# ── Outsiders ────────────────────────────────────────────────

def test_phandoryss_cost_is_linear():
    assert outsider_cost(3, 100) == 100


def test_other_outsiders_cost_is_triangular():
    assert outsider_cost(6, 100) == 5050


def test_affordable_level_respects_budget():
    level = affordable_level(6, 5050)
    assert level == 100
    assert outsider_cost(6, level) <= 5050


@pytest.mark.parametrize("playstyle", ["idle", "active", "hybrid"])
def test_outsider_plan_never_exceeds_budget(playstyle):
    result = optimize_outsiders(5000, {}, hze=50000, playstyle=playstyle)
    assert result["total_as_spent"] <= result["total_as"]
    assert result["as_remaining"] >= 0


def test_borb_stays_at_zero_below_hze_threshold():
    result = optimize_outsiders(5000, {}, hze=500, playstyle="idle")
    borb = next(r for r in result["recommendations"] if r["id"] == 6)
    assert borb["recommended"] == 0


def test_borb_gets_souls_at_high_hze():
    result = optimize_outsiders(5000, {}, hze=100000, playstyle="idle")
    borb = next(r for r in result["recommendations"] if r["id"] == 6)
    assert borb["recommended"] > 0


def test_zero_ancient_souls_is_safe():
    result = optimize_outsiders(0, {}, hze=0, playstyle="idle")
    assert result["total_as_spent"] == 0


# ── Ancients ─────────────────────────────────────────────────

def test_main_level_follows_square_root_rule():
    assert main_level_from_hs(10_000) == 99
    assert main_level_from_hs(0) == 0


def test_morgulis_cost_is_linear():
    assert ancient_cost(16, 500) == 500
    assert ancient_cost(5, 100) == 5050


def test_ancient_plan_reports_delta_cost():
    result = optimize_ancients(1_000_000, {"5": {"level": 500}}, "idle")
    siy = next(r for r in result["recommendations"] if r["id"] == 5)
    assert siy["recommended"] > siy["current"]
    assert siy["hs_cost"] > 0


def test_active_build_uses_fragsworth():
    result = optimize_ancients(1_000_000, {}, "active")
    assert result["main_name"] == "Fragsworth"
    assert any(r["id"] == 19 for r in result["recommendations"])


# ── Heróis ───────────────────────────────────────────────────

def test_next_milestone():
    assert next_milestone(0) == 10
    assert next_milestone(10) == 25
    assert next_milestone(999) is None


def test_gild_target_is_highest_owned_hero():
    heroes = [{"id": i, "level": 100 if i <= 30 else 0, "epicLevel": 2 if i == 4 else 0}
              for i in range(1, 55)]
    result = optimize_heroes(heroes)
    assert result["gild_target"] == 30
    assert result["gilds_misplaced"] == 2
    assert result["next_hire"] == 31


def test_never_recommends_lowering_an_ancient():
    """Hero Souls gastos não voltam — o plano nunca deve sugerir rebaixar."""
    current = {"16": {"level": 50_000}, "5": {"level": 9_000}}
    result = optimize_ancients(100, current, "idle")
    assert all(r["delta"] >= 0 for r in result["recommendations"])
