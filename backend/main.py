import os, json, time, uuid
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, ForeignKey, select, update, or_, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from engine import winner, put, ai_move, analyse

SECRET = os.environ.get("JWT_SECRET") or uuid.uuid4().hex * 2  # set JWT_SECRET to survive restarts
URL = os.getenv("DATABASE_URL", "sqlite:///./xo.db").replace("postgres://", "postgresql://", 1).replace("postgresql://", "postgresql+psycopg2://", 1)
db_engine = create_engine(URL)
ph = PasswordHasher()

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username: Mapped[str] = mapped_column(String(20), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password: Mapped[str]
class Game(Base):
    __tablename__ = "games"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    level: Mapped[str]
    mark: Mapped[str]
    moves: Mapped[str] = mapped_column(default="[]")
    result: Mapped[str | None]
Base.metadata.create_all(db_engine)

app = FastAPI(title="XO Arena")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
                   allow_methods=["*"], allow_headers=["*"])

def db():
    with Session(db_engine) as s:
        yield s

def current(c=Depends(HTTPBearer()), s: Session = Depends(db)):
    try:
        uid = jwt.decode(c.credentials, SECRET, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        raise HTTPException(401, "Session expired. Log in again.")
    u = s.get(User, uid)
    if not u:
        raise HTTPException(401, "Account not found.")
    return u

def token(u):
    return {"token": jwt.encode({"sub": u.id, "exp": int(time.time()) + 86400}, SECRET, "HS256")}

class Register(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,20}$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm: str
class Login(BaseModel):
    identifier: str
    password: str
class NewGame(BaseModel):
    level: str = Field(pattern="^(easy|medium|hard)$")
    mark: str = Field(pattern="^[XO]$")
class Move(BaseModel):
    square: int = Field(ge=0, le=8)

@app.post("/register")
def register(d: Register, s: Session = Depends(db)):
    if d.password != d.confirm:
        raise HTTPException(400, "Passwords do not match.")
    name, email = d.username.lower(), d.email.lower()
    if s.scalar(select(User).where(User.username == name)):
        raise HTTPException(409, "That username is taken.")
    if s.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "That email is already registered.")
    u = User(username=name, email=email, password=ph.hash(d.password))
    s.add(u)
    try:
        s.commit()
    except IntegrityError:
        raise HTTPException(409, "Username or email is already registered.")
    return token(u)

@app.post("/login")
def login(d: Login, s: Session = Depends(db)):
    key = d.identifier.strip().lower()
    u = s.scalar(select(User).where(or_(User.username == key, User.email == key)))
    try:
        if u:
            ph.verify(u.password, d.password)
            return token(u)
    except VerifyMismatchError:
        pass
    raise HTTPException(401, "Wrong username, email or password.")

def board(moves):
    b = "." * 9
    for n, i in enumerate(moves):
        b = put(b, i, "XO"[n % 2])
    return b

def view(g):
    m = json.loads(g.moves)
    return {"id": g.id, "level": g.level, "mark": g.mark, "board": board(m), "result": g.result,
            "report": analyse(m, g.mark) if g.result else None}

def finish(g, moves):
    w = winner(board(moves))
    g.moves = json.dumps(moves)
    g.result = None if not w else "draw" if w == "draw" else "win" if w == g.mark else "loss"

@app.post("/games")
def new_game(d: NewGame, u=Depends(current), s: Session = Depends(db)):
    g = Game(user_id=u.id, level=d.level, mark=d.mark)
    finish(g, [ai_move("."*9, "X", d.level)] if d.mark == "O" else [])
    s.add(g); s.commit()
    return view(g)

@app.post("/games/{gid}/move")
def move(gid: int, d: Move, u=Depends(current), s: Session = Depends(db)):
    g = s.get(Game, gid)
    if not g or g.user_id != u.id:
        raise HTTPException(404, "Game not found.")
    old = g.moves
    m = json.loads(old)
    if g.result or board(m)[d.square] != ".":
        raise HTTPException(409, "That move is not allowed.")
    m.append(d.square)
    if not winner(board(m)):
        m.append(ai_move(board(m), "XO"[len(m) % 2], g.level))
    # reject a second request racing on the same position
    hit = s.execute(update(Game).where(Game.id == gid, Game.moves == old).values(moves=json.dumps(m)))
    if hit.rowcount != 1:
        raise HTTPException(409, "The board changed. Try again.")
    finish(g, m)
    if g.result:
        s.add(GameTime(game_id=gid))
    s.commit()
    return view(g)

@app.get("/me")
def me(u=Depends(current), s: Session = Depends(db)):
    rows = s.execute(select(Game.result, func.count()).where(Game.user_id == u.id, Game.result.is_not(None))
                     .group_by(Game.result)).all()
    st = {"win": 0, "loss": 0, "draw": 0, **dict(rows)}
    recent = s.scalars(select(Game).where(Game.user_id == u.id, Game.result.is_not(None))
                       .order_by(Game.id.desc()).limit(10)).all()
    return {"id": u.id, "username": u.username, "stats": st,
            "recent": [{"id": g.id, "level": g.level, "result": g.result,
                        "accuracy": analyse(json.loads(g.moves), g.mark)["accuracy"]} for g in recent]}

from multiplayer import router  # imported last: it uses the objects above
app.include_router(router)
from history import router as history_router, GameTime
app.include_router(history_router)
