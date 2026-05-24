from abc import ABC, abstractmethod
from domain.models.project import Project


class ProjectRepository(ABC):
    """Interfaz para operaciones de proyectos"""

    @abstractmethod
    async def create(self, project: Project) -> Project:
        """Crear un nuevo proyecto"""
        pass

    @abstractmethod
    async def find_by_id(self, project_id: str) -> Project | None:
        """Buscar proyecto por ID"""
        pass

    @abstractmethod
    async def find_by_api_key_hash(self, key_hash: str) -> list[Project]:
        """Buscar proyectos por hash de clave API"""
        pass

    @abstractmethod
    async def update_message_history(self, project_id: str, message: dict) -> None:
        """Agregar mensaje al historial del proyecto"""
        pass

    @abstractmethod
    async def get_message_history(self, project_id: str, limit: int = 20) -> list[dict]:
        """Obtener historial de mensajes (últimos N pares)"""
        pass

    @abstractmethod
    async def delete(self, project_id: str) -> bool:
        """Eliminar proyecto"""
        pass

    @abstractmethod
    async def list_by_api_key_hash(self, key_hash: str) -> list[dict]:
        """Listar proyectos del usuario"""
        pass
