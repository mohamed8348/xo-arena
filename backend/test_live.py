import time
import multiplayer
from fastapi.testclient import TestClient
from main import app
from test_multiplayer import player, until

def run(body):
    with TestClient(app) as c:
        at, bt = player(c)[1], player(c)[1]
        with c.websocket_connect("/ws") as a:
            a.send_json({"token": at}); until(a, "online")
            with c.websocket_connect("/ws") as b:
                b.send_json({"token": bt}); until(b, "online")
                a.send_json({"type": "create"}); code = until(a, "waiting")["code"]
                b.send_json({"type": "join", "code": code})
                s = until(a, "state"); until(b, "state")
                body(c, a, b, s, bt)

def test_resign_and_rematch():
    def body(c, a, b, s, bt):
        a.send_json({"type": "resign"})
        assert until(a, "state")["over"] != s["you"]; until(b, "state")
        a.send_json({"type": "rematch"}); b.send_json({"type": "rematch"})
        n = until(a, "state")
        assert n["over"] is None and n["you"] != s["you"]
    run(body)

def test_turn_timeout(monkeypatch):
    monkeypatch.setattr(multiplayer, "TURN", 1)
    run(lambda c, a, b, s, bt: None if until(a, "state")["over"] == "O" else (_ for _ in ()).throw(AssertionError()))

def test_reconnect_then_forfeit(monkeypatch):
    monkeypatch.setattr(multiplayer, "GRACE", 1)
    def body(c, a, b, s, bt):
        b.close(); until(a, "online")
        with c.websocket_connect("/ws") as again:
            again.send_json({"token": bt})
            assert until(again, "state")["over"] is None
        while not (end := until(a, "state"))["over"]:
            pass
        assert end["over"] == s["you"]
    run(body)
