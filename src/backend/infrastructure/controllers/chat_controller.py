from fastapi import APIRouter, HTTPException, Request
from application.command.send_message_command import SendMessageCommand
from application.handlers.send_message_handler import SendMessageHandler
from infrastructure.controllers.schemas import (
    SendMessageRequest,
    SendMessageResponse,
)
from infrastructure.controllers.auth_middleware import AuthMiddleware
import hashlib

router = APIRouter(prefix="/api/chat", tags=["chat"])


def setup_chat_routes(app):
    """Configurar rutas de chat"""

    @app.post("/api/chat/message", response_model=SendMessageResponse)
    async def send_message(request: Request, message_request: SendMessageRequest):
        """Enviar mensaje al chatbot IA"""
        # Validar sesión
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        # Ejecutar handler
        send_message_handler: SendMessageHandler = request.app.state.send_message_handler
        command = SendMessageCommand(
            project_id=message_request.project_id,
            message=message_request.message,
        )

        result = await send_message_handler.handle(command)

        if not result.get("success"):
            status_code = result.get("status_code", 500)
            raise HTTPException(
                status_code=status_code,
                detail=result.get("error", "Error al generar respuesta"),
            )

        return SendMessageResponse(
            response=result["response"],
            project_id=result["project_id"],
        )
