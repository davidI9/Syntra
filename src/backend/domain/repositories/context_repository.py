from abc import ABC, abstractmethod
from domain.models.context_chunk import ContextChunk


class ContextRepository(ABC):
    """Interfaz para operaciones de chunks de contexto"""

    @abstractmethod
    async def save_chunk(self, chunk: ContextChunk) -> str:
        """Guardar un chunk de contexto. Retorna chunk_id"""
        pass

    @abstractmethod
    async def get_chunks_for_project(self, project_id: str, limit: int = 50, max_chars: int = 2000) -> list[ContextChunk]:
        """Obtener chunks de un proyecto, respetando límite de caracteres"""
        pass

    @abstractmethod
    async def delete_chunks_for_project(self, project_id: str) -> int:
        """Eliminar todos los chunks de un proyecto. Retorna cantidad eliminada"""
        pass

    @abstractmethod
    async def save_chunks_batch(self, chunks: list[dict]) -> int:
        """Guardar múltiples chunks. Retorna cantidad guardada"""
        pass

    @abstractmethod
    async def list_chunks_for_project(self, project_id: str) -> list[dict]:
        """Listar chunks/contextos de un proyecto"""
        pass

    @abstractmethod
    async def delete_chunk_by_id(self, project_id: str, chunk_id: str) -> bool:
        """Eliminar un chunk concreto de un proyecto"""
        pass
