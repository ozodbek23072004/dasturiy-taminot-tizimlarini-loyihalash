"""Yagona admin uchun mustaqil FastAPI serveri."""

import asyncio
import fcntl
import os
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from telethon import errors

from app.config import DATA_DIR, Settings, get_settings, log
from app.domain.rate_limit import RateLimiter
from app.panel.account_routes import router as account_routes
from app.panel.knowledge import MAX_BYTES, parse
from app.panel.lead_routes import router as lead_routes
from app.panel.reports import CUTOFF
from app.panel.models import Phone, Policy, Question, Save, Secret
from app.panel.store import Store, private_file
from app.panel.telegram import Manager

STATIC = Path(__file__).parent / "static"
SESSION_TTL = 12 * 3600
MAX_REQUEST = 3 * MAX_BYTES // 2
MIN_PASSWORD = 12
COOKIE = "panel_admin"


class Access:
    """Faqat bitta admin sessiyasi va kirish urinishlari cheklovi."""

    def __init__(self, folder: Path) -> None:
        password = os.environ.get("PANEL_PASSWORD", "").encode()
        if not password:
            path = folder / "admin-password"
            password = private_file(path, secrets.token_urlsafe(20).encode())
            log.info("Admin paroli fayli: %s", path)
        if not MIN_PASSWORD <= len(password) <= 256:
            raise RuntimeError("PANEL_PASSWORD 12–256 bayt bo‘lishi kerak.")
        self.password = password
        self.token = ""
        self.until = 0.0
        self.attempts = RateLimiter(8, 40)
        self.codes = RateLimiter(4, 20)

    def login(self, value: str) -> str:
        """Yangi kirishda eski admin sessiyasini bekor qiladi."""
        if not self.attempts.allow():
            raise HTTPException(429, "Juda ko‘p urinish. Keyinroq qayta kiring.")
        if not secrets.compare_digest(self.password, value.encode()):
            self.attempts.record()
            raise HTTPException(401, "Admin paroli noto‘g‘ri.")
        self.attempts.reset()
        self.token = secrets.token_urlsafe()
        self.until = time.monotonic() + SESSION_TTL
        return self.token

    def require(self, request: Request) -> None:
        """Tasdiqlangan brauzer sessiyasini talab qiladi."""
        cookie = request.cookies.get(COOKIE, "")
        if time.monotonic() >= self.until or not secrets.compare_digest(cookie.encode(), self.token.encode()):
            raise HTTPException(401, "Panelga qayta kiring.")


def _error(status: int, detail: str) -> JSONResponse:
    return JSONResponse({"detail": detail}, status_code=status)


def _guards(app: FastAPI) -> None:
    @app.middleware("http")
    async def _protect(request: Request, call_next):
        if request.method != "GET":
            if request.headers.get("x-panel") != "1":
                return _error(403, "So‘rov rad etildi.")
            size = request.headers.get("content-length", "0" if request.method == "DELETE" else "")
            if not size.isdecimal() or int(size) > MAX_REQUEST:
                return _error(413, "Fayl hajmi 2 MB dan oshmasligi kerak.")
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def _invalid(request, exc):
        return _error(422, "Maydonlarni tekshiring. Bo‘sh qiymat yoki noto‘g‘ri format.")

    @app.exception_handler(errors.RPCError)
    async def _telegram(request, exc):
        if isinstance(exc, errors.FloodWaitError):
            return _error(429, f"Telegram cheklovi. {exc.seconds} soniyadan keyin qayta urinib ko‘ring.")
        if isinstance(exc, errors.PhoneNumberInvalidError):
            return _error(400, "Telefon raqami noto‘g‘ri.")
        return _error(400, "Telegram ulanishni rad etdi. Raqam va API sozlamalarini tekshiring.")

    @app.exception_handler(KeyError)
    async def _missing(request, exc):
        return _error(404, "Loyiha topilmadi.")

    @app.exception_handler(OSError)
    async def _network(request, exc):
        return _error(503, "Ulanish amalga oshmadi. Tarmoqni tekshirib, qayta urinib ko‘ring.")


def _auth_routes(app: FastAPI) -> None:
    @app.get("/")
    async def _index():
        return FileResponse(STATIC / "index.html")

    @app.get("/health")
    async def _health():
        return {"status": "ok"}

    @app.post("/login")
    async def _login(data: Secret, request: Request, response: Response):
        token = app.state.access.login(data.value)
        response.set_cookie(COOKIE, token, max_age=SESSION_TTL, httponly=True,
                            secure=request.url.scheme == "https", samesite="strict")
        return {"ok": True}

    @app.post("/logout", dependencies=[Depends(_admin)])
    async def _logout(response: Response):
        app.state.access.until = 0
        response.delete_cookie(COOKIE)
        manager = app.state.manager
        async with manager.lock:
            for token in list(manager.pending):
                await manager.cancel(token)
        return {"ok": True}


