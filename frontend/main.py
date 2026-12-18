import asyncio
import logging
import socket
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from zeroconf import IPVersion, ServiceInfo
from zeroconf.asyncio import AsyncZeroconf

from frontend.tls import ensure_certs

FRONTEND_DIR = Path(__file__).resolve().parent
REPO_DIR = FRONTEND_DIR.parent
INWARDS_SCRIPT = REPO_DIR / "inwards.py"
HOST = "0.0.0.0"
HTTPS_PORT = 9443
MDNS_HOSTNAME = "sainath.local"
logger = logging.getLogger("uvicorn.error")

_aiozc = None
_mdns_info = None


def _lan_ip() -> str | None:
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("8.8.8.8", 80))
        ip = probe.getsockname()[0]
    except OSError:
        return None
    finally:
        probe.close()
    if ip.startswith("127."):
        return None
    return ip


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _aiozc, _mdns_info
    ip = _lan_ip()
    if ip:
        try:
            _mdns_info = ServiceInfo(
                type_="_https._tcp.local.",
                name="Shoper Sync._https._tcp.local.",
                addresses=[socket.inet_aton(ip)],
                port=HTTPS_PORT,
                properties={"path": "/"},
                server=f"{MDNS_HOSTNAME}.",
            )
            _aiozc = AsyncZeroconf(ip_version=IPVersion.V4Only)
            await _aiozc.async_register_service(_mdns_info)
            logger.info(
                "LAN: https://%s:%s  (also https://%s:%s)",
                ip,
                HTTPS_PORT,
                MDNS_HOSTNAME,
                HTTPS_PORT,
            )
        except Exception:
            logger.exception("Could not advertise %s", MDNS_HOSTNAME)
            _aiozc = None
            _mdns_info = None
    else:
        logger.warning("No LAN address; %s was not advertised", MDNS_HOSTNAME)
    yield
    aiozc, info = _aiozc, _mdns_info
    _aiozc = None
    _mdns_info = None
    if aiozc and info:
        try:
            await asyncio.wait_for(aiozc.async_unregister_service(info), timeout=1.5)
        except Exception:
            pass
        try:
            await asyncio.wait_for(aiozc.async_close(), timeout=1.5)
        except Exception:
            pass


app = FastAPI(title="Shoper Sync", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=FRONTEND_DIR / "static"), name="static")
templates = Jinja2Templates(directory=FRONTEND_DIR / "templates")

_inward_proc = None


class InwardStart(BaseModel):
    city: Literal["k", "o"]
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


@app.get("/scan")
def scan(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="scan.html",
        context={"active": "scan"},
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

    lan_ip = _lan_ip()
    extra_ips = [lan_ip] if lan_ip else []
    cert_file, key_file = ensure_certs(MDNS_HOSTNAME, extra_ips)
    uvicorn.run(
        "frontend.main:app",
        host=HOST,
        port=HTTPS_PORT,
        reload=False,
        factory=False,
        ssl_certfile=str(cert_file),
        ssl_keyfile=str(key_file),
        timeout_keep_alive=5,
        timeout_graceful_shutdown=2,
    )
