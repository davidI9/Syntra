import hashlib
from pathlib import Path
from datetime import datetime, timedelta
import uuid


class ValidateKeyHandler:
    """Handler para validar claves de acceso"""

    def __init__(self, allowed_keys_path: str = "allowed-keys.txt"):
        self.allowed_keys_path = Path(allowed_keys_path)
        # Almacén en memoria de sesiones {token: {key_hash, expires_at}}
        self.session_store: dict[str, dict] = {}

    def _read_allowed_keys(self) -> list[str]:
        """Leer claves válidas del archivo"""
        if not self.allowed_keys_path.exists():
            return []

        keys = []
        with open(self.allowed_keys_path, "r") as f:
            for line in f:
                line = line.strip()
                # Ignorar líneas vacías y comentarios
                if line and not line.startswith("#"):
                    keys.append(line)
        return keys

    async def handle(self, command) -> dict:
        """
        Validar clave y generar session token si es válida
        """
        key = command.key if hasattr(command, "key") else str(command)
        allowed_keys = self._read_allowed_keys()

        if key not in allowed_keys:
            return {
                "valid": False,
                "message": "Clave incorrecta. Por favor, inténtalo de nuevo.",
            }

        # Generar session token
        session_token = str(uuid.uuid4())
        key_hash = hashlib.sha256(key.encode()).hexdigest()

        # Almacenar sesión (válida por 8 horas)
        self.session_store[session_token] = {
            "key_hash": key_hash,
            "expires_at": datetime.utcnow() + timedelta(hours=8),
        }

        return {
            "valid": True,
            "message": "Clave válida. Acceso concedido.",
            "session_token": session_token,
        }

    def get_session_store(self) -> dict:
        """Retornar el almacén de sesiones (para inyección en middleware)"""
        return self.session_store
