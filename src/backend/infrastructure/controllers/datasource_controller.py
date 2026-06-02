from fastapi import APIRouter, HTTPException, Request, UploadFile, File, Form
from application.command.add_gdrive_source_command import AddGdriveSourceCommand
from application.command.add_gmaps_source_command import AddGmapsSourceCommand
from application.command.add_document_source_command import AddDocumentSourceCommand
from application.handlers.add_gdrive_source_handler import AddGdriveSourceHandler
from application.handlers.add_gmaps_source_handler import AddGmapsSourceHandler
from application.handlers.add_document_source_handler import AddDocumentSourceHandler
from infrastructure.controllers.schemas import (
    DataSourceResponse,
    DocumentUploadResponse,
    SaveGdriveCredentialsRequest,
    SaveGdriveCredentialsResponse,
    GdriveCredentialsResponse,
)
from infrastructure.controllers.auth_middleware import AuthMiddleware
from domain.repositories.project_repository import ProjectRepository
from domain.repositories.context_repository import ContextRepository
from infrastructure.persistence.mongo_google_drive_credentials_repository import MongoGoogleDriveCredentialsRepository
from domain.models.context_chunk import ContextChunk
from datetime import datetime
import traceback


def setup_datasource_routes(app):
    """Configurar rutas de fuentes de datos"""

    @app.post("/api/datasources/gdrive", response_model=DataSourceResponse)
    async def add_gdrive_source(request: Request):
        """Agregar Google Drive como fuente"""
        # Validar sesión
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        command_data = await request.json()
        gdrive_handler: AddGdriveSourceHandler = request.app.state.gdrive_handler

        command = AddGdriveSourceCommand(
            project_id=command_data.get("project_id"),
            client_id=command_data.get("client_id"),
            client_secret=command_data.get("client_secret"),
        )

        result = await gdrive_handler.handle(command)

        return DataSourceResponse(
            status=result.get("status"),
            message=result.get("message"),
        )

    @app.post("/api/datasources/gdrive/credentials", response_model=SaveGdriveCredentialsResponse)
    async def save_gdrive_credentials(request: Request, payload: SaveGdriveCredentialsRequest):
        """Guardar credenciales de Google Drive para el usuario autenticado"""
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        repo: MongoGoogleDriveCredentialsRepository = request.app.state.gdrive_credentials_repo
        await repo.upsert_for_api_key(
            api_key_hash=session.get("key_hash"),
            client_id=payload.client_id,
            client_secret=payload.client_secret,
        )

        return SaveGdriveCredentialsResponse(success=True, message="Credenciales guardadas correctamente")

    @app.get("/api/datasources/gdrive/credentials", response_model=GdriveCredentialsResponse)
    async def get_gdrive_credentials(request: Request):
        """Recuperar credenciales de Google Drive del usuario autenticado"""
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        repo: MongoGoogleDriveCredentialsRepository = request.app.state.gdrive_credentials_repo
        credentials = await repo.get_by_api_key(session.get("key_hash"))
        if not credentials:
            return GdriveCredentialsResponse(connected=False, client_id=None)

        return GdriveCredentialsResponse(connected=True, client_id=credentials.client_id)

    @app.post("/api/datasources/gdrive/import", response_model=DataSourceResponse)
    async def import_gdrive_sources(request: Request):
        """
        Disparar importación de Google Drive usando OAuth2.
        Llama al webhook de n8n con el project_id.
        """
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        project_repo: ProjectRepository = request.app.state.project_repo

        command_data = await request.json()
        project_id = command_data.get("project_id")
        if not project_id:
            raise HTTPException(status_code=400, detail="project_id es requerido")

        project = await project_repo.find_by_id(project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        if project.api_key_used != session.get("key_hash"):
            raise HTTPException(status_code=403, detail="No autorizado")

        # Verificar que Google Drive está conectado
        if not project.gdrive_refresh_token:
            raise HTTPException(status_code=400, detail="Google Drive no está conectado para este proyecto")

        # Llamar al webhook de n8n
        settings = request.app.state.settings
        n8n_webhook_url = settings.n8n_gdrive_webhook_url
        n8n_secret = settings.n8n_webhook_secret

        if not n8n_webhook_url:
            raise HTTPException(status_code=500, detail="Webhook de n8n no configurado")

        try:
            import httpx
            # Respetar la configuración que permite omitir la verificación TLS
            skip_verify = bool(getattr(settings, "n8n_skip_tls_verify", False))
            verify_flag = False if skip_verify else True
            async with httpx.AsyncClient(timeout=30, verify=verify_flag) as client:
                response = await client.post(
                    n8n_webhook_url,
                    json={"project_id": project_id},
                    headers={"X-Webhook-Secret": n8n_secret},
                )
                if response.status_code not in [200, 202, 204]:
                    # Registrar y devolver error genérico
                    print("Error en webhook de n8n:", response.status_code, response.text)
                    raise HTTPException(
                        status_code=500,
                        detail="Error en webhook de n8n. Revisa los logs del servidor."
                    )
        except httpx.RequestError as e:
            print("RequestError llamando a n8n:", str(e))
            traceback.print_exc()
            raise HTTPException(status_code=500, detail="Error de red al conectar con n8n. Revisa los logs del servidor.")
        except Exception as e:
            print("Excepción en import_gdrive_sources:")
            traceback.print_exc()
            raise HTTPException(status_code=500, detail="Error interno al iniciar importación. Revisa los logs del servidor.")

        return DataSourceResponse(
            status="processing",
            message="Importación de Google Drive iniciada. Se añadirán los documentos pronto."
        )

    @app.post("/api/datasources/gmaps", response_model=DataSourceResponse)
    async def add_gmaps_source(request: Request):
        """Agregar Google Maps como fuente"""
        # Validar sesión
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        command_data = await request.json()
        gmaps_handler: AddGmapsSourceHandler = request.app.state.gmaps_handler

        command = AddGmapsSourceCommand(
            project_id=command_data.get("project_id"),
            maps_url=command_data.get("maps_url"),
        )

        result = await gmaps_handler.handle(command)

        if not result.get("success") and "status_code" in result:
            raise HTTPException(
                status_code=result.get("status_code", 400),
                detail=result.get("error", "Error"),
            )

        return DataSourceResponse(
            status=result.get("status"),
            message=result.get("message"),
        )

    @app.post("/api/datasources/document", response_model=DocumentUploadResponse)
    async def add_document_source(
        request: Request,
        project_id: str = Form(...),
        file: UploadFile = File(...),
    ):
        """Subir documento como fuente"""
        # Validar sesión
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        # Validar extensión
        allowed_extensions = [".pdf", ".docx", ".txt", ".md"]
        filename_lower = file.filename.lower()
        if not any(filename_lower.endswith(ext) for ext in allowed_extensions):
            raise HTTPException(
                status_code=400,
                detail=f"Tipo de archivo no soportado. Usa: {', '.join(allowed_extensions)}",
            )

        # Validar tamaño (10 MB)
        content = await file.read()
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="Archivo demasiado grande")

        document_handler: AddDocumentSourceHandler = request.app.state.document_handler

        command = AddDocumentSourceCommand(
            project_id=project_id,
            file_content=content,
            filename=file.filename,
        )

        result = await document_handler.handle(command)

        if not result.get("success"):
            status_code = result.get("status_code", 500)
            raise HTTPException(
                status_code=status_code,
                detail=result.get("error", "Error al procesar documento"),
            )

        return DocumentUploadResponse(
            success=True,
            chunks_saved=result.get("chunks_saved", 0),
            message=result.get("message", "Documento procesado"),
        )
