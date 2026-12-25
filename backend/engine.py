from functools import lru_cache
import random

LINES = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
other = lambda p: "O" if p == "X" else "X"
free = lambda b: [i for i, c in enumerate(b) if c == "."]
put = lambda b, i, p: b[:i] + p + b[i+1:]

def winner(b):
    for a, c, d in LINES:
        if b[a] != "." and b[a] == b[c] == b[d]:
            return b[a]
    return "draw" if "." not in b else None

@lru_cache(maxsize=None)
def score(b, p):
    """Value for p, who is to move. >0 win, 0 draw, <0 loss; faster wins score higher."""
    w = winner(b)
    if w:
        return 0 if w == "draw" else -(1 + len(free(b)))  # previous mover won
    return max(-score(put(b, i, p), other(p)) for i in free(b))

def wins(b, p):
    return [i for i in free(b) if winner(put(b, i, p)) == p]

def ai_move(b, p, level):
    if level == "easy" or (level == "medium" and random.random() < 0.4):
        return random.choice(free(b))
    s = {i: -score(put(b, i, p), other(p)) for i in free(b)}
    return random.choice([i for i in s if s[i] == max(s.values())])

sign = lambda x: (x > 0) - (x < 0)
name = lambda i: f"row {i//3+1}, column {i%3+1}"

def classify(b, i, p):
    s = {m: -score(put(b, m, p), other(p)) for m in free(b)}
    top = max(s.values())
    before, after = sign(top), sign(s[i])
    mine, theirs = wins(b, p), wins(b, other(p))
    forks = [m for m in free(b) if len(wins(put(b, m, p), p)) > 1]
    after_b = put(b, i, p)
    gave_fork = any(len(wins(put(after_b, m, other(p)), other(p))) > 1 for m in free(after_b))
    if mine and i not in mine:
        label, why = "Missed Winning Opportunity", "You could have won immediately."
    elif not mine and theirs and i not in theirs and after < before:
        label, why = "Missed Defensive Move", "You left your opponent's winning square open."
    elif after < before:
        label = "Critical Mistake" if after < 0 else "Inaccuracy"
        why = ("This allowed your opponent to create a fork." if gave_fork and after < 0
               else "You missed a winning fork." if forks and i not in forks
               else "This turned a drawn position into a lost one." if before == 0
               else "This gave up a winning position.")
    elif s[i] == top:
        label, why = "Optimal Move", "No move was better."
    else:
        label, why = "Good Move", "Same outcome, though a quicker route existed."
    return {"square": i, "label": label, "why": why, "preserved": after == before,
            "best": [name(m) for m in s if s[m] == top]}

def analyse(moves, player):
    b, p, out = "."*9, "X", []
    for n, i in enumerate(moves):
        if p == player:
            out.append({"turn": n+1, "played": name(i), **classify(b, i, p)})
        b, p = put(b, i, p), other(p)
    good = sum(m["preserved"] for m in out)
    counts = {}
    for m in out:
        counts[m["label"]] = counts.get(m["label"], 0) + 1
    tips = [t for k, t in [
        ("Missed Winning Opportunity", "Before each move, check for a line where you already have two."),
        ("Missed Defensive Move", "Next, check whether your opponent has two in a line and block it."),
        ("Critical Mistake", "Watch for forks. Take the centre or a corner early."),
        ("Inaccuracy", "When ahead, look for a move that makes two threats at once."),
    ] if k in counts] or ["Every move kept the best possible result."]
    return {"total": len(out), "counts": counts, "tips": tips, "moves": out,
            "accuracy": round(100*good/len(out), 1) if out else None}
