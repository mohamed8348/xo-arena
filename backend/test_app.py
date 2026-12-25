import os, uuid
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
from fastapi.testclient import TestClient
from engine import classify, ai_move, winner, put, free
from main import app

def test_analysis():
    assert classify("XX.OO....", 5, "X")["label"] == "Missed Winning Opportunity"
    assert classify("XX..O....", 8, "O")["label"] == "Missed Defensive Move"
    assert classify("XX.XO..O.", 2, "O")["preserved"]  # already lost: no blame

def test_hard_never_loses():
    def play(b, turn):
        if winner(b):
            assert winner(b) != "X"
        elif turn == "X":
            for i in free(b): play(put(b, i, "X"), "O")
        else:
            play(put(b, ai_move(b, "O", "hard"), "O"), "X")
    play("."*9, "X")

def test_api():
    c, n = TestClient(app), "u" + uuid.uuid4().hex[:8]
    d = {"username": n, "email": f"{n}@example.com", "password": "password123", "confirm": "password123"}
    h = {"Authorization": "Bearer " + c.post("/register", json=d).json()["token"]}
    assert c.post("/register", json=d).status_code == 409
    g = c.post("/games", json={"level": "hard", "mark": "X"}, headers=h).json()
    url = f"/games/{g['id']}/move"
    g = c.post(url, json={"square": 0}, headers=h).json()
    assert c.post(url, json={"square": 0}, headers=h).status_code == 409
    while not g["result"]:
        g = c.post(url, json={"square": g["board"].index(".")}, headers=h).json()
    assert g["report"]["total"] > 0
