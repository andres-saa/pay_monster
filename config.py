"""Configuración desde variables de entorno."""
import os

from dotenv import load_dotenv

load_dotenv()

EPAYCO_PUBLIC_KEY = os.getenv("EPAYCO_PUBLIC_KEY", "")
EPAYCO_PRIVATE_KEY = os.getenv("EPAYCO_PRIVATE_KEY", "")
