from pydantic import BaseModel, Field, EmailStr


class ValidateKeyRequest(BaseModel):
    """Request para validar clave"""
    key: str


class ValidateKeyResponse(BaseModel):
    """Response para validación de clave"""
    valid: bool
    message: str
    session_token: str = None


class RegisterContactRequest(BaseModel):
    """Request para registrar contacto"""
    full_name: str = Field(..., min_length=2, max_length=100)
    phone_number: str = Field(..., min_length=7, max_length=20)
    email: EmailStr
    address: str = Field(..., min_length=5, max_length=200)


class RegisterContactResponse(BaseModel):
    """Response para registro de contacto"""
    success: bool
    message: str


class SendMessageRequest(BaseModel):
    """Request para enviar mensaje"""
    project_id: str
    message: str = Field(..., max_length=4000)


class SendMessageResponse(BaseModel):
    """Response para mensaje"""
    response: str
    project_id: str


class CreateProjectRequest(BaseModel):
    """Request para crear proyecto"""
    name: str = Field(..., max_length=80)


class CreateProjectResponse(BaseModel):
    """Response para crear proyecto"""
    project_id: str
    name: str
    created_at: str


class ProjectListItem(BaseModel):
    """Item en lista de proyectos"""
    project_id: str
    name: str
    created_at: str
    message_count: int


class AddGdriveSourceRequest(BaseModel):
    """Request para agregar Google Drive"""
    project_id: str
    client_id: str
    client_secret: str


class SaveGdriveCredentialsRequest(BaseModel):
    """Request para guardar credenciales de Google Drive"""
    client_id: str = Field(..., min_length=1)
    client_secret: str = Field(..., min_length=1)


class SaveGdriveCredentialsResponse(BaseModel):
    """Response para guardar credenciales de Google Drive"""
    success: bool
    message: str


class GdriveCredentialsResponse(BaseModel):
    """Response para recuperar credenciales de Google Drive"""
    connected: bool
    client_id: str | None = None


class AddGmapsSourceRequest(BaseModel):
    """Request para agregar Google Maps"""
    project_id: str
    maps_url: str


class ContextItemRequest(BaseModel):
    """Request para guardar un JSON de contexto"""
    project_id: str
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    source_type: str = Field(..., min_length=1, max_length=50)
    source_identifier: str = Field(default="", max_length=200)
    metadata: dict = Field(default_factory=dict)


class ContextItemsRequest(BaseModel):
    """Request para guardar varios JSONs de contexto"""
    items: list[ContextItemRequest]


class ContextItemResponse(BaseModel):
    """Item listado de contexto"""
    chunk_id: str
    project_id: str
    title: str
    source_type: str
    source_identifier: str
    content: str
    metadata: dict
    created_at: str


class ContextListResponse(BaseModel):
    """Respuesta para listar contextos"""
    items: list[ContextItemResponse]


class ContextDeleteResponse(BaseModel):
    """Respuesta para borrar contexto"""
    deleted: bool


class DataSourceResponse(BaseModel):
    """Response para fuentes de datos"""
    status: str
    message: str


class DocumentUploadResponse(BaseModel):
    """Response para subida de documento"""
    success: bool
    chunks_saved: int
    message: str


class ContextChunksRequest(BaseModel):
    """Request para guardar chunks desde n8n"""
    chunks: list[dict]


class ContextChunksResponse(BaseModel):
    """Response para chunks guardados"""
    inserted: int
