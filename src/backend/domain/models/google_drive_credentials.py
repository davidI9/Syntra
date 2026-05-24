from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class GoogleDriveCredentials:
    """Credenciales de Google Drive por usuario"""
    api_key_used: str = ""
    client_id: str = ""
    client_secret: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "api_key_used": self.api_key_used,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }