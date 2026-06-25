from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

from app.core.config import settings
from app.api.v1 import api_router
from app.services.scheduler import scheduler

# Allowed source IPs for /metrics (Prometheus scraper, localhost, Docker bridge).
_METRICS_ALLOWED_IPS = {"127.0.0.1", "::1", "172.17.0.1", "prometheus"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(
    title="CertGuard API",
    description="Certificate Lifecycle Management SaaS",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://app.certguard.io"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instrument but do NOT expose via the default endpoint — we expose it
# manually below with an IP allowlist so Prometheus metrics are not public.
Instrumentator().instrument(app)


@app.get("/metrics", include_in_schema=False)
async def metrics(request: Request) -> Response:
    client_ip = request.client.host if request.client else ""
    if client_ip not in _METRICS_ALLOWED_IPS:
        # 404 rather than 403 so endpoint existence is not disclosed.
        return Response(status_code=404)
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "service": settings.APP_NAME}
