from dataclasses import dataclass


@dataclass
class AddDocumentSourceCommand:
    """Comando para agregar un documento como fuente"""
    project_id: str
    file_content: bytes
    filename: str
