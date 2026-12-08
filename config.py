"""Configuración de la aplicación. Los valores sensibles se leen de variables de entorno (archivo .env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
(BASE_DIR / "instance").mkdir(exist_ok=True)

# Datos de la tienda (visibles en el encabezado, la página de tiendas y el pie de página)
TIENDA = {
    "nombre": "Librería Pangea",
    "lema": "La mejor variedad en libros",
    "descripcion": "Libros universitarios y técnicos para estudiantes de universidades, institutos superiores y tecnológicos.",
    "whatsapp_principal": os.environ.get("WHATSAPP_PRINCIPAL", "59170197001"),
    "whatsapp_secundario": os.environ.get("WHATSAPP_SECUNDARIO", "59169981070"),
    "instagram": "https://www.instagram.com/LIBRERIA_PANGEA",
    "facebook_busqueda": "https://www.facebook.com/search/top?q=LIBRERIA%20PANGEA",
    "tiendas": [
        {
            "nombre": "Sucursal El Alto",
            "direccion": "Av. Sucre B, esq. calle 8 Nº 666",
            "referencia": "Villa Esperanza, frente a la Facultad de Derecho de la UPEA, El Alto",
            "es_proyecto": True,
        },
        {
            "nombre": "Tienda Obispo Cárdenas",
            "direccion": "Calle Obispo Cárdenas Nº 420, esq. Bueno",
            "referencia": "Lado Príncipe de Paz",
            "es_proyecto": False,
        },
    ],
}


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "cambie-esta-clave-en-produccion")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'pangea.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 horas

    # Reglas de seguridad (sección 17.4 del documento)
    MAX_INTENTOS_FALLIDOS = 5
    MINUTOS_BLOQUEO = 15
    MAX_LIBROS_DESTACADOS = 6
    MAX_CATEGORIAS_DESTACADAS = 3

    # Inicio de sesión con Google (opcional; requiere credenciales de Google Cloud, gratuitas)
    GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    WTF_CSRF_ENABLED = False
    GOOGLE_CLIENT_ID = ""
