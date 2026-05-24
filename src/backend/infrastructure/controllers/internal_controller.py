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
