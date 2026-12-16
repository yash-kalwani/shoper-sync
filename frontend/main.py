import subprocess
import sys
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

FRONTEND_DIR = Path(__file__).resolve().parent
REPO_DIR = FRONTEND_DIR.parent
INWARDS_SCRIPT = REPO_DIR / "inwards.py"

app = FastAPI(title="Shoper Sync")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR / "static"), name="static")
templates = Jinja2Templates(directory=FRONTEND_DIR / "templates")

_inward_proc = None


class InwardStart(BaseModel):
    city: Literal["k", "c"]
    invoices: list[str] = Field(min_length=1)


@app.get("/")
def home():
    return RedirectResponse("/inward")


@app.get("/inward")
def inward(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="inward.html",
        context={"active": "inward"},
    )


@app.get("/reports")
def reports(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="reports.html",
        context={"active": "reports"},
    )


@app.post("/inward/start")
def start_inward(body: InwardStart):
    global _inward_proc
    invoices = [number.strip() for number in body.invoices if number.strip()]
    if not invoices:
        raise HTTPException(status_code=400, detail="Add at least one invoice number.")
    if not INWARDS_SCRIPT.is_file():
        raise HTTPException(status_code=500, detail="inwards.py not found.")
    if _inward_proc is not None and _inward_proc.poll() is None:
        raise HTTPException(status_code=409, detail="Inward is already running.")
    command = [sys.executable, str(INWARDS_SCRIPT), body.city, *invoices]
    _inward_proc = subprocess.Popen(command, cwd=str(REPO_DIR))
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("frontend.main:app", host="0.0.0.0", port=8080, reload=True, factory=False)
