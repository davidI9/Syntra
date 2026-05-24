from fastapi import Request, HTTPException
from datetime import datetime


class AuthMiddleware:
    """Middleware para validar session tokens"""

    def __init__(self, session_store: dict):
        self.session_store = session_store

    async def verify_token(self, request: Request) -> dict:
        """
        Verificar token del header Authorization
        Retorna los datos de la sesión si es válida
        """
        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Token no proporcionado")

        token = auth_header.split(" ")[1]
        session = self.session_store.get(token)

        if not session:
            raise HTTPException(status_code=401, detail="Token inválido")

        # Verificar expiración
        if datetime.utcnow() > session["expires_at"]:
            del self.session_store[token]
            raise HTTPException(status_code=401, detail="Token expirado")

        return session
