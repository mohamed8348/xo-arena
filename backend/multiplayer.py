import asyncio, json, random, sqlite3, secrets, time, os
from contextlib import closing
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy import ForeignKey, select, inspect
from sqlalchemy.orm import Mapped, mapped_column, Session
import jwt
from engine import winner, analyse, other
from main import Base, User, db_engine, db, board, current, SECRET

TURN, GRACE = int(os.getenv("TURN_SECONDS", 30)), int(os.getenv("GRACE_SECONDS", 30))

# Back up a SQLite database once, before the new tables are first added
path = db_engine.url.database
if db_engine.name == "sqlite" and path and os.path.exists(path) and not inspect(db_engine).has_table("matches"):
    with closing(sqlite3.connect(path)) as a, closing(sqlite3.connect(f"{path}.bak-{int(time.time())}")) as b:
        a.backup(b)

class Rating(Base):
    __tablename__ = "ratings"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    elo: Mapped[int] = mapped_column(default=1000)
    wins: Mapped[int] = mapped_column(default=0)
    losses: Mapped[int] = mapped_column(default=0)
    draws: Mapped[int] = mapped_column(default=0)
class MatchRow(Base):
    __tablename__ = "matches"
    id: Mapped[int] = mapped_column(primary_key=True)
    x_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    o_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    ranked: Mapped[bool]
    moves: Mapped[str]
    winner: Mapped[str]
    x_elo: Mapped[int]  # rating after this match (history)
    o_elo: Mapped[int]
    ended: Mapped[float] = mapped_column(default=time.time)
Base.metadata.create_all(db_engine)  # only creates missing tables

router = APIRouter()
socks, queue, rooms, live = {}, [], {}, {}  # in memory: run ONE server process

def tier(e):
    return next((n for lim, n in [(1100,"Bronze"),(1300,"Silver"),(1500,"Gold"),(1700,"Platinum"),(1900,"Diamond")] if e < lim), "Champion")

def rating(s, uid):
    r = s.get(Rating, uid)
    if not r:
        r = Rating(user_id=uid, elo=1000, wins=0, losses=0, draws=0); s.add(r)
    return r

async def send(uid, **msg):
    ws = socks.get(uid)
    if ws:
        try: await ws.send_json(msg)
        except Exception: pass

class Match:
    def __init__(self, x, o, ranked):
        self.p, self.ranked, self.moves = {"X": x, "O": o}, ranked, []
        self.over, self.votes, self.grace, self.task = None, set(), {}, None
        with Session(db_engine) as s:
            self.info = {m: {"name": s.get(User, u).username, "elo": rating(s, u).elo} for m, u in self.p.items()}
            s.commit()
        for i in self.info.values(): i["rank"] = tier(i["elo"])
        live[x] = live[o] = self
        self.clock()
    def mark(self, uid):
        return "X" if self.p["X"] == uid else "O"
    def turn(self):
        return "XO"[len(self.moves) % 2]
    def clock(self):
        if self.task and self.task is not asyncio.current_task(): self.task.cancel()
        self.deadline = time.time() + TURN
        self.task = None if self.over else asyncio.create_task(self.expire(TURN, self.turn()))
    async def expire(self, secs, loser):
        await asyncio.sleep(secs)
        await self.end(other(loser))
    async def push(self):
        for m, uid in self.p.items():
            await send(uid, type="state", you=m, players=self.info, board=board(self.moves), turn=self.turn(),
                       ranked=self.ranked, over=self.over, seconds=max(0, int(self.deadline - time.time())),
                       report=analyse(self.moves, m) if self.over else None)
    async def end(self, result):
        if self.over: return
        with Session(db_engine) as s, s.begin():  # one transaction: match + ratings
            x, o = rating(s, self.p["X"]), rating(s, self.p["O"])
            if self.ranked:
                expected = 1 / (1 + 10 ** ((o.elo - x.elo) / 400))
                d = round(32 * ({"X": 1, "O": 0, "draw": 0.5}[result] - expected))
                x.elo += d; o.elo -= d
                for r, m in ((x, "X"), (o, "O")):
                    f = "draws" if result == "draw" else "wins" if result == m else "losses"
                    setattr(r, f, getattr(r, f) + 1)
            s.add(MatchRow(x_id=x.user_id, o_id=o.user_id, ranked=self.ranked, moves=json.dumps(self.moves),
                           winner=result, x_elo=x.elo, o_elo=o.elo))
            for m, r in (("X", x), ("O", o)):
                self.info[m].update(elo=r.elo, rank=tier(r.elo))
        self.over = result
        self.clock()
        await self.push()

