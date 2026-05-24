from dataclasses import dataclass


@dataclass
class AddGmapsSourceCommand:
    """Comando para agregar Google Maps como fuente"""
    project_id: str
    maps_url: str
