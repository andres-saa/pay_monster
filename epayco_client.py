"""
Cliente para la API Apify de ePayco.
Ref: https://docs.epayco.com/docs/checkout-implementacion
"""
import base64
import logging
from typing import Any

import httpx

_log = logging.getLogger("epayco")

APIFY_BASE = "https://apify.epayco.co"
APIFY_LOGIN = f"{APIFY_BASE}/login"
APIFY_SESSION_CREATE = f"{APIFY_BASE}/payment/session/create"


def _basic_auth(public_key: str, private_key: str) -> str:
    credentials = f"{public_key}:{private_key}"
    return base64.b64encode(credentials.encode()).decode()


async def get_apify_token(public_key: str, private_key: str) -> str:
    """
    Autenticación con Apify. Retorna el token JWT para firmar peticiones.
    """
    auth = _basic_auth(public_key, private_key)
    _log.info("Apify login: POST %s", APIFY_LOGIN, extra={"extra_data": {"action": "apify_login"}})
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            APIFY_LOGIN,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Basic {auth}",
            },
        )
        resp.raise_for_status()
        data = resp.json()
        # Algunas versiones de la API pueden devolver token, access_token o el token en otro campo
        token = None
        if isinstance(data, str):
            token = data
        elif isinstance(data, dict):
            token = data.get("token") or data.get("access_token") or data.get("data", {}).get("token")
        if not token:
            api_error = data.get("error") or data.get("message") if isinstance(data, dict) else None
            _log.error(
                "Apify login: respuesta sin token",
                extra={
                    "extra_data": {
                        "action": "apify_login",
                        "response_keys": list(data.keys()) if isinstance(data, dict) else "not_dict",
                        "status_code": resp.status_code,
                        "api_error": api_error,
                    }
                },
            )
            msg = f"Apify rechazó la autenticación: {api_error}" if api_error else "La API no devolvió token."
            msg += " Revisa EPAYCO_PUBLIC_KEY y EPAYCO_PRIVATE_KEY en .env (Dashboard ePayco → Configuración → Llaves secretas)."
            raise ValueError(msg)
        _log.info("Apify login OK", extra={"extra_data": {"action": "apify_login", "token_preview": f"{str(token)[:16]}..." if len(str(token)) > 16 else "***"}})
        return str(token)


async def create_checkout_session(
    public_key: str,
    private_key: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """
    Obtiene token Apify y crea la sesión de Smart Checkout.
    Retorna la respuesta cruda de ePayco (success, data.sessionId, etc.).
    """
    token = await get_apify_token(public_key, private_key)

    # ePayco espera camelCase en el body
    body = {**payload}
    if "checkout_version" in body:
        body["checkout_version"] = body.pop("checkout_version")

    _log.info("Creando sesión checkout", extra={"extra_data": {"action": "session_create", "url": APIFY_SESSION_CREATE, "body_keys": list(body.keys())}})
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            APIFY_SESSION_CREATE,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}",
            },
            json=body,
        )
        resp.raise_for_status()
        result = resp.json()
        _log.info(
            "Sesión checkout creada",
            extra={
                "extra_data": {
                    "action": "session_create",
                    "success": result.get("success"),
                    "session_id": result.get("data", {}).get("sessionId"),
                }
            },
        )
        return result
