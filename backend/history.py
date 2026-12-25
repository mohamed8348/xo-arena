import json, time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import ForeignKey, select, or_
from sqlalchemy.orm import Mapped, mapped_column, Session
from engine import analyse
from main import Base, User, Game, db_engine, db, current, ph
from multiplayer import MatchRow

class GameTime(Base):  # separate table, so the existing games table is never altered
    __tablename__ = "game_times"
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id"), primary_key=True)
    ended: Mapped[float] = mapped_column(default=time.time)
Base.metadata.create_all(db_engine)

router = APIRouter()

def records(u, s):
    out = []
    for g in s.scalars(select(Game).where(Game.user_id == u.id, Game.result.is_not(None))):
        t = s.get(GameTime, g.id)
        out.append(dict(kind="ai", id=g.id, mode="ai", opponent=f"AI ({g.level})", mark=g.mark, result=g.result,
                        ended=t.ended if t else None, elo=None, moves=json.loads(g.moves)))
    for m in s.scalars(select(MatchRow).where(or_(MatchRow.x_id == u.id, MatchRow.o_id == u.id))):
        mark = "X" if m.x_id == u.id else "O"
        foe = s.get(User, m.o_id if mark == "X" else m.x_id).username
        out.append(dict(kind="match", id=m.id, mode="ranked" if m.ranked else "friend", opponent=foe, mark=mark,
                        result="draw" if m.winner == "draw" else "win" if m.winner == mark else "loss",
                        ended=m.ended, elo=(m.x_elo if mark == "X" else m.o_elo) if m.ranked else None,
                        moves=json.loads(m.moves)))
    for r in out:
        r["report"] = analyse(r["moves"], r["mark"])
    return sorted(out, key=lambda r: (r["ended"] or 0, r["id"]))

@router.get("/history")
def history(u=Depends(current), s: Session = Depends(db)):
    return records(u, s)

@router.get("/replay/{kind}/{rid}")
def replay(kind: str, rid: int, u=Depends(current), s: Session = Depends(db)):
    r = next((r for r in records(u, s) if r["kind"] == kind and r["id"] == rid), None)
    if not r:
        raise HTTPException(404, "Match not found.")
    return r

class Password(BaseModel):
    old: str
    new: str = Field(min_length=8, max_length=128)

@router.post("/password")
def password(d: Password, u=Depends(current), s: Session = Depends(db)):
    try:
        ph.verify(u.password, d.old)
    except VerifyMismatchError:
        raise HTTPException(400, "Current password is wrong.")
    u.password = ph.hash(d.new); s.commit()
    return {"ok": True}
