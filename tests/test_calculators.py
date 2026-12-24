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


def test_cost_models_match_the_game():
    # Morgulis: 1 HS por nível, cumulativo n - 1.
    assert ancient_cost(16, 500) == 499
    # Triangular (Siyalatas): n por nível, cumulativo n(n+1)/2 - 1.
    assert ancient_cost(5, 100) == 5049
    # Exponencial (Atman): 2^n por nível, cumulativo 2^(n+1) - 4.
    assert ancient_cost(13, 10) == 2 ** 11 - 4
    # Todo ancient custa 0 no nível 1 — o nível 1 vem com a invocação.
    assert all(ancient_cost(aid, 1) == 0 for aid in (5, 13, 16, 29, 32))


def test_ancient_plan_reports_delta_cost():
    result = optimize_ancients(1e18, {"5": {"level": 500}}, "idle")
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


def test_ancient_plan_never_costs_more_than_the_souls_available():
    """O plano precisa caber no total de Hero Souls (livres + investidos)."""
    for hs in (1e2, 1e4, 1e6, 1e9, 1e12, 1e30, 1e100):
        for playstyle in ("idle", "active", "hybrid"):
            result = optimize_ancients(hs, {}, playstyle)
            assert result["plan_cost"] <= hs, (hs, playstyle, result["plan_cost"])


def test_removed_ancients_are_never_planned():
    """Solomon, Khrysos, Thusia e Iris não existem mais no jogo."""
    result = optimize_ancients(1e30, {"3": {"level": 10}}, "idle")
    planned = {r["id"] for r in result["recommendations"] if r["in_plan"]}
    assert not planned & {3, 6, 7, 30}
    solomon = next(r for r in result["recommendations"] if r["id"] == 3)
    assert solomon["delta"] == 0


def test_endgame_model_kicks_in_for_huge_soul_counts():
    assert optimize_ancients(1e6, {}, "idle")["endgame_model"] is False
    assert optimize_ancients(1e30, {}, "idle")["endgame_model"] is True


# ── Modelo de end-game ───────────────────────────────────────

def test_transcendent_power_matches_the_game_formula():
    from app.calculators.outsider_calc import TP_MAX, transcendent_power

    assert transcendent_power(0) == pytest.approx(2.0, abs=0.001)
    assert transcendent_power(1_000) == pytest.approx(7.9612, abs=0.001)
    assert transcendent_power(10_000) == pytest.approx(23.855, abs=0.001)
    assert transcendent_power(10 ** 9) == pytest.approx(TP_MAX)


def test_ancient_souls_per_run_is_logarithmic():
    from app.calculators.outsider_calc import ancient_souls_from_run

    assert ancient_souls_from_run(1e20) == 100
    assert ancient_souls_from_run(1e100) == 500
    assert ancient_souls_from_run(0) == 0


def test_endgame_profile_funds_kariqua_and_orphalas():
    """Acima da zona de end-game eles deixam de ser desperdício."""
    classic = optimize_outsiders(60_000, {}, hze=50_000, playstyle="idle")
    endgame = optimize_outsiders(60_000, {}, hze=1_000_000, playstyle="idle")

    assert classic["endgame_model"] is False
    assert endgame["endgame_model"] is True

    def level(result, oid):
        return next(r["recommended"] for r in result["recommendations"] if r["id"] == oid)

    assert level(classic, 8) == 0 and level(classic, 9) == 0
    assert level(endgame, 8) > 0 and level(endgame, 9) > 0
    assert level(endgame, 1) == 0          # Xyliqil nunca entra


def test_chorgorloth_never_passes_the_game_cap():
    from app.calculators.outsider_calc import affordable_level
    from app.data.game_data import OUTSIDER_MAX_LEVEL

    assert affordable_level(2, 10 ** 9) <= OUTSIDER_MAX_LEVEL[2]


# ─────────────────────────────────────────────────────────────
#  Builds
# ─────────────────────────────────────────────────────────────

def test_every_build_has_the_fields_the_optimizers_read():
    from app.data.builds import BUILD_ORDER, BUILDS

    required = ("label", "short", "experimental", "main", "summary", "when",
                "hypothesis", "ratio", "oom", "support", "support_share",
                "main_share", "outsiders", "outsiders_classic", "chor_share",
                "rhageist", "steps")
    assert set(BUILD_ORDER) == set(BUILDS)
    for name, build in BUILDS.items():
        missing = [field for field in required if field not in build]
        assert not missing, f"{name} não tem {missing}"
        assert build["steps"], f"{name} não explica como construir"
        if build["experimental"]:
            assert build["hypothesis"], f"{name} é experimental e não diz o que aposta"


def test_no_build_ever_plans_more_ancients_than_the_souls_available():
    from app.calculators.ancient_calc import ancient_cost, optimize_ancients
    from app.data.builds import BUILD_ORDER

    for name in BUILD_ORDER:
        for hero_souls in (1e2, 1e6, 1e13, 1e40, 1e100):
            plan = optimize_ancients(hero_souls, {}, name, 0.0)
            cost = sum(ancient_cost(row["id"], row["recommended"])
                       for row in plan["recommendations"] if row["in_plan"])
            assert cost <= hero_souls, f"{name} em {hero_souls:.0e}: {cost} > {hero_souls}"


def test_no_build_ever_spends_more_ancient_souls_than_it_has():
    from app.calculators.outsider_calc import optimize_outsiders
    from app.data.builds import BUILD_ORDER

    # Um save em que alguns outsiders já têm nível: o plano não pode
    # herdar o que a build descarta e estourar o orçamento.
    current = {"3": {"level": 300}, "5": {"level": 20},
               "7": {"level": 13}, "9": {"level": 40}}
    for name in BUILD_ORDER:
        for total_as, hze in ((0, 0), (1100, 101027), (60000, 1000000),
                              (600000, 5460000)):
            plan = optimize_outsiders(total_as, current, hze, name)
            assert plan["total_as_spent"] <= total_as, (
                f"{name} com {total_as} AS: gastou {plan['total_as_spent']}")


def test_main_share_actually_moves_hero_souls_to_morgulis():
    """A build Equilíbrio existe para dar a Morgulis a fatia derivada."""
    from app.calculators.ancient_calc import ancient_cost, optimize_ancients

    def morgulis_share(name):
        plan = optimize_ancients(1e100, {}, name, 0.0)
        level = next(r["recommended"] for r in plan["recommendations"]
                     if r["id"] == 16)
        return ancient_cost(16, level) / 1e100

    classic = morgulis_share("idle")
    tuned = morgulis_share("equilibrio")
    assert classic < 0.06, "a build clássica deixa Morgulis com migalhas"
    assert 0.18 < tuned < 0.30, f"Equilíbrio devia dar ~1/4 a Morgulis, deu {tuned:.3f}"


def test_default_main_share_matches_the_derivation():
    """``0,5k / (0,5k + 1)``: com k = 6 ancients triangulares, 0,75."""
    from app.calculators.ancient_calc import default_main_share

    assert default_main_share(6) == pytest.approx(0.75)
    assert default_main_share(2) == pytest.approx(0.5)
    assert default_main_share(0) == 0.0


def test_builds_differ_where_it_counts():
    """Fronteira e Idle não podem produzir o mesmo plano."""
    from app.calculators.outsider_calc import optimize_outsiders

    idle = optimize_outsiders(600000, {}, 1000000, "idle")
    front = optimize_outsiders(600000, {}, 1000000, "fronteira")

    def level(plan, oid):
        return next(r["recommended"] for r in plan["recommendations"]
                    if r["id"] == oid)

    # A tese da Fronteira é justamente investir mais em K'Ariqua.
    assert level(front, 8) > level(idle, 8)
    assert level(front, 3) < level(idle, 3)


def test_unknown_build_falls_back_instead_of_crashing():
    from app.calculators.ancient_calc import optimize_ancients
    from app.calculators.outsider_calc import optimize_outsiders

    assert optimize_ancients(1e6, {}, "não-existe", 0.0)["build"] == "idle"
    assert optimize_outsiders(1000, {}, 0, None)["build"] == "idle"
