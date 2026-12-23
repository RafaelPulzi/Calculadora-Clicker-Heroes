import pytest

from app.services.codec import decode_save_string


def test_index_renders(client):
    html = client.get("/").data.decode()
    assert "Calculadora Clicker Heroes" in html or "Clicker Heroes" in html
    assert "Treebeast" in html
    assert "{{" not in html


def test_api_save(client):
    data = client.get("/api/save").get_json()
    assert data["ancientSouls"] == 1100
    assert data["ownedHeroes"] == 21
    assert any(h["name"] == "Treebeast" for h in data["heroes"])


def test_validate_passes_for_sample(client):
    assert client.get("/api/validate").get_json()["ok"] is True


def test_optimize_returns_all_sections(client):
    data = client.get("/api/optimize?playstyle=idle").get_json()
    assert set(data) >= {"heroes", "ancients", "outsiders", "playstyle"}


def test_optimize_rejects_unknown_playstyle(client):
    assert client.get("/api/optimize?playstyle=banana").status_code == 400


def test_edit_stats_persists(client):
    res = client.post("/edit/stats", json={"zone": "5000"})
    assert res.get_json()["save"]["zone"] == 5000
    assert client.get("/api/save").get_json()["zone"] == 5000


def test_edit_entity_rejects_negative_level(client):
    res = client.post("/edit/ancient", json={"id": 5, "level": -3})
    assert res.status_code == 400


def test_bulk_edit(client):
    res = client.post("/edit/bulk", json={"changes": [
        {"kind": "outsider", "id": 3, "level": 200},
        {"kind": "ancient", "id": 5, "level": 400},
    ]})
    assert res.get_json()["applied"] == 2


def test_clipboard_returns_decodable_save(client):
    encoded = client.get("/export/clipboard").get_json()["encoded"]
    assert decode_save_string(encoded)["ancientSoulsTotal"] == 1100


def test_export_and_download(client):
    assert client.post("/export/save").get_json()["ok"] is True
    assert client.get("/export/download").status_code == 200


def test_import_round_trip(client):
    encoded = client.get("/export/clipboard").get_json()["encoded"]
    res = client.post("/export/import", json={"encoded": encoded})
    assert res.get_json()["save"]["ancientSouls"] == 1100


def test_import_rejects_garbage(client):
    assert client.post("/export/import", json={"encoded": "nope"}).status_code == 400


def test_history_grows_after_edit(client):
    client.post("/edit/stats", json={"zone": "123"})
    assert len(client.get("/api/history").get_json()) >= 1


def test_outsider_edit_resyncs_ancient_soul_budget(client):
    """Mudar o nível de um outsider precisa reescrever o custo e o saldo.

    O jogo mantém ancientSouls + Σ spentAncientSouls = ancientSoulsTotal;
    gravar só o nível deixava o save inconsistente.
    """
    res = client.post("/edit/outsider", json={"id": 3, "level": 100})
    assert res.status_code == 200
    budget = res.get_json()["budget"]["outsider"]

    save = client.get("/api/save").get_json()
    raw = client.get("/export/clipboard").get_json()

    data = decode_save_string(raw["encoded"])
    outsiders = data["outsiders"]["outsiders"]

    # Phandoryss (id 3) tem custo linear: nível 100 custa 100 AS.
    assert outsiders["3"]["spentAncientSouls"] == 100
    total_spent = sum(o["spentAncientSouls"] for o in outsiders.values())
    assert total_spent == budget["spent"]
    assert data["ancientSouls"] + total_spent == data["ancientSoulsTotal"]
    assert save is not None


def test_bulk_edit_resyncs_hero_soul_budget(client):
    """O mesmo vale para ancients, que gastam Hero Souls."""
    res = client.post("/edit/bulk", json={"changes": [
        {"kind": "ancient", "id": 5, "level": 100},
    ]})
    assert res.status_code == 200

    data = decode_save_string(client.get("/export/clipboard").get_json()["encoded"])
    ancients = data["ancients"]["ancients"]

    # Siyalatas (id 5) tem custo triangular: nível 100 → 100*101/2 - 1 = 5049 HS,
    # mais o custo de invocação (2 HS, foi o segundo ancient invocado).
    assert float(ancients["5"]["spentHeroSouls"]) == 5051
    spent = sum(float(a["spentHeroSouls"]) for a in ancients.values())
    assert float(data["heroSouls"]) + spent == pytest.approx(334490.0)


def test_reloading_the_dashboard_keeps_edits(client):
    """Recarregar a página não pode desfazer o que foi editado.

    O dashboard redecodifica o save do jogo a cada visita; se fizer isso
    sem olhar a data do arquivo, qualquer F5 apaga as edições.
    """
    client.post("/edit/ancient", json={"id": 5, "level": 77})
    assert client.get("/").status_code == 200

    level = next(a["level"] for a in client.get("/api/save").get_json()["ancients"]
                 if a["id"] == 5)
    assert level == 77


def test_null_big_numbers_do_not_leak_into_the_view(client):
    """``heroSoulsSpent`` vem como ``null`` em saves reais."""
    from app.routes.parsing import parse_stats

    stats = parse_stats({"heroSoulsSpent": None, "gold": None, "heroSouls": None})
    assert stats["heroSoulsSpent"] == "0"
    assert stats["gold"] == "0"
    assert stats["heroSouls"] == "0"


def test_builds_endpoint_lists_every_build_with_its_steps(client):
    payload = client.get("/api/builds").get_json()
    from app.data.builds import BUILD_ORDER

    assert [b["id"] for b in payload["builds"]] == list(BUILD_ORDER)
    assert payload["default"] == "idle"
    for build in payload["builds"]:
        assert build["steps"], f"{build['id']} não explica como construir"


def test_optimize_accepts_the_new_build_names(client):
    payload = client.get("/api/optimize?build=fronteira").get_json()
    assert payload["ancients"]["build"] == "fronteira"
    assert payload["ancients"]["experimental"] is True


def test_optimize_still_accepts_the_legacy_playstyle_parameter(client):
    payload = client.get("/api/optimize?playstyle=active").get_json()
    assert payload["ancients"]["build"] == "active"


def test_optimize_rejects_a_build_that_does_not_exist(client):
    response = client.get("/api/optimize?build=inventada")
    assert response.status_code == 400
    assert "builds" in response.get_json()


def test_compare_endpoint_fits_every_build_in_the_same_budget(client):
    payload = client.get("/api/compare").get_json()
    from app.data.builds import BUILD_ORDER

    assert [b["id"] for b in payload["builds"]] == list(BUILD_ORDER)
    for build in payload["builds"]:
        assert sum(build["outsider_costs"].values()) <= build["total_as"]
        assert build["plan_cost"] <= build["total_hs"]