async def handle(uid, d):
    m, kind = live.get(uid), d.get("type")
    busy = m and not m.over
    if kind in ("find", "create", "join") and not busy:
        if uid in queue: queue.remove(uid)
        for c in [c for c, u in rooms.items() if u == uid]: del rooms[c]
        live.pop(uid, None)
        if kind == "find":
            if queue:
                with Session(db_engine) as s:
                    elo = lambda u: rating(s, u).elo
                    foe = min(queue, key=lambda u: abs(elo(u) - elo(uid)))
                queue.remove(foe)
                await Match(*random.sample([uid, foe], 2), True).push()
            else:
                queue.append(uid); await send(uid, type="waiting")
        elif kind == "create":
            code = secrets.token_hex(3).upper(); rooms[code] = uid
            await send(uid, type="waiting", code=code)
        else:
            host = rooms.pop(str(d.get("code", "")).strip().upper(), None)
            if host: await Match(host, uid, False).push()
            else: await send(uid, type="error", message="No open room has that code.")
    elif kind == "cancel":
        if uid in queue: queue.remove(uid)
        for c in [c for c, u in rooms.items() if u == uid]: del rooms[c]
        await send(uid, type="idle")
    elif m and kind == "move" and not m.over:
        i = d.get("square")
        if m.mark(uid) == m.turn() and type(i) is int and 0 <= i <= 8 and board(m.moves)[i] == ".":
            m.moves.append(i)
            w = winner(board(m.moves))
            if w: await m.end(w)
            else: m.clock(); await m.push()
    elif m and kind == "resign" and not m.over:
        await m.end(other(m.mark(uid)))
    elif m and kind == "rematch" and m.over:
        m.votes.add(uid)
        foe = m.p[other(m.mark(uid))]
        if live.get(foe) is not m: await send(uid, type="error", message="Your opponent has left.")
        elif len(m.votes) == 2: await Match(m.p["O"], m.p["X"], False).push()  # rematches are unranked
        else: await send(foe, type="error", message="Your opponent wants a rematch.")

@router.websocket("/ws")
async def socket(ws: WebSocket):
    await ws.accept()
    try:
        uid = jwt.decode((await ws.receive_json())["token"], SECRET, algorithms=["HS256"])["sub"]
    except Exception:
        return await ws.close(code=4401)
    old, socks[uid] = socks.get(uid), ws
    if old:
        try: await old.close(code=4000)
        except Exception: pass
    m = live.get(uid)
    if m:
        if uid in m.grace: m.grace.pop(uid).cancel()
        await m.push()
    for u in list(socks): await send(u, type="online", count=len(socks))
    try:
        while True:
            d = await ws.receive_json()
            if isinstance(d, dict): await handle(uid, d)
    except (WebSocketDisconnect, ValueError, RuntimeError):
        pass
    finally:
        if socks.get(uid) is ws:
            del socks[uid]
            if uid in queue: queue.remove(uid)
            for c in [c for c, u in rooms.items() if u == uid]: del rooms[c]
            m = live.get(uid)
            if m and not m.over:
                m.grace[uid] = asyncio.create_task(m.expire(GRACE, m.mark(uid)))
            for u in list(socks): await send(u, type="online", count=len(socks))

@router.get("/leaderboard")
def leaderboard(u=Depends(current), s: Session = Depends(db)):
    rows = s.execute(select(User, Rating).outerjoin(Rating, Rating.user_id == User.id)).all()
    out = []
    for p, r in rows:
        w, l, d, e = (r.wins, r.losses, r.draws, r.elo) if r else (0, 0, 0, 1000)
        n = w + l + d
        out.append({"name": p.username, "elo": e, "rank": tier(e), "played": n, "wins": w, "losses": l,
                    "draws": d, "pct": round(100 * w / n) if n else 0, "me": p.id == u.id})
    out.sort(key=lambda x: (-x["elo"], x["name"]))
    return [{**x, "position": i + 1} for i, x in enumerate(out)]
