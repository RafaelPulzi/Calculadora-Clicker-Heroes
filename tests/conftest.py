import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app  # noqa: E402
from app.services.codec import encode_save  # noqa: E402


SAMPLE_SAVE = {
    "heroCollection": {"heroes": {
        str(i): {"id": i, "level": 120 if i <= 21 else 0,
                 "epicLevel": 3 if i == 5 else 0, "locked": False}
        for i in range(1, 55)
    }},
    "ancients": {"ancients": {
        "5": {"id": 5, "level": 300, "spentHeroSouls": "45150"},
        "4": {"id": 4, "level": 280, "spentHeroSouls": "39340"},
    }},
    "outsiders": {"outsiders": {
        "3": {"id": 3, "level": 40, "spentAncientSouls": 40},
        "5": {"id": 5, "level": 15, "spentAncientSouls": 120},
    }},
    "heroSouls": "250000",
    "heroSoulsSpent": "84490",
    "ancientSoulsTotal": 1100,
    "highestFinishedZonePersist": 4,
    "transcendentHighestFinishedZone": 101027,
    "numberOfTranscensions": 5,
    "gold": "4288",
    "rubies": 61,
}


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    game = tmp_path / "game_export"
    game.mkdir()
    (game / "clickerHero_test.txt").write_text(encode_save(SAMPLE_SAVE), encoding="utf-8")
    monkeypatch.setenv("CH_SAVE_FOLDER", str(game))

    application = create_app("config.DevelopmentConfig")
    application.config["GAME_SAVE_FOLDER"] = str(game)
    application.config["TESTING"] = True
    return application


@pytest.fixture()
def client(app):
    with app.app_context():
        c = app.test_client()
        c.get("/")  # importa e decodifica o save
        yield c
