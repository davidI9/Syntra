from fastapi import APIRouter, HTTPException, Request
from application.command.register_contact_command import RegisterContactCommand
from application.handlers.register_contact_handler import RegisterContactHandler
from infrastructure.controllers.schemas import (
    RegisterContactRequest,
    RegisterContactResponse,
)

router = APIRouter(prefix="/api/contacts", tags=["contacts"])


def setup_contact_routes(app):
    """Configurar rutas de contactos"""

    @app.post("/api/contacts/register", response_model=RegisterContactResponse)
    async def register_contact(request: Request, payload: RegisterContactRequest):
        """Registrar contacto (lead)"""
        register_contact_handler: RegisterContactHandler = request.app.state.register_contact_handler
        command = RegisterContactCommand(
            full_name=payload.full_name,
            phone_number=payload.phone_number,
            email=payload.email,
            address=payload.address,
        )

        result = await register_contact_handler.handle(command)

        if not result.get("success"):
            raise HTTPException(
                status_code=502,
                detail=result.get("message", "Error al guardar los datos"),
            )

        return RegisterContactResponse(
            success=True,
            message=result["message"],
        )
