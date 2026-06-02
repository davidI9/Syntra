from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
import hashlib
from domain.models.project import Project
from domain.repositories.project_repository import ProjectRepository
from datetime import datetime


class MongoProjectRepository(ProjectRepository):
    """Implementación de ProjectRepository con MongoDB"""

    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.collection = db["projects"]

    async def create(self, project: Project) -> Project:
        """Crear un nuevo proyecto"""
        doc = project.to_dict()
        result = await self.collection.insert_one(doc)
        project._id = result.inserted_id  # Guardar _id generado por MongoDB
        return project

    async def find_by_id(self, project_id: str) -> Project | None:
        """Buscar proyecto por ID"""
        doc = await self.collection.find_one({"project_id": project_id})
        if not doc:
            return None

        project = Project(
            project_id=doc["project_id"],
            name=doc["name"],
            api_key_used=doc["api_key_used"],
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            message_history=doc.get("message_history", []),
            gdrive_refresh_token=doc.get("gdrive_refresh_token"),
            gdrive_connected_at=doc.get("gdrive_connected_at"),
        )
        return project

    async def find_by_api_key_hash(self, key_hash: str) -> list[Project]:
        """Buscar proyectos por hash de clave API"""
        docs = await self.collection.find({"api_key_used": key_hash}).to_list(None)
        projects = []
        for doc in docs:
            project = Project(
                project_id=doc["project_id"],
                name=doc["name"],
                api_key_used=doc["api_key_used"],
                created_at=doc["created_at"],
                updated_at=doc["updated_at"],
                message_history=doc.get("message_history", []),
                gdrive_refresh_token=doc.get("gdrive_refresh_token"),
                gdrive_connected_at=doc.get("gdrive_connected_at"),
            )
            projects.append(project)
        return projects

    async def update_message_history(self, project_id: str, message: dict) -> None:
        """Agregar mensaje al historial del proyecto"""
        await self.collection.update_one(
            {"project_id": project_id},
            {
                "$push": {"message_history": message},
                "$set": {"updated_at": datetime.utcnow()},
            },
        )

    async def get_message_history(self, project_id: str, limit: int = 20) -> list[dict]:
        """Obtener historial de mensajes (últimos N)"""
        project = await self.find_by_id(project_id)
        if not project:
            return []

        # Retornar últimos N mensajes
        history = project.message_history[-limit:]
        return history

    async def delete(self, project_id: str) -> bool:
        """Eliminar proyecto"""
        result = await self.collection.delete_one({"project_id": project_id})
        return result.deleted_count > 0

    async def list_by_api_key_hash(self, key_hash: str) -> list[dict]:
        """Listar proyectos del usuario"""
        projects = await self.find_by_api_key_hash(key_hash)
        result = []
        for proj in projects:
            result.append(
                {
                    "project_id": proj.project_id,
                    "name": proj.name,
                    "created_at": proj.created_at.isoformat(),
                    "message_count": len(proj.message_history),
                }
            )
        return result
