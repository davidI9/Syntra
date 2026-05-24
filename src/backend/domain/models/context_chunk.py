from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4


@dataclass
class ContextChunk:
    """Model de chunk de contexto para proyectos"""
    chunk_id: str = field(default_factory=lambda: str(uuid4()))
    project_id: str = ""
    title: str = ""
    source_type: str = ""  # 'gdrive' | 'gmaps' | 'document'
    source_identifier: str = ""
    content: str = ""
    metadata: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "chunk_id": self.chunk_id,
            "project_id": self.project_id,
            "title": self.title,
            "source_type": self.source_type,
            "source_identifier": self.source_identifier,
            "content": self.content,
            "metadata": self.metadata,
            "created_at": self.created_at,
        }
