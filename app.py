import subprocess
import threading
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()
lock = threading.Lock()
sf = subprocess.Popen(
    ["/usr/games/stockfish"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
    bufsize=1,
)
sf.stdin.write("uci\nsetoption name Hash value 64\nisready\n")
sf.stdin.flush()
while True:
    if sf.stdout.readline().strip() == "readyok":
        break


class MoveReq(BaseModel):
    fen: str
    elo: int = 3500
    movetime: int = 900


class ReviewReq(BaseModel):
    fens: list[str]
    movetime: int = 160


@app.post("/bestmove")
def bestmove(req: MoveReq):
    with lock:
        if req.elo < 3200:
            clamped = max(1320, min(3190, req.elo))
            sf.stdin.write(
                f"setoption name UCI_LimitStrength value true\nsetoption name UCI_Elo value {clamped}\n"
            )
        else:
            sf.stdin.write("setoption name UCI_LimitStrength value false\n")
        sf.stdin.write(
            f"isready\nposition fen {req.fen}\ngo movetime {min(req.movetime, 1500)}\n"
        )
        sf.stdin.flush()
        move = ""
        score_type = "cp"
        score_val = 0
        while True:
            line = sf.stdout.readline()
            if " score cp " in line:
                parts = line.split()
                score_type = "cp"
                score_val = int(parts[parts.index("cp") + 1])
            elif " score mate " in line:
                parts = line.split()
                score_type = "mate"
                score_val = int(parts[parts.index("mate") + 1])
            if line.startswith("bestmove"):
                move = line.split()[1]
                break
        return {"bestmove": move, "scoreType": score_type, "score": score_val}


@app.post("/review")
def review(req: ReviewReq):
    results = []
    with lock:
        sf.stdin.write("setoption name UCI_LimitStrength value false\n")
        for fen in req.fens[:90]:
            sf.stdin.write(
                f"isready\nposition fen {fen}\ngo movetime {min(req.movetime, 250)}\n"
            )
            sf.stdin.flush()
            best = ""
            score_val = 0
            while True:
                line = sf.stdout.readline()
                if " score cp " in line:
                    parts = line.split()
                    score_val = int(parts[parts.index("cp") + 1])
                elif " score mate " in line:
                    parts = line.split()
                    m = int(parts[parts.index("mate") + 1])
                    score_val = 10000 if m > 0 else -10000
                if line.startswith("bestmove"):
                    best = line.split()[1]
                    break
            results.append({"bestmove": best, "score": score_val})
    return {"moves": results}
