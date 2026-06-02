from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4


@dataclass
class Project:
    """Model de proyecto del usuario"""
    project_id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    api_key_used: str = ""  # SHA-256 hash de la clave
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    message_history: list[dict] = field(default_factory=list)
    gdrive_refresh_token: str | None = None  # Token cifrado con Fernet
    gdrive_connected_at: datetime | None = None  # Fecha de última conexión

    def to_dict(self) -> dict:
        return {
            "project_id": self.project_id,
            "name": self.name,
            "api_key_used": self.api_key_used,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "message_history": self.message_history,
            "gdrive_refresh_token": self.gdrive_refresh_token,
            "gdrive_connected_at": self.gdrive_connected_at,
        }
