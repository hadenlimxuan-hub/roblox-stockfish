import subprocess
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class MoveReq(BaseModel):
    fen: str
    elo: int = 3500
    movetime: int = 350

@app.post("/bestmove")
def bestmove(req: MoveReq):
    p = subprocess.Popen(["/usr/games/stockfish"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    cmds = ["uci"]
    if req.elo < 3200:
        clamped_elo = max(1320, min(3190, req.elo))
        cmds.append("setoption name UCI_LimitStrength value true")
        cmds.append(f"setoption name UCI_Elo value {clamped_elo}")
    else:
        cmds.append("setoption name UCI_LimitStrength value false")
    cmds.append("isready")
    cmds.append(f"position fen {req.fen}")
    cmds.append(f"go movetime {min(req.movetime, 1500)}")
    p.stdin.write("\n".join(cmds) + "\n")
    p.stdin.flush()
    move = ""
    while True:
        line = p.stdout.readline()
        if line.startswith("bestmove"):
            move = line.split()[1]
            break
    p.kill()
    return {"bestmove": move}
