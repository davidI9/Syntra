# Especificación Técnica de Producto (PRD)
## Plataforma de Chatbot con Integración ERP / IA / iPaaS
**Versión:** 1.0.0 | **Clasificación:** Documento de Referencia para Generación de Código

---

## Tabla de Contenidos

1. [Resumen Ejecutivo](#1-resumen-ejecutivo)
2. [Arquitectura General del Sistema](#2-arquitectura-general-del-sistema)
3. [Modelo de Datos](#3-modelo-de-datos)
4. [Especificación de Módulos y Conexiones](#4-especificación-de-módulos-y-conexiones)
5. [Flujo de Autenticación y Seguridad](#5-flujo-de-autenticación-y-seguridad)
6. [Estructura de Ficheros del Proyecto](#6-estructura-de-ficheros-del-proyecto)
7. [Variables de Entorno (.env)](#7-variables-de-entorno-env)
8. [Contratos de API (OpenAPI Spec resumida)](#8-contratos-de-api-openapi-spec-resumida)
9. [Docker / Infraestructura](#9-docker--infraestructura)
10. [Restricciones y Reglas de Negocio](#10-restricciones-y-reglas-de-negocio)

---

## 1. Resumen Ejecutivo

### 1.1 Propósito del Sistema
Aplicación web full-stack que combina:
- Un **portal de acceso controlado por API Key** (archivo de texto plano).
- Un **formulario de captación de leads** que se integra con Odoo CRM vía n8n.
- Una **interfaz de chatbot IA** con gestión de proyectos/contextos y tres fuentes de datos enriquecidas (Google Drive, Google Maps Reviews, adjuntos tradicionales).

### 1.2 Stack Tecnológico — Resumen

| Capa | Tecnología |
|---|---|
| Frontend | Vite + React + TypeScript + TailwindCSS |
| Backend | Python 3.11+, uv, FastAPI |
| Automatización/iPaaS | n8n (self-hosted via Docker) |
| ERP | Odoo (externo, accesible por URL) |
| Base de datos de contexto | MongoDB (colección por usuario/proyecto) |
| IA | Anthropic Claude API (o cualquier LLM con clave `AI_KEY`) |
| Contenedores | Docker + Docker Compose |

---

## 2. Arquitectura General del Sistema

### 2.1 Diagrama de Flujo de Datos (Mermaid)

```mermaid
flowchart TD
    subgraph BROWSER["🖥️ Browser (Frontend — Vite/React/TS)"]
        LP[Landing Page]
        CF[Contact Form]
        KF[Key Validator Field]
        CI[Chatbot Interface]
        PL[Project List - Left Panel]
        DS[Data Sources Panel - Right Panel]
    end

    subgraph BACKEND["⚙️ Backend (FastAPI / Python)"]
        direction TB
        AKV[POST /api/auth/validate-key]
        CRE[POST /api/contacts/register]
        MSG[POST /api/chat/message]
        GDR[POST /api/datasources/gdrive]
        GMR[POST /api/datasources/gmaps]
        DOC[POST /api/datasources/document]
        PRJ[CRUD /api/projects]
        AKF[(allowed-keys.txt)]
        ENV[.env config]
    end

    subgraph N8N["🔄 n8n (Automation Engine)"]
        WH1[Webhook: /webhook/contact]
        WH2[Webhook: /webhook/gdrive]
        WH3[Webhook: /webhook/gmaps]
        OD[Odoo CRM Node]
        GDS[Google Drive Scraper]
        GMS[Google Maps Scraper]
    end

    subgraph MONGO["🗄️ MongoDB"]
        MCTX[(Collection: context_chunks)]
        MPRJ[(Collection: projects)]
    end

    subgraph EXTERNAL["🌐 Servicios Externos"]
        ODOO[Odoo Instance]
        GAPI[Google Drive API]
        GMAPI[Google Maps / Places API]
        LLM[LLM API — Claude / OpenAI]
    end

    KF -->|POST key| AKV
    AKV -->|read| AKF
    AKV -->|200 OK / 401| KF

    CF -->|POST contact payload| CRE
    CRE -->|forward to n8n webhook| WH1
    WH1 -->|create contact/lead| OD
    OD -->|REST API call| ODOO
    WH1 -->|success/failure| CRE
    CRE -->|result message| CF

    CI -->|POST message + project_id| MSG
    MSG -->|fetch context ≤2000 chars| MCTX
    MSG -->|prompt + context| LLM
    LLM -->|AI response| MSG
    MSG -->|stream response| CI

    PL -->|CRUD projects| PRJ
    PRJ -->|read/write| MPRJ

    DS -->|gdrive credentials| GDR
    GDR -->|trigger webhook| WH2
    WH2 --> GDS
    GDS -->|fetch docs| GAPI
    GDS -->|save chunks| MCTX

    DS -->|gmaps URL| GMR
    GMR -->|trigger webhook| WH3
    WH3 --> GMS
    GMS -->|scrape reviews| GMAPI
    GMS -->|save chunks| MCTX

    DS -->|file binary| DOC
    DOC -->|extract text, save chunks| MCTX
```

### 2.2 Descripción de Capas

#### Frontend (Vite + React + TS)
- SPA con enrutamiento por estado (no react-router necesario, usar `useState` para vistas).
- Tres vistas principales: `LandingView`, `ChatView` (contiene `ProjectPanel`, `ChatPanel`, `DataSourcePanel`).
- Comunicación con backend exclusivamente vía `fetch` / `axios` apuntando a `http://localhost:8000/api`.

#### Backend (FastAPI)
- Hexagonal architecture: `domain/`, `application/`, `infrastructure/`.
- Sin base de datos relacional propia; usa `allowed-keys.txt` para auth y MongoDB para contexto.
- Los handlers de aplicación no conocen FastAPI directamente; los controllers inyectan los casos de uso.

#### n8n
- Desplegado como servicio Docker en la misma red que el backend.
- Expone webhooks HTTP que el backend invoca vía HTTP POST interno (red Docker: `http://n8n:5678/webhook/...`).
- Gestiona credenciales de terceros (Odoo, Google Drive, Google Maps) de forma aislada.

#### MongoDB
- Una base de datos: `chatbot_db`.
- Colecciones: `projects`, `context_chunks`.
- El backend conecta vía `pymongo` o `motor` (async).

---

## 3. Modelo de Datos

### 3.1 Fichero `allowed-keys.txt`

```
# Formato: una clave por línea, sin espacios, sin comentarios inline
# Ejemplo:
PROJ-2024-ALPHA-001
PROJ-2024-BETA-002
UNIV-ACCESS-XYZ
```

**Reglas:**
- Líneas vacías y líneas que empiezan con `#` son ignoradas.
- La validación es case-sensitive y exacta (sin trim de espacios al final).
- El fichero se lee en cada petición (no se cachea) para permitir actualizaciones en caliente.

---

### 3.2 Modelo de Datos — MongoDB

#### Colección: `projects`

```json
{
  "_id": "ObjectId (auto)",
  "project_id": "string (UUID v4)",
  "name": "string",
  "api_key_used": "string (hash SHA-256 de la clave, nunca la clave en claro)",
  "created_at": "ISODate",
  "updated_at": "ISODate",
  "message_history": [
    {
      "role": "string (enum: 'user' | 'assistant')",
      "content": "string",
      "timestamp": "ISODate"
    }
  ]
}
```

**Índices:**
- `project_id`: único.
- `api_key_used`: para filtrar proyectos del usuario.

---

#### Colección: `context_chunks`

```json
{
  "_id": "ObjectId (auto)",
  "chunk_id": "string (UUID v4)",
  "project_id": "string (FK lógica a projects.project_id)",
  "source_type": "string (enum: 'gdrive' | 'gmaps' | 'document')",
  "source_identifier": "string (URL, file name, o Google Drive folder ID)",
  "content": "string (texto extraído, máximo 500 chars por chunk)",
  "metadata": {
    "original_filename": "string | null",
    "gdrive_file_id": "string | null",
    "gmaps_url": "string | null",
    "scraped_at": "ISODate"
  },
  "created_at": "ISODate"
}
```

**Índices:**
- `project_id + created_at` (compuesto, para fetch de contexto ordenado).
- `chunk_id`: único.

**Estrategia de contexto (límite 2000 chars):**
El backend ejecuta:
```python
# pseudocódigo
chunks = db.context_chunks.find(
    {"project_id": project_id},
    sort=[("created_at", -1)],
    limit=50
)
context = ""
for chunk in chunks:
    if len(context) + len(chunk["content"]) > 2000:
        break
    context += chunk["content"] + "\n---\n"
```

---

### 3.3 Modelo de Datos — Odoo CRM

**Objeto Odoo destino:** `res.partner` (contacto) y opcionalmente `crm.lead` (lead).

#### Campos mapeados en `res.partner`

| Campo Odoo | Tipo Odoo | Fuente del Formulario | Obligatorio |
|---|---|---|---|
| `name` | `Char` | `full_name` | ✅ |
| `phone` | `Char` | `phone_number` | ✅ |
| `email` | `Char` | `email` | ✅ |
| `street` | `Char` | `address` | ✅ |
| `customer_rank` | `Integer` | hardcoded: `1` | ✅ |
| `comment` | `Html` | hardcoded: `"Lead desde chatbot web"` | ❌ |

#### Payload JSON enviado desde Backend → n8n Webhook

```json
{
  "full_name": "string",
  "phone_number": "string",
  "email": "string (valid email format)",
  "address": "string",
  "source": "chatbot_web_form",
  "timestamp": "ISO 8601 string"
}
```

---

### 3.4 Payload de Respuesta del Backend al Frontend

#### Validación de clave — éxito
```json
{
  "valid": true,
  "message": "Clave válida. Acceso concedido.",
  "session_token": "string (JWT o UUID temporal, ver sección 5)"
}
```

#### Validación de clave — fallo
```json
{
  "valid": false,
  "message": "Clave incorrecta. Por favor, inténtalo de nuevo."
}
```

#### Registro de contacto — éxito
```json
{
  "success": true,
  "message": "Tus datos han sido guardados correctamente. Nos pondremos en contacto contigo."
}
```

#### Registro de contacto — fallo
```json
{
  "success": false,
  "message": "Error al guardar los datos. Por favor, inténtalo más tarde."
}
```

---

## 4. Especificación de Módulos y Conexiones

### 4.1 Módulo Frontend

#### 4.1.1 Vista: `LandingView`

**Componentes:**
- `KeyInputForm`: campo de texto + botón "Acceder".
- `ContactFormModal`: botón que abre modal con formulario de contacto.
- `FeedbackMessage`: componente genérico para mostrar mensajes de éxito/error.

**Lógica de estado (React `useState`):**
```typescript
type LandingState = {
  view: 'landing' | 'chat';
  showContactModal: boolean;
  keyError: string | null;
  contactFeedback: { success: boolean; message: string } | null;
  sessionToken: string | null;
};
```

**Flujo `KeyInputForm`:**
1. Usuario escribe clave → click "Acceder".
2. `POST /api/auth/validate-key` con body `{ "key": "..." }`.
3. Si `valid: true` → guardar `session_token` en `sessionStorage` → cambiar `view` a `'chat'`.
4. Si `valid: false` → mostrar `keyError` con mensaje del API.

**Flujo `ContactFormModal`:**
1. Usuario abre modal → rellena campos → click "Enviar".
2. Validación client-side: todos los campos obligatorios, email con regex básico.
3. `POST /api/contacts/register` con el payload de contacto.
4. Mostrar `contactFeedback` con éxito o error. Cerrar modal si éxito tras 3s.

---

#### 4.1.2 Vista: `ChatView`

**Layout:** CSS Grid con 3 columnas: `15% | 70% | 15%`.

**Sub-componente: `ProjectPanel` (columna izquierda)**
- Lista de proyectos del usuario (fetch al montar: `GET /api/projects`).
- Botón `+ Proyecto` → input inline para nombre → `POST /api/projects`.
- Click en proyecto → establece `activeProjectId` en contexto global.
- Cada proyecto muestra: nombre + icono de borrado (`DELETE /api/projects/:id`).

**Sub-componente: `ChatPanel` (columna central)**
- Lista de mensajes (`MessageBubble`): mensajes del usuario alineados a la derecha, respuestas IA a la izquierda.
- `TextInput` + botón "Enviar" en la parte inferior.
- Al enviar: añadir mensaje del usuario a la lista → `POST /api/chat/message` → mostrar respuesta IA.
- Soporte para respuesta en streaming: usar `EventSource` o `fetch` con `ReadableStream`.
- La respuesta IA puede contener Markdown (usar `react-markdown` para renderizar diagramas Mermaid, listas, etc.).

**Estado de mensajes:**
```typescript
type Message = {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
};
type ChatState = {
  activeProjectId: string | null;
  messages: Message[];
  isLoading: boolean;
};
```

**Sub-componente: `DataSourcePanel` (columna derecha)**

Tres opciones presentadas como tarjetas/tabs:

| Opción | ID | UI | Action |
|---|---|---|---|
| Google Drive | `gdrive` | Campos: `client_id`, `client_secret`, `folder_id` | `POST /api/datasources/gdrive` |
| Google Maps | `gmaps` | Campo: `maps_url` (URL de negocio en Maps) | `POST /api/datasources/gmaps` |
| Documento | `document` | `<input type="file">` (accept: `.pdf,.docx,.txt,.md`) | `POST /api/datasources/document` (multipart/form-data) |

Cada opción muestra feedback de estado: "Procesando...", "Contexto guardado ✓", "Error ✗".

---

### 4.2 Módulo Backend (FastAPI — Hexagonal)

#### 4.2.1 Estructura de Directorios

```
src/backend/
├── .env
├── allowed-keys.txt
├── main.py                         # FastAPI app factory, CORS, routers
├── domain/
│   ├── models/
│   │   ├── project.py              # Dataclass/Pydantic: Project
│   │   ├── context_chunk.py        # Dataclass/Pydantic: ContextChunk
│   │   └── contact.py              # Dataclass/Pydantic: Contact
│   └── repositories/
│       ├── project_repository.py   # Interface (ABC)
│       └── context_repository.py   # Interface (ABC)
├── application/
│   ├── command/
│   │   ├── validate_key_command.py
│   │   ├── register_contact_command.py
│   │   ├── send_message_command.py
│   │   ├── add_gdrive_source_command.py
│   │   ├── add_gmaps_source_command.py
│   │   └── add_document_source_command.py
│   └── handlers/
│       ├── validate_key_handler.py
│       ├── register_contact_handler.py
│       ├── send_message_handler.py
│       ├── add_gdrive_source_handler.py
│       ├── add_gmaps_source_handler.py
│       └── add_document_source_handler.py
└── infrastructure/
    ├── persistence/
    │   ├── mongo_project_repository.py
    │   └── mongo_context_repository.py
    └── controllers/
        ├── auth_controller.py
        ├── contact_controller.py
        ├── chat_controller.py
        ├── project_controller.py
        └── datasource_controller.py
```

---

#### 4.2.2 Endpoints — Especificación Completa

##### `POST /api/auth/validate-key`
```
Request Body:
  { "key": "string" }

Handler Logic:
  1. Leer allowed-keys.txt línea a línea.
  2. Filtrar líneas vacías y comentarios (#).
  3. Comparar "key" contra cada entrada (exact match, case-sensitive).
  4. Si match: generar UUID v4 como session_token, almacenar en dict en memoria
     con TTL de 8 horas {token: {key_hash: SHA256(key), expires_at: now+8h}}.
  5. Retornar 200 con {valid: true, session_token: "..."}.
  6. Si no match: retornar 401 con {valid: false, message: "..."}.

Response 200: { "valid": true, "message": "...", "session_token": "string" }
Response 401: { "valid": false, "message": "Clave incorrecta. Por favor, inténtalo de nuevo." }
```

##### `POST /api/contacts/register`
```
Request Body:
  {
    "full_name": "string (min 2, max 100)",
    "phone_number": "string (min 7, max 20)",
    "email": "string (valid email)",
    "address": "string (min 5, max 200)"
  }

Handler Logic:
  1. Validar campos con Pydantic.
  2. Construir payload con source="chatbot_web_form" y timestamp=now().
  3. HTTP POST a N8N_CONTACT_WEBHOOK_URL (de .env).
     Timeout: 10 segundos.
  4. Si n8n responde 2xx: retornar 200 success.
  5. Si n8n responde error o timeout: retornar 502 con mensaje de error genérico.

Response 200: { "success": true, "message": "..." }
Response 422: Errores de validación Pydantic.
Response 502: { "success": false, "message": "Error al guardar los datos..." }
```

##### `POST /api/chat/message`
```
Headers requeridos:
  Authorization: Bearer <session_token>

Request Body:
  {
    "project_id": "string (UUID)",
    "message": "string (max 4000 chars)"
  }

Handler Logic:
  1. Validar session_token (ver sección 5).
  2. Verificar que project_id existe en MongoDB.
  3. Recuperar historial de messages del proyecto (últimos 10 pares user/assistant).
  4. Recuperar context_chunks del proyecto (max 2000 chars total, orden desc por created_at).
  5. Construir system prompt (ver 4.2.3).
  6. Llamar a LLM API con messages + system prompt.
  7. Guardar mensaje del usuario y respuesta en project.message_history.
  8. Retornar respuesta.

Response 200:
  {
    "response": "string (markdown)",
    "project_id": "string"
  }
Response 401: Token inválido o expirado.
Response 404: Proyecto no encontrado.
```

##### `POST /api/projects`
```
Headers: Authorization: Bearer <session_token>
Body: { "name": "string (max 80 chars)" }
Response 201: { "project_id": "UUID", "name": "...", "created_at": "ISO" }
```

##### `GET /api/projects`
```
Headers: Authorization: Bearer <session_token>
Response 200: [ { "project_id", "name", "created_at", "message_count" }, ... ]
Nota: filtra por api_key_used (hash de la clave del token).
```

##### `DELETE /api/projects/:project_id`
```
Headers: Authorization: Bearer <session_token>
Response 200: { "deleted": true }
Side effect: eliminar todos context_chunks con ese project_id.
```

##### `POST /api/datasources/gdrive`
```
Headers: Authorization: Bearer <session_token>
Body:
  {
    "project_id": "string",
    "client_id": "string",
    "client_secret": "string",
    "folder_id": "string"
  }
Handler:
  1. Validar token y project_id.
  2. HTTP POST a N8N_GDRIVE_WEBHOOK_URL con body + project_id.
  3. n8n procesa en background; retornar 202 Accepted.
Response 202: { "status": "processing", "message": "Procesando Google Drive. Los documentos estarán disponibles en breve." }
```

##### `POST /api/datasources/gmaps`
```
Headers: Authorization: Bearer <session_token>
Body:
  {
    "project_id": "string",
    "maps_url": "string (valid URL)"
  }
Handler:
  1. Validar URL con regex (debe contener maps.google.com o google.com/maps).
  2. HTTP POST a N8N_GMAPS_WEBHOOK_URL.
  3. Retornar 202.
Response 202: { "status": "processing", "message": "Extrayendo reseñas de Google Maps..." }
```

##### `POST /api/datasources/document`
```
Headers: Authorization: Bearer <session_token>
Content-Type: multipart/form-data
Form fields:
  - project_id: string
  - file: UploadFile (max 10MB, tipos: pdf, docx, txt, md)

Handler:
  1. Validar tipo MIME y tamaño.
  2. Extraer texto:
     - .txt / .md: decode UTF-8 directamente.
     - .pdf: usar PyMuPDF (fitz).
     - .docx: usar python-docx.
  3. Dividir texto en chunks de 500 chars con overlap de 50.
  4. Insertar chunks en MongoDB colección context_chunks.
Response 200: { "success": true, "chunks_saved": N, "message": "Documento procesado." }
```

---

#### 4.2.3 System Prompt del Chatbot IA

```
SYSTEM PROMPT (construido dinámicamente en el handler):

Eres un consultor experto en digitalización de negocios y arquitecto de soluciones tecnológicas.
Tu rol es analizar la presencia digital de negocios y proponer mejoras concretas.

Capacidades que DEBES demostrar:
- Generar diagramas de implementación en formato Mermaid (flowchart, sequenceDiagram, classDiagram).
- Crear planificaciones de desarrollo con fases, hitos y estimaciones de tiempo.
- Identificar puntos débiles en la presencia digital de un negocio.
- Sugerir flujos de trabajo y soluciones de digitalización priorizadas por impacto/coste.
- Proponer integraciones tecnológicas concretas (ERP, CRM, eCommerce, etc.).

Formato de respuesta:
- Usa Markdown para estructurar tus respuestas.
- Cuando propongas un diagrama, siempre usa bloques ```mermaid```.
- Sé específico con nombres de herramientas, plataformas y tecnologías.
- Prioriza soluciones prácticas sobre soluciones teóricas.

CONTEXTO DEL PROYECTO (extraído de documentos del usuario):
{context}

HISTORIAL DE CONVERSACIÓN:
{history}
```

---

### 4.3 Flujo n8n — Webhook de Contacto

#### Workflow: `contact_registration`

```
[Webhook Trigger]
  URL: /webhook/contact
  Method: POST
  Auth: Header "X-N8N-Secret: {N8N_WEBHOOK_SECRET}"
        ↓
[Set Node — Preparar payload Odoo]
  Mapear:
    name         ← body.full_name
    phone        ← body.phone_number
    email        ← body.email
    street       ← body.address
    customer_rank ← 1
    comment      ← "Lead desde chatbot web — " + body.timestamp
        ↓
[HTTP Request Node — Crear contacto en Odoo]
  Method: POST
  URL: {ODOO_URL}/web/dataset/call_kw
  Headers:
    Content-Type: application/json
  Body (JSON-RPC Odoo):
  {
    "jsonrpc": "2.0",
    "method": "call",
    "params": {
      "model": "res.partner",
      "method": "create",
      "args": [{ ...mapped_fields }],
      "kwargs": {}
    }
  }
  Auth: Basic Auth con ODOO_USER y ODOO_PASSWORD
        ↓
[IF Node — Comprobar resultado]
  Condition: response.result != null
        ↓ TRUE              ↓ FALSE
[Respond to Webhook]  [Respond to Webhook]
  Status: 200           Status: 500
  Body: {success:true}  Body: {success:false, error: response.error}
```

---

### 4.4 Flujo n8n — Google Drive Scraper

#### Workflow: `gdrive_scraper`

```
[Webhook Trigger]
  URL: /webhook/gdrive
  Method: POST
        ↓
[Google Drive Node — List Files]
  Operation: List
  Folder ID: body.folder_id
  Credentials: OAuth2 construidas con body.client_id y body.client_secret
        ↓
[Loop Over Items — Por cada archivo]
        ↓
[Switch Node — Por tipo de archivo]
  MIME: application/vnd.google-apps.document → [Google Docs Node — Export as text/plain]
  MIME: application/pdf                      → [HTTP Request — Download binary]
  Default                                    → [Skip]
        ↓
[Code Node — Chunking]
  Dividir texto en chunks de 500 chars
  Construir array de objetos: { project_id, source_type: 'gdrive', content, metadata }
        ↓
[HTTP Request Node — Guardar en Backend]
  POST http://backend:8000/api/internal/context-chunks
  Headers: X-Internal-Secret: {INTERNAL_SECRET}
  Body: { chunks: [...] }
        ↓
[Respond to Webhook]
  Status: 200
  Body: { status: "completed", chunks_saved: N }
```

---

### 4.5 Flujo n8n — Google Maps Reviews Scraper

#### Workflow: `gmaps_scraper`

```
[Webhook Trigger]
  URL: /webhook/gmaps
  Method: POST
  Body: { project_id, maps_url }
        ↓
[HTTP Request Node — Google Places API]
  Estrategia: Extraer Place ID de la URL usando regex,
  luego llamar a Places API Details endpoint:
  GET https://maps.googleapis.com/maps/api/place/details/json
      ?place_id={place_id}
      &fields=name,reviews
      &key={GOOGLE_PLACES_API_KEY}
        ↓
[Code Node — Procesar reseñas]
  Para cada review en response.result.reviews:
    text = review.text
    author = review.author_name
    rating = review.rating
    chunk_content = f"Reseña ({rating}★) de {author}: {text}"
        ↓
[HTTP Request Node — Guardar en Backend]
  POST http://backend:8000/api/internal/context-chunks
  Body: { chunks: [{ project_id, source_type: 'gmaps', content, metadata: { gmaps_url } }] }
        ↓
[Respond to Webhook]
  Status: 200
```

---

### 4.6 Endpoint Interno — `POST /api/internal/context-chunks`

Este endpoint NO está expuesto al frontend. Solo lo invoca n8n.

```
Headers: X-Internal-Secret: <INTERNAL_SECRET desde .env>
Body:
  {
    "chunks": [
      {
        "project_id": "string",
        "source_type": "gdrive | gmaps | document",
        "source_identifier": "string",
        "content": "string (max 500 chars)",
        "metadata": { ... }
      }
    ]
  }
Response 200: { "inserted": N }
Response 401: Secret incorrecto.
```

---

## 5. Flujo de Autenticación y Seguridad

### 5.1 Diagrama de Flujo de Auth

```mermaid
sequenceDiagram
    participant U as Usuario (Browser)
    participant F as Frontend
    participant B as Backend
    participant KF as allowed-keys.txt

    U->>F: Introduce clave y pulsa "Acceder"
    F->>B: POST /api/auth/validate-key {key}
    B->>KF: Leer y comparar clave
    alt Clave válida
        B->>B: Generar UUID session_token
        B->>B: Almacenar {token → {key_hash, expires_at: now+8h}} en dict en memoria
        B-->>F: 200 {valid:true, session_token}
        F->>F: Guardar token en sessionStorage
        F->>U: Mostrar ChatView
    else Clave inválida
        B-->>F: 401 {valid:false, message}
        F->>U: Mostrar mensaje de error inline
    end

    Note over F,B: Todas las peticiones posteriores incluyen:
    Note over F,B: Authorization: Bearer <session_token>

    B->>B: Middleware: extraer token del header
    B->>B: Comprobar token en dict de memoria
    alt Token válido y no expirado
        B->>B: Extraer key_hash → identificar usuario
        B->>B: Continuar con el handler
    else Token inválido o expirado
        B-->>F: 401 {detail: "Token inválido o expirado"}
        F->>F: Limpiar sessionStorage
        F->>U: Redirigir a LandingView
    end
```

### 5.2 Reglas de Seguridad

| Regla | Implementación |
|---|---|
| La API Key nunca se almacena en claro en servidor | Se hashea con SHA-256 para asociar proyectos al usuario |
| El session_token no contiene información sensible | Es un UUID v4 opaco |
| El token expira a las 8 horas | Se comprueba `expires_at` en cada request |
| Los endpoints internos no son accesibles desde el exterior | `X-Internal-Secret` header; en Docker, red interna `chatbot_net` |
| CORS configurado estrictamente | Solo origen `http://localhost:5173` en dev |
| n8n webhooks protegidos | `X-N8N-Secret` header validado en cada workflow |
| Credenciales de terceros (GDrive) no se persisten en backend | Se pasan directamente a n8n y n8n las gestiona |
| Archivos subidos no se persisten en disco | Se procesan en memoria y se descarta el binario |

### 5.3 Middleware FastAPI de Autenticación

```python
# infrastructure/middleware/auth_middleware.py

from fastapi import Request, HTTPException
from datetime import datetime
import uuid

# Almacén en memoria (para producción, usar Redis)
SESSION_STORE: dict[str, dict] = {}

async def validate_session(request: Request) -> dict:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Token no proporcionado")
    
    token = auth_header.split(" ")[1]
    session = SESSION_STORE.get(token)
    
    if not session:
        raise HTTPException(status_code=401, detail="Token inválido")
    
    if datetime.utcnow() > session["expires_at"]:
        del SESSION_STORE[token]
        raise HTTPException(status_code=401, detail="Token expirado")
    
    return session  # Contiene key_hash para identificar al usuario
```

---

## 6. Estructura de Ficheros del Proyecto

```
/
├── docker-compose.yml
├── Dockerfile
├── src/
│   ├── backend/
│   │   ├── .env
│   │   ├── allowed-keys.txt
│   │   ├── main.py
│   │   ├── pyproject.toml          # uv dependency management
│   │   ├── domain/
│   │   │   ├── models/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── project.py
│   │   │   │   ├── context_chunk.py
│   │   │   │   └── contact.py
│   │   │   └── repositories/
│   │   │       ├── __init__.py
│   │   │       ├── project_repository.py
│   │   │       └── context_repository.py
│   │   ├── application/
│   │   │   ├── command/
│   │   │   │   ├── validate_key_command.py
│   │   │   │   ├── register_contact_command.py
│   │   │   │   ├── send_message_command.py
│   │   │   │   ├── add_gdrive_source_command.py
│   │   │   │   ├── add_gmaps_source_command.py
│   │   │   │   └── add_document_source_command.py
│   │   │   └── handlers/
│   │   │       ├── validate_key_handler.py
│   │   │       ├── register_contact_handler.py
│   │   │       ├── send_message_handler.py
│   │   │       ├── add_gdrive_source_handler.py
│   │   │       ├── add_gmaps_source_handler.py
│   │   │       └── add_document_source_handler.py
│   │   └── infrastructure/
│   │       ├── persistence/
│   │       │   ├── mongo_client.py
│   │       │   ├── mongo_project_repository.py
│   │       │   └── mongo_context_repository.py
│   │       └── controllers/
│   │           ├── auth_controller.py
│   │           ├── contact_controller.py
│   │           ├── chat_controller.py
│   │           ├── project_controller.py
│   │           ├── datasource_controller.py
│   │           └── internal_controller.py
│   └── frontend/
│       ├── index.html
│       ├── vite.config.ts
│       ├── tailwind.config.ts
│       ├── tsconfig.json
│       ├── package.json
│       └── src/
│           ├── main.tsx
│           ├── globals.css
│           ├── api/
│           │   ├── authApi.ts
│           │   ├── contactApi.ts
│           │   ├── chatApi.ts
│           │   ├── projectApi.ts
│           │   └── datasourceApi.ts
│           ├── components/
│           │   ├── landing/
│           │   │   ├── KeyInputForm.tsx
│           │   │   ├── ContactFormModal.tsx
│           │   │   └── FeedbackMessage.tsx
│           │   ├── chat/
│           │   │   ├── ChatPanel.tsx
│           │   │   ├── MessageBubble.tsx
│           │   │   └── MessageInput.tsx
│           │   ├── projects/
│           │   │   ├── ProjectPanel.tsx
│           │   │   └── ProjectItem.tsx
│           │   └── datasources/
│           │       ├── DataSourcePanel.tsx
│           │       ├── GDriveForm.tsx
│           │       ├── GMapsForm.tsx
│           │       └── DocumentUpload.tsx
│           ├── views/
│           │   ├── LandingView.tsx
│           │   └── ChatView.tsx
│           ├── context/
│           │   └── AppContext.tsx   # React Context: session, activeProject
│           └── types/
│               └── index.ts        # Tipos TypeScript globales
```

---

## 7. Variables de Entorno (.env)

```bash
# src/backend/.env

# --- MongoDB ---
MONGO_URI=mongodb://mongo:27017
MONGO_DB_NAME=chatbot_db

# --- n8n Webhooks (URLs internas de Docker) ---
N8N_CONTACT_WEBHOOK_URL=http://n8n:5678/webhook/contact
N8N_GDRIVE_WEBHOOK_URL=http://n8n:5678/webhook/gdrive
N8N_GMAPS_WEBHOOK_URL=http://n8n:5678/webhook/gmaps

# --- Seguridad ---
N8N_WEBHOOK_SECRET=super_secret_n8n_key_change_in_prod
INTERNAL_SECRET=super_secret_internal_key_change_in_prod

# --- IA ---
AI_KEY=sk-ant-api-xxxxxxxxxxxx           # Clave de Anthropic / OpenAI
AI_MODEL=claude-3-5-sonnet-20241022      # Modelo a usar
AI_MAX_TOKENS=2048

# --- Odoo (gestionado desde n8n, pero documentado aquí) ---
ODOO_URL=https://tu-instancia.odoo.com
ODOO_USER=admin@tuempresa.com
ODOO_PASSWORD=odoo_api_password

# --- Google (para Maps scraper en n8n) ---
GOOGLE_PLACES_API_KEY=AIzaSy_xxxxxxxxxx

# --- Backend Config ---
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
CORS_ORIGINS=http://localhost:5173,http://localhost:80
```

---

## 8. Contratos de API (OpenAPI Spec resumida)

```yaml
openapi: 3.0.3
info:
  title: Chatbot Platform API
  version: 1.0.0
servers:
  - url: http://localhost:8000/api

paths:
  /auth/validate-key:
    post:
      summary: Validar API Key de acceso
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [key]
              properties:
                key:
                  type: string
      responses:
        '200':
          description: Clave válida
          content:
            application/json:
              schema:
                type: object
                properties:
                  valid: { type: boolean }
                  message: { type: string }
                  session_token: { type: string }
        '401':
          description: Clave inválida

  /contacts/register:
    post:
      summary: Registrar contacto (lead)
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [full_name, phone_number, email, address]
              properties:
                full_name: { type: string, minLength: 2 }
                phone_number: { type: string, minLength: 7 }
                email: { type: string, format: email }
                address: { type: string, minLength: 5 }
      responses:
        '200': { description: Contacto registrado }
        '422': { description: Error de validación }
        '502': { description: Error de integración con n8n/Odoo }

  /chat/message:
    post:
      summary: Enviar mensaje al chatbot IA
      security:
        - BearerAuth: []
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [project_id, message]
              properties:
                project_id: { type: string, format: uuid }
                message: { type: string, maxLength: 4000 }
      responses:
        '200':
          content:
            application/json:
              schema:
                type: object
                properties:
                  response: { type: string }
                  project_id: { type: string }
        '401': { description: Token inválido }
        '404': { description: Proyecto no encontrado }

  /projects:
    get:
      summary: Listar proyectos del usuario
      security:
        - BearerAuth: []
      responses:
        '200':
          content:
            application/json:
              schema:
                type: array
                items:
                  type: object
                  properties:
                    project_id: { type: string }
                    name: { type: string }
                    created_at: { type: string, format: date-time }
                    message_count: { type: integer }
    post:
      summary: Crear nuevo proyecto
      security:
        - BearerAuth: []
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [name]
              properties:
                name: { type: string, maxLength: 80 }
      responses:
        '201': { description: Proyecto creado }

  /projects/{project_id}:
    delete:
      summary: Eliminar proyecto y sus chunks de contexto
      security:
        - BearerAuth: []
      parameters:
        - in: path
          name: project_id
          required: true
          schema: { type: string }
      responses:
        '200': { description: Proyecto eliminado }
        '404': { description: Proyecto no encontrado }

  /datasources/gdrive:
    post:
      summary: Conectar Google Drive como fuente de contexto
      security:
        - BearerAuth: []
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [project_id, client_id, client_secret, folder_id]
              properties:
                project_id: { type: string }
                client_id: { type: string }
                client_secret: { type: string }
                folder_id: { type: string }
      responses:
        '202': { description: Procesamiento iniciado en n8n }

  /datasources/gmaps:
    post:
      summary: Scraping de reseñas de Google Maps
      security:
        - BearerAuth: []
      requestBody:
        content:
          application/json:
            schema:
              type: object
              required: [project_id, maps_url]
              properties:
                project_id: { type: string }
                maps_url: { type: string, format: uri }
      responses:
        '202': { description: Procesamiento iniciado }

  /datasources/document:
    post:
      summary: Subir documento como fuente de contexto
      security:
        - BearerAuth: []
      requestBody:
        content:
          multipart/form-data:
            schema:
              type: object
              required: [project_id, file]
              properties:
                project_id: { type: string }
                file:
                  type: string
                  format: binary
      responses:
        '200':
          content:
            application/json:
              schema:
                type: object
                properties:
                  success: { type: boolean }
                  chunks_saved: { type: integer }

components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
```

---

## 9. Docker / Infraestructura

### 9.1 `Dockerfile`

```dockerfile
# ── Build stage: Frontend ──────────────────────────────────────────────────────
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY src/frontend/package*.json ./
RUN npm ci
COPY src/frontend/ ./
RUN npm run build
# Output: /app/frontend/dist

# ── Runtime stage: Backend + Serve Frontend ────────────────────────────────────
FROM python:3.11-slim AS runtime

# Sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instalar uv
RUN pip install uv

WORKDIR /app

# Backend dependencies
COPY src/backend/pyproject.toml src/backend/uv.lock* ./backend/
RUN cd backend && uv sync --frozen --no-dev

# Backend source
COPY src/backend/ ./backend/

# Frontend build artifacts (servirlos desde FastAPI con StaticFiles)
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Fichero de claves (se puede montar como volumen en producción)
COPY src/backend/allowed-keys.txt ./backend/allowed-keys.txt

# Variables de entorno por defecto (sobreescribir en docker-compose)
ENV BACKEND_HOST=0.0.0.0
ENV BACKEND_PORT=8000

EXPOSE 8000

CMD ["uv", "run", "--directory", "/app/backend", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 9.2 `docker-compose.yml`

```yaml
version: '3.9'

services:
  # ─── Aplicación Web (Backend FastAPI + Frontend React) ────────────────────
  webapp:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: chatbot_webapp
    restart: unless-stopped
    ports:
      - "8000:8000"
    env_file:
      - src/backend/.env
    volumes:
      # Montar allowed-keys.txt para edición en caliente sin rebuilds
      - ./src/backend/allowed-keys.txt:/app/backend/allowed-keys.txt:ro
    networks:
      - chatbot_net
    depends_on:
      - mongo
      - n8n
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # ─── MongoDB ─────────────────────────────────────────────────────────────
  mongo:
    image: mongo:7.0
    container_name: chatbot_mongo
    restart: unless-stopped
    ports:
      - "27017:27017"       # Expuesto solo para desarrollo; cerrar en producción
    volumes:
      - mongo_data:/data/db
    networks:
      - chatbot_net
    healthcheck:
      test: ["CMD", "mongosh", "--eval", "db.adminCommand('ping')"]
      interval: 30s
      timeout: 10s
      retries: 3

  # ─── n8n (Automation Engine) ──────────────────────────────────────────────
  n8n:
    image: n8nio/n8n:latest
    container_name: chatbot_n8n
    restart: unless-stopped
    ports:
      - "5678:5678"
    environment:
      - N8N_HOST=0.0.0.0
      - N8N_PORT=5678
      - N8N_PROTOCOL=http
      - N8N_ENCRYPTION_KEY=change_this_encryption_key_in_prod
      - WEBHOOK_URL=http://n8n:5678/
      - EXECUTIONS_DATA_PRUNE=true
      - EXECUTIONS_DATA_MAX_AGE=72          # horas
      # Variables de negocio (disponibles en workflows)
      - ODOO_URL=${ODOO_URL}
      - ODOO_USER=${ODOO_USER}
      - ODOO_PASSWORD=${ODOO_PASSWORD}
      - GOOGLE_PLACES_API_KEY=${GOOGLE_PLACES_API_KEY}
      - INTERNAL_SECRET=${INTERNAL_SECRET}
      - BACKEND_INTERNAL_URL=http://webapp:8000
    volumes:
      - n8n_data:/home/node/.n8n
    networks:
      - chatbot_net
    healthcheck:
      test: ["CMD", "wget", "-qO-", "http://localhost:5678/healthz"]
      interval: 30s
      timeout: 10s
      retries: 3

volumes:
  mongo_data:
    driver: local
  n8n_data:
    driver: local

networks:
  chatbot_net:
    driver: bridge
```

---

## 10. Restricciones y Reglas de Negocio

### 10.1 Límites del Sistema

| Parámetro | Valor | Razón |
|---|---|---|
| Contexto máximo enviado al LLM | 2000 caracteres | Limitar coste de tokens |
| Tamaño máximo de chunk | 500 caracteres | Granularidad de recuperación |
| Overlap entre chunks | 50 caracteres | Preservar coherencia semántica |
| Archivo máximo subido | 10 MB | Proteger memoria del servidor |
| Historial de mensajes enviado al LLM | Últimos 10 pares (20 mensajes) | Limitar coste de tokens |
| Tiempo de expiración de sesión | 8 horas | Balance seguridad/usabilidad |
| Timeout de llamada a n8n | 10 segundos | Evitar bloqueos en el backend |
| Máximo caracteres por mensaje de usuario | 4000 | Limitar abuso |

### 10.2 Tipos de Archivo Soportados

| Extensión | Librería de extracción | Notas |
|---|---|---|
| `.txt` | Built-in Python | Encoding: UTF-8 con fallback a latin-1 |
| `.md` | Built-in Python | Tratar como texto plano |
| `.pdf` | PyMuPDF (`fitz`) | Solo texto; no OCR de imágenes |
| `.docx` | `python-docx` | Solo texto del cuerpo; no headers/footers |

### 10.3 Dependencias Python (pyproject.toml)

```toml
[project]
name = "chatbot-backend"
version = "1.0.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.111.0",
    "uvicorn[standard]>=0.30.0",
    "pydantic>=2.7.0",
    "motor>=3.4.0",           # MongoDB async driver
    "pymongo>=4.7.0",
    "httpx>=0.27.0",          # HTTP client para llamadas a n8n y LLM API
    "python-multipart>=0.0.9", # Soporte multipart/form-data en FastAPI
    "PyMuPDF>=1.24.0",        # Extracción de PDF
    "python-docx>=1.1.0",     # Extracción de DOCX
    "anthropic>=0.28.0",      # SDK de Anthropic (si se usa Claude)
    "python-dotenv>=1.0.0",
]
```

### 10.4 Dependencias Frontend (package.json — relevantes)

```json
{
  "dependencies": {
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "react-markdown": "^9.0.0",
    "remark-gfm": "^4.0.0",
    "axios": "^1.7.0"
  },
  "devDependencies": {
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0",
    "@vitejs/plugin-react": "^4.3.0",
    "tailwindcss": "^3.4.0",
    "typescript": "^5.4.0",
    "vite": "^5.3.0"
  }
}
```

### 10.5 Endpoint de Health Check

```
GET /health
Response 200: { "status": "ok", "mongo": "connected", "timestamp": "ISO" }
```

Este endpoint es llamado por Docker Compose para determinar si el servicio está listo.

---

*Documento generado como referencia técnica para generación de código asistida por IA. Todos los contratos, esquemas y flujos aquí descritos son la fuente de verdad única (single source of truth) para la implementación.*
