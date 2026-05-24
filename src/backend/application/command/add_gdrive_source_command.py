from dataclasses import dataclass


@dataclass
class AddGdriveSourceCommand:
    """Comando para agregar Google Drive como fuente"""
    project_id: str
    client_id: str
    client_secret: str
