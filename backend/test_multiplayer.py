import os, uuid
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
from fastapi.testclient import TestClient
from main import app

def until(ws, kind):
    while True:
        d = ws.receive_json()
        if d["type"] == kind: return d

def player(c):
    n = "u" + uuid.uuid4().hex[:8]
    t = c.post("/register", json={"username": n, "email": n+"@example.com", "password": "password123", "confirm": "password123"}).json()["token"]
    return n, t

def play(first):
    with TestClient(app) as c:
        (an, at), (bn, bt) = player(c), player(c)
        with c.websocket_connect("/ws") as a, c.websocket_connect("/ws") as b:
            a.send_json({"token": at}); until(a, "online")
            b.send_json({"token": bt}); until(b, "online")
            a.send_json({"type": first}); w = until(a, "waiting")
            b.send_json({"type": "find"} if first == "find" else {"type": "join", "code": w["code"]})
            s, t = until(a, "state"), until(b, "state")
            x, o = (a, b) if s["you"] == "X" else (b, a)
            for ws, i in zip([x, o, x, o, x], [0, 3, 1, 4, 2]):
                ws.send_json({"type": "move", "square": i})
                end, _ = until(x, "state"), until(o, "state")
            assert end["over"] == "X"
            rows = c.get("/leaderboard", headers={"Authorization": "Bearer " + at}).json()
            elos = sorted(r["elo"] for r in rows if r["name"] in (an, bn))
            assert elos == ([984, 1016] if first == "find" else [1000, 1000])

def test_ranked(): play("find")
def test_friend_room(): play("create")

def test_history_replay_password():
    with TestClient(app) as c:
        n, t = player(c); h = {"Authorization": "Bearer " + t}
        g = c.post("/games", json={"level": "easy", "mark": "X"}, headers=h).json()
        while not g["result"]:
            g = c.post(f"/games/{g['id']}/move", json={"square": g["board"].index(".")}, headers=h).json()
        row = c.get("/history", headers=h).json()[0]
        assert row["ended"] and c.get(f"/replay/ai/{row['id']}", headers=h).status_code == 200
        other = {"Authorization": "Bearer " + player(c)[1]}
        assert c.get(f"/replay/ai/{row['id']}", headers=other).status_code == 404
        assert c.post("/password", json={"old": "password123", "new": "newpassword1"}, headers=h).status_code == 200
        assert c.post("/login", json={"identifier": n, "password": "newpassword1"}).status_code == 200
