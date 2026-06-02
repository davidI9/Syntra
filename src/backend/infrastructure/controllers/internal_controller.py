from fastapi import HTTPException, Header
from infrastructure.controllers.schemas import ContextItemsRequest, ContextChunksResponse
from domain.repositories.context_repository import ContextRepository


def setup_internal_routes(app):
    """Configurar rutas internas (solo para n8n)"""

    @app.post("/api/internal/context-chunks", response_model=ContextChunksResponse)
    async def save_context_chunks(
        request: ContextItemsRequest,
        x_webhook_secret: str | None = Header(default=None, alias="X-Webhook-Secret"),
    ):
        """
        Endpoint interno para que n8n guarde JSONs de contexto.
        No expuesto al frontend.
        """
        expected_secret = getattr(app.state.settings, "n8n_webhook_secret", None)
        if not expected_secret or x_webhook_secret != expected_secret:
            raise HTTPException(status_code=401, detail="Secret inválido")

        # Guardar chunks
        try:
            context_repo: ContextRepository = app.state.context_repo
            count = await context_repo.save_chunks_batch([item.model_dump() for item in request.items])
            return ContextChunksResponse(inserted=count)
        except Exception as e:
            print(f"Error guardando chunks: {e}")
            raise HTTPException(status_code=500, detail="Error al guardar chunks")

    @app.get("/api/internal/project/{project_id}")
    async def get_project_refresh_token(
        project_id: str,
        x_internal_secret: str | None = Header(default=None, alias="X-Internal-Secret"),
    ):
        """
        Endpoint interno para n8n: recupera el refresh_token (desencriptado) de Google Drive.
        Solo accesible desde n8n con X-Internal-Secret.
        
        Response:
        {
            "project_id": "uuid",
            "gdrive_refresh_token": "string (desencriptado)",
            "gdrive_connected": true/false
        }
        """
        expected_secret = getattr(app.state.settings, "internal_secret", None)
        if not expected_secret or x_internal_secret != expected_secret:
            raise HTTPException(status_code=401, detail="Secret inválido")

        try:
            project_repo = app.state.project_repo
            project = await project_repo.find_by_id(project_id)
            
            if not project:
                raise HTTPException(status_code=404, detail="Proyecto no encontrado")
            
            # Si no tiene refresh_token, retornar error
            if not project.gdrive_refresh_token:
                raise HTTPException(
                    status_code=400,
                    detail="Google Drive no está conectado para este proyecto"
                )
            
            # Desencriptar refresh_token
            from cryptography.fernet import Fernet
            settings = app.state.settings
            encryption_key = settings.encryption_key.encode() if isinstance(settings.encryption_key, str) else settings.encryption_key
            cipher = Fernet(encryption_key)
            
            try:
                decrypted_token = cipher.decrypt(project.gdrive_refresh_token.encode()).decode()
            except Exception as e:
                raise HTTPException(
                    status_code=500,
                    detail=f"Error desencriptando token: {str(e)}"
                )
            
            return {
                "project_id": project_id,
                "gdrive_refresh_token": decrypted_token,
                "gdrive_connected": project.gdrive_refresh_token is not None,
            }
        
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")