async def _admin(request: Request) -> None:
    request.app.state.access.require(request)


router = APIRouter(prefix="/panel", dependencies=[Depends(_admin)])


router.include_router(lead_routes)
router.include_router(account_routes)


@router.get("/state")
async def _state(request: Request):
    manager: Manager = request.app.state.manager
    policy = manager.store.policy()
    projects = manager.store.projects()
    models = [policy.model, manager.settings.ai_model, *manager.settings.ai_models,
              *(p.model for p in projects if p.model)]
    return {"policy": policy, "models": list(dict.fromkeys(models)), "ready": manager.ready(),
            "zone": manager.settings.tz_name, "cutoff": CUTOFF.strftime("%H:%M"),
            "projects": [manager.snapshot(p) for p in projects]}


@router.get("/models")
async def _models(request: Request):
    provider = request.app.state.manager.engine.provider
    try:
        models = await asyncio.wait_for(provider.models(), timeout=15)
    except Exception as exc:
        log.warning("Modellar: %s", type(exc).__name__)
        models = []
    if not models:
        raise HTTPException(502, "Ro‘yxat olinmadi. Model ID sini qo‘lda kiriting.")
    return {"models": models}


@router.put("/policy")
async def _policy(request: Request, policy: Policy):
    manager: Manager = request.app.state.manager
    manager.store.configure(policy)
    for worker in manager.workers.values():
        worker.reset_context()


@router.post("/begin")
async def _begin(request: Request, data: Phone):
    manager: Manager = request.app.state.manager
    limiter = request.app.state.access.codes
    async with manager.lock:
        if not limiter.allow():
            raise HTTPException(429, "Kod so‘rovlari limiti tugadi. Keyinroq takrorlang.")
        limiter.record()
        return {"ticket": await manager.begin(data)}


@router.post("/verify")
async def _verify(request: Request, data: Secret, ticket: str = Header()):
    manager: Manager = request.app.state.manager
    async with manager.lock:
        return await manager.verify(ticket, data.value)


@router.post("/cancel")
async def _cancel(request: Request, ticket: str = Header()):
    manager: Manager = request.app.state.manager
    async with manager.lock:
        await manager.cancel(ticket)


async def _chunks(data: Save):
    try:
        return await asyncio.to_thread(parse, data.file)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None


@router.post("/projects")
async def _create(request: Request, data: Save, ticket: str = Header()):
    manager: Manager = request.app.state.manager
    chunks = await _chunks(data)
    async with manager.lock:
        manager.create(ticket, data, chunks)


@router.put("/projects/{key}")
async def _edit(request: Request, key: str, data: Save):
    manager: Manager = request.app.state.manager
    chunks = await _chunks(data)
    async with manager.lock:
        project = manager.store.get(key)
        project.name, project.role, project.model = data.name, data.role, data.model
        if data.file:
            project.filename = data.file.name
        elif data.remove:
            project.filename, chunks = "", []
        manager.store.save(project, chunks)
        worker = manager.workers.get(key)
        if worker:
            worker.reset_context()


@router.post("/projects/{key}/power")
async def _power(request: Request, key: str, enabled: bool):
    manager: Manager = request.app.state.manager
    async with manager.lock:
        await manager.switch(key, enabled)


@router.delete("/projects/{key}")
async def _delete(request: Request, key: str):
    manager: Manager = request.app.state.manager
    async with manager.lock:
        return {"revoked": await manager.delete(key)}


@router.post("/projects/{key}/test")
async def _test(request: Request, key: str, data: Question):
    manager: Manager = request.app.state.manager
    project = manager.store.get(key)
    try:
        return {"answer": await manager.engine.reply(project, data.text, [])}
    except Exception as exc:
        log.warning("AI sinovi: %s", type(exc).__name__)
        raise HTTPException(502, "AI javob bermadi. Model, API kaliti va kvotani tekshiring.") from None


def create_panel(settings: Settings | None = None, folder: Path | None = None) -> FastAPI:
    """Boshqa jarayon bilan bir sessiyani ishlatmaydigan server yasaydi."""
    settings = settings or get_settings()
    folder = folder or DATA_DIR / "panel-data"

    @asynccontextmanager
    async def _lifespan(app: FastAPI):
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        folder.chmod(0o700)
        with (folder / "panel.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            app.state.access = Access(folder)
            store = Store(folder, settings.ai_model)
            manager = Manager(store, settings)
            app.state.manager = manager
            tasks = [asyncio.create_task(job) for job in
                     (manager.maintain(), manager.report_loop(), manager.post_loop(),
                      manager.followup_loop(), manager.exports.maintain())]
            try:
                yield
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                await manager.close()

    app = FastAPI(lifespan=_lifespan, openapi_url=None)
    app.mount("/static", StaticFiles(directory=STATIC))
    _guards(app)
    _auth_routes(app)
    app.include_router(router)
    return app


app = create_panel()
