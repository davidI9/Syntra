from motor.motor_asyncio import AsyncIOMotorDatabase
from domain.models.context_chunk import ContextChunk
from domain.repositories.context_repository import ContextRepository
from datetime import datetime


class MongoContextRepository(ContextRepository):
    """Implementación de ContextRepository con MongoDB"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db["context_chunks"]

    async def save_chunk(self, chunk: ContextChunk) -> str:
        """Guardar un chunk de contexto. Retorna chunk_id"""
        doc = chunk.to_dict()
        result = await self.collection.insert_one(doc)
        return chunk.chunk_id

    async def get_chunks_for_project(
        self, project_id: str, limit: int = 50, max_chars: int = 2000
    ) -> list[ContextChunk]:
        """Obtener chunks de un proyecto, respetando límite de caracteres"""
        # Buscar chunks ordenados por fecha descendente (más recientes primero)
        docs = (
            await self.collection.find({"project_id": project_id})
            .sort("created_at", -1)
            .limit(limit)
            .to_list(None)
        )

        chunks = []
        total_chars = 0

        for doc in docs:
            content = doc.get("content", "")
            if not isinstance(content, str):
                content = str(content)

            chunk_size = len(content)
            title = doc.get("title") or doc.get("source_identifier") or ""
            source_identifier = doc.get("source_identifier") or title

            # Si el primer chunk es más grande que el límite, incluir una versión truncada
            if total_chars == 0 and chunk_size > max_chars:
                chunk = ContextChunk(
                    chunk_id=doc.get("chunk_id", ""),
                    project_id=doc.get("project_id", project_id),
                    title=title,
                    source_type=doc.get("source_type", ""),
                    source_identifier=source_identifier,
                    content=content[:max_chars],
                    metadata=doc.get("metadata", {}),
                    created_at=doc.get("created_at"),
                )
                chunks.append(chunk)
                break

            # Si agregar este chunk excede el límite, parar
            if total_chars + chunk_size > max_chars:
                break

            chunk = ContextChunk(
                chunk_id=doc.get("chunk_id", ""),
                project_id=doc.get("project_id", project_id),
                title=title,
                source_type=doc.get("source_type", ""),
                source_identifier=source_identifier,
                content=content,
                metadata=doc.get("metadata", {}),
                created_at=doc.get("created_at"),
            )
            chunks.append(chunk)
            total_chars += chunk_size

        return chunks

    async def delete_chunks_for_project(self, project_id: str) -> int:
        """Eliminar todos los chunks de un proyecto. Retorna cantidad eliminada"""
        result = await self.collection.delete_many({"project_id": project_id})
        return result.deleted_count

    async def save_chunks_batch(self, chunks: list[dict]) -> int:
        """Guardar múltiples chunks. Retorna cantidad guardada"""
        if not chunks:
            return 0

        result = await self.collection.insert_many(chunks)
        return len(result.inserted_ids)

    async def list_chunks_for_project(self, project_id: str) -> list[dict]:
        """Listar contextos de un proyecto"""
        docs = (
            await self.collection.find({"project_id": project_id})
            .sort("created_at", -1)
            .to_list(None)
        )

        items = []
        for doc in docs:
            title = doc.get("title") or doc.get("source_identifier") or ""
            source_identifier = doc.get("source_identifier") or title
            items.append(
                {
                    "chunk_id": doc.get("chunk_id", ""),
                    "project_id": doc.get("project_id", project_id),
                    "title": title,
                    "source_type": doc.get("source_type", ""),
                    "source_identifier": source_identifier,
                    "content": doc.get("content", ""),
                    "metadata": doc.get("metadata", {}),
                    "created_at": doc.get("created_at"),
                }
            )
        return items

    async def delete_chunk_by_id(self, project_id: str, chunk_id: str) -> bool:
        """Eliminar un chunk concreto"""
        result = await self.collection.delete_one({"project_id": project_id, "chunk_id": chunk_id})
        return result.deleted_count > 0
