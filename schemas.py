"""
Modelos Pydantic para ePayco Smart Checkout.
Ref: https://docs.epayco.com/docs/checkout-implementacion
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


# --- Billing (opcional) ---
class Billing(BaseModel):
    email: str | None = None
    name: str | None = None
    address: str | None = None
    typeDoc: str | None = None  # CC, NIT, CE
    numberDoc: str | None = None
    callingCode: str | None = None
    mobilePhone: str | None = None


# --- Split Payment (opcional) ---
class SplitReceiver(BaseModel):
    merchantId: int
    amount: float
    taxBase: float | None = None
    tax: float | None = None
    fee: float | None = None


class SplitPayment(BaseModel):
    type: Literal["percentage"] = "percentage"
    receivers: list[SplitReceiver]


# --- PSE Multicrédito (opcional) ---
class PSECredit(BaseModel):
    code: str
    amount: float
    companyIdentification: str


class PSEMultiCredit(BaseModel):
    serviceCode: str
    credits: list[PSECredit]


# --- Extras (opcional, extra1..extra11) ---
class Extras(BaseModel):
    extra1: str | None = None
    extra2: str | None = None
    extra3: str | None = None
    extra4: str | None = None
    extra5: str | None = None
    extra6: str | None = None
    extra7: str | None = None
    extra8: str | None = None
    extra9: str | None = None
    extra10: str | None = None
    extra11: str | None = None


# --- Configuración (opcional) ---
class SessionCreateRequest(BaseModel):
    """Cuerpo para crear sesión de Smart Checkout."""

    # Requeridos
    checkout_version: Literal["2"] = "2"
    name: str = Field(..., description="Nombre del comercio o tienda")
    currency: str = Field(..., description="Código de moneda (COP, USD)")
    amount: float = Field(..., gt=0, description="Monto total de la transacción")

    # Opcionales
    description: str | None = None
    lang: Literal["ES", "EN"] | None = None
    country: str | None = None
    taxBase: float | None = None
    tax: float | None = None
    taxIco: float | None = None
    response: str | None = None  # URL de respuesta post-pago
    confirmation: str | None = None  # URL webhook confirmación
    invoice: str | None = None

    # Configuración
    methodsDisable: list[str] | None = None
    method: Literal["POST", "GET"] | None = None
    dues: int | None = None
    noRedirectOnClose: bool | None = None
    forceResponse: bool | None = None
    uniqueTransactionPerBill: bool | None = None

    # Objetos opcionales (pse_multi_credit usa alias "PSEMultiCredit" para la API)
    splitPayment: SplitPayment | None = None
    pse_multi_credit: PSEMultiCredit | None = Field(None, alias="PSEMultiCredit")
    extras: Extras | None = None
    billing: Billing | None = None

    model_config = {"extra": "allow", "populate_by_name": True}


# Respuesta de login Apify
class LoginResponse(BaseModel):
    token: str


# Respuesta de creación de sesión
class SessionData(BaseModel):
    sessionId: str
    token: str


class SessionCreateResponse(BaseModel):
    success: bool
    titleResponse: str | None = None
    textResponse: str | None = None
    lastAction: str | None = None
    data: SessionData | None = None
