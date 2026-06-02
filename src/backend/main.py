import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pydantic_settings import BaseSettings

# Importar handlers
from application.handlers.validate_key_handler import ValidateKeyHandler
from application.handlers.register_contact_handler import RegisterContactHandler
from application.handlers.send_message_handler import SendMessageHandler
from application.handlers.add_gdrive_source_handler import AddGdriveSourceHandler
from application.handlers.add_gmaps_source_handler import AddGmapsSourceHandler
from application.handlers.add_document_source_handler import AddDocumentSourceHandler

# Importar repositorios
from infrastructure.persistence.mongo_project_repository import MongoProjectRepository
from infrastructure.persistence.mongo_context_repository import MongoContextRepository
from infrastructure.persistence.mongo_google_drive_credentials_repository import MongoGoogleDriveCredentialsRepository
from infrastructure.persistence.mongo_client import get_mongo_db, close_mongo_client

# Importar controllers
from infrastructure.controllers.auth_middleware import AuthMiddleware
from infrastructure.controllers.auth_controller import setup_auth_routes
from infrastructure.controllers.oauth_controller import setup_google_oauth_routes
from infrastructure.controllers.contact_controller import setup_contact_routes
from infrastructure.controllers.chat_controller import setup_chat_routes
from infrastructure.controllers.project_controller import setup_project_routes
from infrastructure.controllers.datasource_controller import setup_datasource_routes
from infrastructure.controllers.internal_controller import setup_internal_routes


class Settings(BaseSettings):
    """Configuración de la aplicación desde .env"""

    # MongoDB
    mongo_uri: str = "mongodb://mongo:27017"
    mongo_db_name: str = "chatbot_db"

    # n8n
    n8n_contact_webhook_url: str = "http://n8n:5678/webhook/contact"
    n8n_drive_webhook_url: str = ""
    n8n_gdrive_webhook_url: str = "http://n8n:5678/webhook/gdrive"
    n8n_gmaps_webhook_url: str = "http://n8n:5678/webhook/gmaps"

    # Seguridad
    n8n_webhook_secret: str = "super_secret_n8n_key_change_in_prod"
    internal_secret: str = "super_secret_internal_key_change_in_prod"

    # Opciones TLS para llamadas salientes a n8n (si usas n8n con certificado auto-firmado)
    # Setea N8N_SKIP_TLS_VERIFY=true en el .env para desactivar la verificación TLS
    n8n_skip_tls_verify: bool = False

    # IA - Gemini
    ai_key: str = ""
    ai_model: str = "gemini-2.5-flash"
    ai_max_tokens: int = 4096

    # Google OAuth2 (Drive)
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/auth/google/callback"
    
    # Cifrado de tokens
    encryption_key: str = ""  # Base64-encoded Fernet key
    
    # Frontend
    frontend_url: str = "http://localhost:5173"

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:80"

    # Backend
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields from .env


# Variables globales para ciclo de vida
mongo_client: AsyncIOMotorClient = None
db: AsyncIOMotorDatabase = None
settings = Settings()

# Handlers globales
validate_key_handler = None
register_contact_handler = None
send_message_handler = None
gdrive_handler = None
gmaps_handler = None
document_handler = None

# Repositorios globales
project_repo = None
context_repo = None
gdrive_credentials_repo = None

# Middleware
auth_middleware = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manejo del ciclo de vida: startup y shutdown"""
    global mongo_client, db, validate_key_handler, register_contact_handler
    global send_message_handler, gdrive_handler, gmaps_handler, document_handler
    global project_repo, context_repo, auth_middleware, gdrive_credentials_repo

    # Startup
    print("Iniciando aplicación...")

    # Conectar a MongoDB
    mongo_client = AsyncIOMotorClient(settings.mongo_uri)
    db = mongo_client[settings.mongo_db_name]
    print("✓ Conectado a MongoDB")

    # Inicializar repositorios
    project_repo = MongoProjectRepository(db)
    context_repo = MongoContextRepository(db)
    gdrive_credentials_repo = MongoGoogleDriveCredentialsRepository(db)
    print("✓ Repositorios inicializados")

    # Inicializar handlers
    validate_key_handler = ValidateKeyHandler(allowed_keys_path="allowed-keys.txt")
    auth_middleware = AuthMiddleware(validate_key_handler.get_session_store())

    register_contact_handler = RegisterContactHandler(
        n8n_webhook_url=settings.n8n_contact_webhook_url,
        webhook_secret=settings.n8n_webhook_secret,
    )

    send_message_handler = SendMessageHandler(
        project_repo=project_repo,
        context_repo=context_repo,
        gemini_api_key=settings.ai_key,
        gemini_model=settings.ai_model,
        max_tokens=settings.ai_max_tokens,
    )

    gdrive_handler = AddGdriveSourceHandler(
        n8n_webhook_url=settings.n8n_drive_webhook_url or settings.n8n_gdrive_webhook_url,
        webhook_secret=settings.n8n_webhook_secret,
    )

    gmaps_handler = AddGmapsSourceHandler(
        n8n_webhook_url=settings.n8n_gmaps_webhook_url,
        webhook_secret=settings.n8n_webhook_secret,
    )

    document_handler = AddDocumentSourceHandler(context_repo=context_repo)

    print("✓ Handlers inicializados")

    app.state.validate_key_handler = validate_key_handler
    app.state.register_contact_handler = register_contact_handler
    app.state.send_message_handler = send_message_handler
    app.state.gdrive_handler = gdrive_handler
    app.state.gmaps_handler = gmaps_handler
    app.state.document_handler = document_handler
    app.state.project_repo = project_repo
    app.state.context_repo = context_repo
    app.state.gdrive_credentials_repo = gdrive_credentials_repo
    app.state.auth_middleware = auth_middleware
    app.state.settings = settings

    yield

    # Shutdown
    print("Cerrando aplicación...")
    if mongo_client:
        mongo_client.close()
    print("✓ Desconectado de MongoDB")


def create_app() -> FastAPI:
    """Factory para crear la aplicación FastAPI"""
    app = FastAPI(
        title="Chatbot Platform API",
        description="API para chatbot IA con integración n8n",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS
    origins = settings.cors_origins.split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Health check
    @app.get("/health")
    async def health_check():
        return {
            "status": "ok",
            "mongo": "connected" if db is not None else "disconnected",
        }

    # Rutas de API
    setup_auth_routes(app)
    setup_google_oauth_routes(app)
    setup_contact_routes(app)
    setup_chat_routes(app)
    setup_project_routes(app)
    setup_datasource_routes(app)
    setup_internal_routes(app)

    # Montar archivos estáticos del frontend AL FINAL
    # Esto captura todo lo que no matchee las rutas anteriores
    import os
    frontend_dist = os.path.join(os.path.dirname(__file__), "frontend/dist")
    if os.path.exists(frontend_dist):
        app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="static")

    # Servir frontend estático
    frontend_path = "/app/frontend/dist"
    if os.path.exists(frontend_path):
        app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
        print(f"✓ Frontend montado desde {frontend_path}")

    return app


# Crear instancia de la aplicación
app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=settings.backend_host,
        port=settings.backend_port,
    )
