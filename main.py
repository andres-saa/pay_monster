import logging
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from config import EPAYCO_PRIVATE_KEY, EPAYCO_PUBLIC_KEY
from epayco_client import create_checkout_session, get_apify_token
from logger import log_event, setup_logging
from schemas import SessionCreateRequest

log = setup_logging()

app = FastAPI(
    title="Epayco API",
    description="API con FastAPI - ePayco Smart Checkout",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Registra cada request/response en logs/epayco.json."""
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    log_event(
        log,
        logging.INFO if response.status_code < 400 else logging.WARNING,
        f"{request.method} {request.url.path} -> {response.status_code}",
        extra_data={
            "method": request.method,
            "path": request.url.path,
            "query": str(request.query_params) or None,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response


@app.get("/")
def read_root():
    return {"message": "Bienvenido a la API", "docs": "/docs"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


# --- ePayco Apify (según https://docs.epayco.com/docs/checkout-implementacion) ---


@app.post("/api/login")
async def api_login():
    """
    Autenticación con Apify. Devuelve el token JWT para usar en creación de sesiones.
    Usa EPAYCO_PUBLIC_KEY y EPAYCO_PRIVATE_KEY del entorno.
    """
    if not EPAYCO_PUBLIC_KEY or not EPAYCO_PRIVATE_KEY:
        raise HTTPException(
            status_code=500,
            detail="Configura EPAYCO_PUBLIC_KEY y EPAYCO_PRIVATE_KEY en el entorno",
        )
    try:
        log_event(log, logging.INFO, "api_login: solicitando token Apify", extra_data={"path": "/api/login"})
        token = await get_apify_token(EPAYCO_PUBLIC_KEY, EPAYCO_PRIVATE_KEY)
        log_event(log, logging.INFO, "api_login: token obtenido", extra_data={"path": "/api/login", "token_preview": f"{token[:20]}..." if len(token) > 20 else "***"})
        return {"token": token}
    except Exception as e:
        log_event(log, logging.ERROR, f"api_login: error Apify - {e}", extra_data={"path": "/api/login", "error": str(e)})
        raise HTTPException(status_code=502, detail=f"Error con Apify: {str(e)}")


@app.post("/api/payment/session/create")
async def payment_session_create(body: SessionCreateRequest):
    """
    Crea una sesión de ePayco Smart Checkout.
    Devuelve sessionId y token para inicializar el checkout en el frontend.
    """
    if not EPAYCO_PUBLIC_KEY or not EPAYCO_PRIVATE_KEY:
        raise HTTPException(
            status_code=500,
            detail="Configura EPAYCO_PUBLIC_KEY y EPAYCO_PRIVATE_KEY en el entorno",
        )
    payload = body.model_dump(by_alias=True, exclude_none=True)
    try:
        log_event(log, logging.INFO, "payment_session_create: creando sesión ePayco", extra_data={"path": "/api/payment/session/create", "payload": payload})
        result = await create_checkout_session(
            EPAYCO_PUBLIC_KEY,
            EPAYCO_PRIVATE_KEY,
            payload,
        )
        log_event(log, logging.INFO, "payment_session_create: sesión creada", extra_data={"path": "/api/payment/session/create", "success": result.get("success"), "session_id": result.get("data", {}).get("sessionId")})
        return result
    except Exception as e:
        log_event(log, logging.ERROR, f"payment_session_create: error - {e}", extra_data={"path": "/api/payment/session/create", "error": str(e)})
        raise HTTPException(status_code=502, detail=f"Error creando sesión: {str(e)}")
