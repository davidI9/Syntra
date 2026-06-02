"""
Controller para OAuth2 con Google Drive.
Maneja el flujo de autorización: start → Google redirect → callback → almacenamiento de refresh_token
"""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from urllib.parse import urlencode
import httpx
from datetime import datetime, timedelta
import uuid
import base64
import os

router = APIRouter(prefix="/api/auth", tags=["oauth"])

# Almacenamiento temporal de state_tokens (en producción usar Redis)
state_tokens_store = {}


def setup_google_oauth_routes(app):
    """Configurar rutas de OAuth2 con Google"""
    
    @app.get("/api/auth/google/start")
    async def start_google_auth(request: Request, project_id: str):
        """
        Inicia el flujo OAuth2 con Google.
        Retorna la URL a la que redirigir al usuario.
        
        Flujo:
        1. Frontend: GET /api/auth/google/start?project_id=xxx
        2. Backend: genera state_token, lo almacena, retorna URL de Google
        3. Frontend: abre URL en popup
        4. Usuario: autoriza en Google
        5. Google: redirige a /api/auth/google/callback
        """
        settings = request.app.state.settings
        project_repo = request.app.state.project_repo
        auth_middleware = request.app.state.auth_middleware
        
        # Obtener token de sesión de headers (Authorization: Bearer <token>)
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Token no proporcionado")
        
        session_token = auth_header.replace("Bearer ", "")
        
        # Validar que la sesión existe
        session_store = auth_middleware.session_store
        if session_token not in session_store:
            raise HTTPException(status_code=401, detail="Sesión inválida")
        
        # Validar que el proyecto existe
        project = await project_repo.find_by_id(project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        
        # Generar state_token (anti-CSRF)
        state_token = str(uuid.uuid4())
        state_tokens_store[state_token] = {
            "project_id": project_id,
            "expires_at": datetime.utcnow() + timedelta(minutes=10)
        }
        
        # Construir URL de autorización de Google
        google_auth_url = "https://accounts.google.com/o/oauth2/v2/auth"
        
        auth_params = {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.google_redirect_uri,
            "response_type": "code",
            "scope": "https://www.googleapis.com/auth/drive.readonly",
            "access_type": "offline",
            "prompt": "consent",
            "state": state_token,
        }
        
        auth_url = f"{google_auth_url}?{urlencode(auth_params)}"
        
        return {
            "auth_url": auth_url,
            "state_token": state_token  # Para debugging (no enviar en producción)
        }
    
    @app.get("/api/auth/google/callback")
    async def google_oauth_callback(request: Request, code: str, state: str):
        """
        Callback de Google después de que el usuario autoriza.
        Este endpoint es llamado DIRECTAMENTE por Google, no por el frontend.
        
        Flujo:
        1. Google redirige aquí con code + state
        2. Validar state_token (anti-CSRF)
        3. Intercambiar code por access_token + refresh_token
        4. Cifrar y guardar refresh_token en MongoDB
        5. Redirigir al frontend con ?gdrive=connected
        """
        settings = request.app.state.settings
        project_repo = request.app.state.project_repo
        
        # Validar state_token
        if state not in state_tokens_store:
            raise HTTPException(status_code=400, detail="State token inválido o expirado")
        
        state_data = state_tokens_store.pop(state)
        
        if datetime.utcnow() > state_data["expires_at"]:
            raise HTTPException(status_code=400, detail="State token expirado")
        
        project_id = state_data["project_id"]
        
        # Intercambiar code por tokens
        try:
            async with httpx.AsyncClient() as client:
                token_response = await client.post(
                    "https://oauth2.googleapis.com/token",
                    data={
                        "grant_type": "authorization_code",
                        "code": code,
                        "client_id": settings.google_client_id,
                        "client_secret": settings.google_client_secret,
                        "redirect_uri": settings.google_redirect_uri,
                    }
                )
            
            if token_response.status_code != 200:
                raise HTTPException(
                    status_code=400,
                    detail="Error al obtener tokens de Google"
                )
            
            token_data = token_response.json()
            refresh_token = token_data.get("refresh_token")
            
            if not refresh_token:
                raise HTTPException(
                    status_code=400,
                    detail="No se recibió refresh_token. Verifica que access_type=offline."
                )
            
            # Cifrar refresh_token con Fernet
            from cryptography.fernet import Fernet
            encryption_key = settings.encryption_key.encode() if isinstance(settings.encryption_key, str) else settings.encryption_key
            cipher = Fernet(encryption_key)
            encrypted_token = cipher.encrypt(refresh_token.encode()).decode()
            
            # Actualizar proyecto en MongoDB
            await project_repo.collection.update_one(
                {"project_id": project_id},
                {
                    "$set": {
                        "gdrive_refresh_token": encrypted_token,
                        "gdrive_connected_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow(),
                    }
                }
            )
            
            # Redirigir al frontend con flag de éxito
            redirect_url = f"{settings.frontend_url}/?gdrive=connected"
            return RedirectResponse(url=redirect_url, status_code=302)
        
        except httpx.RequestError as e:
            raise HTTPException(status_code=500, detail=f"Error de red: {str(e)}")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")

    @app.get("/api/auth/google/status/{project_id}")
    async def check_google_drive_status(request: Request, project_id: str):
        """
        Endpoint público para verificar si Google Drive está conectado para un proyecto.
        Usado por el frontend para habilitar/deshabilitar el botón de importar.
        
        Response: { "connected": true/false }
        """
        try:
            project_repo = request.app.state.project_repo
            project = await project_repo.find_by_id(project_id)
            
            if not project:
                return {"connected": False}
            
            # Devolver si tiene refresh_token (aunque no desencriptar)
            return {
                "connected": project.gdrive_refresh_token is not None and len(project.gdrive_refresh_token) > 0
            }
        
        except Exception as e:
            # En caso de error, asumir que no está conectado
            return {"connected": False}
