from fastapi import APIRouter, HTTPException, Request
from application.command.send_message_command import SendMessageCommand
from domain.models.project import Project
from domain.models.context_chunk import ContextChunk
from domain.repositories.project_repository import ProjectRepository
from domain.repositories.context_repository import ContextRepository
from infrastructure.controllers.schemas import (
    CreateProjectRequest,
    CreateProjectResponse,
    ProjectListItem,
    ContextItemRequest,
    ContextItemResponse,
    ContextListResponse,
    ContextDeleteResponse,
)
from infrastructure.controllers.auth_middleware import AuthMiddleware
import hashlib

router = APIRouter(prefix="/api/projects", tags=["projects"])


def setup_project_routes(app):
    """Configurar rutas de proyectos"""

    @app.post("/api/projects", response_model=CreateProjectResponse)
    async def create_project(
        request: Request, project_request: CreateProjectRequest
    ):
        """Crear nuevo proyecto"""
        # Validar sesión
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        project_repo: ProjectRepository = request.app.state.project_repo
        key_hash = session.get("key_hash")

        # Crear proyecto
        project = Project(
            name=project_request.name,
            api_key_used=key_hash,
        )

        created_project = await project_repo.create(project)

        return CreateProjectResponse(
            project_id=created_project.project_id,
            name=created_project.name,
            created_at=created_project.created_at.isoformat(),
        )

    @app.get("/api/projects", response_model=list[ProjectListItem])
    async def list_projects(request: Request):
        """Listar proyectos del usuario"""
        # Validar sesión
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        project_repo: ProjectRepository = request.app.state.project_repo
        key_hash = session.get("key_hash")

        # Obtener proyectos
        projects = await project_repo.list_by_api_key_hash(key_hash)

        return [
            ProjectListItem(
                project_id=p["project_id"],
                name=p["name"],
                created_at=p["created_at"],
                message_count=p["message_count"],
            )
            for p in projects
        ]

    @app.delete("/api/projects/{project_id}")
    async def delete_project(request: Request, project_id: str):
        """Eliminar proyecto"""
        # Validar sesión
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        project_repo: ProjectRepository = request.app.state.project_repo
        context_repo: ContextRepository = request.app.state.context_repo
        # Verificar que el proyecto pertenece al usuario
        project = await project_repo.find_by_id(project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")

        key_hash = session.get("key_hash")
        if project.api_key_used != key_hash:
            raise HTTPException(status_code=403, detail="No autorizado")

        await context_repo.delete_chunks_for_project(project_id)
        # Eliminar proyecto
        await project_repo.delete(project_id)

        return {"deleted": True}

    @app.post("/api/projects/{project_id}/context", response_model=ContextItemResponse)
    async def save_project_context(request: Request, project_id: str, payload: ContextItemRequest):
        """Guardar un JSON de contexto asociado al proyecto"""
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        project_repo: ProjectRepository = request.app.state.project_repo
        context_repo: ContextRepository = request.app.state.context_repo

        project = await project_repo.find_by_id(project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        if project.api_key_used != session.get("key_hash"):
            raise HTTPException(status_code=403, detail="No autorizado")

        chunk = ContextChunk(
            project_id=project_id,
            title=payload.title,
            source_type=payload.source_type,
            source_identifier=payload.source_identifier or payload.title,
            content=payload.content,
            metadata=payload.metadata,
        )
        await context_repo.save_chunk(chunk)

        return ContextItemResponse(
            chunk_id=chunk.chunk_id,
            project_id=chunk.project_id,
            title=chunk.title,
            source_type=chunk.source_type,
            source_identifier=chunk.source_identifier,
            content=chunk.content,
            metadata=chunk.metadata,
            created_at=chunk.created_at.isoformat(),
        )

    @app.get("/api/projects/{project_id}/context", response_model=ContextListResponse)
    async def list_project_context(request: Request, project_id: str):
        """Listar JSONs de contexto asociados al proyecto"""
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        project_repo: ProjectRepository = request.app.state.project_repo
        context_repo: ContextRepository = request.app.state.context_repo

        project = await project_repo.find_by_id(project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        if project.api_key_used != session.get("key_hash"):
            raise HTTPException(status_code=403, detail="No autorizado")

        items = await context_repo.list_chunks_for_project(project_id)
        return ContextListResponse(
            items=[
                ContextItemResponse(
                    chunk_id=item["chunk_id"],
                    project_id=item["project_id"],
                    title=item.get("title", ""),
                    source_type=item.get("source_type", ""),
                    source_identifier=item.get("source_identifier", ""),
                    content=item.get("content", ""),
                    metadata=item.get("metadata", {}),
                    created_at=item.get("created_at").isoformat() if item.get("created_at") else "",
                )
                for item in items
            ]
        )

    @app.delete("/api/projects/{project_id}/context/{chunk_id}", response_model=ContextDeleteResponse)
    async def delete_project_context(request: Request, project_id: str, chunk_id: str):
        """Eliminar un JSON de contexto del proyecto"""
        auth_middleware: AuthMiddleware = request.app.state.auth_middleware
        try:
            session = await auth_middleware.verify_token(request)
        except HTTPException as e:
            raise e

        project_repo: ProjectRepository = request.app.state.project_repo
        context_repo: ContextRepository = request.app.state.context_repo

        project = await project_repo.find_by_id(project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado")
        if project.api_key_used != session.get("key_hash"):
            raise HTTPException(status_code=403, detail="No autorizado")

        deleted = await context_repo.delete_chunk_by_id(project_id, chunk_id)
        return ContextDeleteResponse(deleted=deleted)
