from fastapi import APIRouter, HTTPException, Request
from application.command.validate_key_command import ValidateKeyCommand
from application.handlers.validate_key_handler import ValidateKeyHandler
from infrastructure.controllers.schemas import (
    ValidateKeyRequest,
    ValidateKeyResponse,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def setup_auth_routes(app):
    """Configurar rutas de autenticación"""

    @app.post("/api/auth/validate-key", response_model=ValidateKeyResponse)
    async def validate_key(request: Request, payload: ValidateKeyRequest):
        """Validar clave de acceso"""
        handler: ValidateKeyHandler = request.app.state.validate_key_handler
        command = ValidateKeyCommand(key=payload.key)
        result = await handler.handle(command)

        if not result.get("valid"):
            raise HTTPException(
                status_code=401,
                detail=result.get("message", "Clave inválida"),
            )

        return ValidateKeyResponse(
            valid=True,
            message=result["message"],
            session_token=result["session_token"],
        )
