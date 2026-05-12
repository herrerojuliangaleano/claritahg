from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from .config import settings, cors_list
from .db_init import init_db
from .routers import auth, admin, catalogs, operation, hr, google, system

APP_VERSION = "0.1.3-fase0-deploy"

init_db()

app = FastAPI(title=settings.app_name, version=APP_VERSION)

if settings.cors_allow_all:
    allow_origins = ["*"]
    allow_credentials = False
else:
    allow_origins = cors_list()
    allow_credentials = True

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def app_enabled_guard(request: Request, call_next):
    # /health debe seguir disponible aunque se apague la app operativamente.
    if not settings.app_enabled and request.url.path not in {"/", "/health", "/api/system/health"}:
        return JSONResponse(
            status_code=503,
            content={"ok": False, "detail": "La app está desactivada por configuración APP_ENABLED=false"},
        )
    return await call_next(request)

app.include_router(auth.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(catalogs.router, prefix="/api")
app.include_router(operation.router, prefix="/api")
app.include_router(hr.router, prefix="/api")
app.include_router(google.router, prefix="/api")
app.include_router(system.router, prefix="/api")

@app.get("/")
def root():
    return {
        "ok": True,
        "app": settings.app_name,
        "version": APP_VERSION,
        "enabled": settings.app_enabled,
        "docs": "/docs",
        "api": "/api",
        "public_backend_url": settings.public_backend_url,
    }

@app.get("/health")
def health():
    return {
        "ok": True,
        "app": settings.app_name,
        "version": APP_VERSION,
        "env": settings.env,
        "enabled": settings.app_enabled,
        "public_backend_url": settings.public_backend_url,
    }
