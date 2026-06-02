# Guía de Configuración: Workflow Google Drive en n8n con OAuth2

Este documento proporciona instrucciones paso a paso para configurar el workflow de scraping de Google Drive en n8n, integrándose con el flujo OAuth2 implementado en el backend.

---

## 1. Requisitos Previos

Antes de empezar, asegúrate de que tienes:

- ✅ Backend FastAPI ejecutándose en `http://localhost:8000` (o tu dominio en producción)
- ✅ n8n ejecutándose en `http://localhost:5678` (o tu dominio en producción)
- ✅ Variables de entorno configuradas en `src/backend/.env`:
  - `GOOGLE_CLIENT_ID` (obtenida de Google Cloud Console)
  - `GOOGLE_CLIENT_SECRET` (obtenida de Google Cloud Console)
  - `GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback`
  - `INTERNAL_SECRET` (mismo valor en n8n)
  - `ENCRYPTION_KEY` (clave Fernet generada)

---

## 2. Configurar Google Cloud Project y OAuth2

### Paso 2.1: Crear Proyecto en Google Cloud Console

1. Ve a https://console.cloud.google.com
2. Crea un nuevo proyecto: **Chatbot Drive Scraper**
3. Habilita la **Google Drive API**:
   - Navega a "APIs y servicios" → "Biblioteca"
   - Busca "Google Drive API"
   - Haz click en ella y presiona **Habilitar**

### Paso 2.2: Crear Credenciales OAuth2

1. Ve a "APIs y servicios" → "Credenciales"
2. Haz click en **+ Crear credenciales** → **ID de cliente de OAuth 2.0**
3. Tipo de aplicación: **Aplicación web**
4. Rellena los campos:
   - **Nombre**: "Chatbot Backend"
   - **URIs de origen autorizados**:
     - `http://localhost:8000` (desarrollo)
     - `https://tu-dominio.com` (producción)
   - **URIs de redirección autorizados**:
     - `http://localhost:8000/api/auth/google/callback` (desarrollo)
     - `https://tu-dominio.com/api/auth/google/callback` (producción)
5. Haz click en **Crear**
6. Descarga el JSON y copia:
   - `client_id` → `GOOGLE_CLIENT_ID` en `.env`
   - `client_secret` → `GOOGLE_CLIENT_SECRET` en `.env`

### Paso 2.3: Configurar Pantalla de Consentimiento de OAuth2

1. Ve a "APIs y servicios" → "Pantalla de consentimiento"
2. Selecciona **Externo** (para testing)
3. Rellena:
   - **Nombre de la app**: "Chatbot"
   - **Email de soporte**: tu email
   - **Correos del desarrollador**: tu email
4. En **Scopes** (Paso 2):
   - Busca y añade: `https://www.googleapis.com/auth/drive.readonly`
5. En **Test users** (Paso 3):
   - Añade las direcciones de email de Google que usarás para testing (máx 100)
   - Estos usuarios podran autorizar sin warnings
6. Guarda y vuelve atrás

---

## 3. Configurar Variables de Entorno en n8n

Las variables de entorno de n8n deben tener el mismo `INTERNAL_SECRET` que el backend para que el workflow autentifique correctamente.

### Opción A: Via Docker Compose (Recomendado)

Edita `docker-compose.yml` en la sección del servicio `n8n`:

```yaml
n8n:
  image: n8n
  ports:
    - "5678:5678"
  environment:
    - DB_POSTGRESDB_HOST=postgres
    - DB_POSTGRESDB_PASSWORD=password
    - DB_POSTGRESDB_DATABASE=n8n
    - INTERNAL_SECRET=${INTERNAL_SECRET}  # ← Añade esta línea
    - GOOGLE_CLIENT_ID=${GOOGLE_CLIENT_ID}  # ← Opcional (para referencia)
    - GOOGLE_CLIENT_SECRET=${GOOGLE_CLIENT_SECRET}  # ← Opcional
  networks:
    - chatbot_net
  depends_on:
    - postgres
  volumes:
    - n8n_data:/home/node/.n8n
```

Después de editar, reinicia n8n:

```bash
docker-compose down
docker-compose up -d n8n
```

### Opción B: Via UI de n8n

Si ya tienes n8n corriendo:

1. Ve a **Settings** → **Environment variables**
2. Crea variable: `INTERNAL_SECRET` = `super_secret_internal_key_change_in_prod` (el mismo valor que en `.env`)
3. Reinicia n8n

---

## 4. Crear el Workflow en n8n

### Paso 4.1: Crear Workflow Nuevo

1. En n8n, haz click en **+ New Workflow**
2. Nombre: `Google Drive Scraper`
3. Descripción: "Scraping de documentos de Google Drive con OAuth2"

### Paso 4.2: Nodos del Workflow (orden de arriba a abajo)

#### **Nodo 1: Webhook Trigger**
- **Tipo**: Webhook
- **HTTP Method**: POST
- **Webhook URL**: `/webhook/gdrive`
- **Authentication**: None (o usa `X-N8N-Secret` si quieres)
- **Test the Webhook**: Click derecho → **Execute Node**
- **Body esperado**:
  ```json
  {
    "project_id": "123e4567-e89b-12d3-a456-426614174000",
    "folder_id": "1ABC...XYZ"
  }
  ```

#### **Nodo 2: HTTP Request (Recuperar refresh_token)**
- **Tipo**: HTTP Request
- **Method**: GET
- **URL**: `=http://localhost:8000/api/internal/project/{{ $json.project_id }}`
- **Headers**:
  - Clave: `X-Internal-Secret`
  - Valor: `={{ $environment.INTERNAL_SECRET }}`
- **Response**: JSON

**Nota**: Este nodo obtiene el refresh_token cifrado del backend. N8n lo descifrará automáticamente en el siguiente paso (lo hacemos en el Code Node).

---

#### **Nodo 3: HTTP Request (Renovar access_token)**
- **Tipo**: HTTP Request
- **Method**: POST
- **URL**: `https://oauth2.googleapis.com/token`
- **Body** (Raw):
  ```
  grant_type=refresh_token
  &refresh_token={{ $json.gdrive_refresh_token }}
  &client_id={{ $env.GOOGLE_CLIENT_ID }}
  &client_secret={{ $env.GOOGLE_CLIENT_SECRET }}
  ```
- **Send Headers**: No
- **Response**: JSON
- **Response Format**: Raw

**Resultado esperado**:
```json
{
  "access_token": "ya29.a0AfH6SMC...",
  "expires_in": 3599,
  "token_type": "Bearer"
}
```

---

#### **Nodo 4: Set (Guardar variables del workflow)**
- **Tipo**: Set
- **Data**: Mode "Merge all data"
- **Add new item**:
  - Nombre: `access_token`
  - Valor: `={{ $json.access_token }}`
- **Add new item**:
  - Nombre: `project_id`
  - Valor: `={{ $('Webhook').item.json.project_id }}`
- **Add new item**:
  - Nombre: `folder_id`
  - Valor: `={{ $('Webhook').item.json.folder_id }}`

---

#### **Nodo 5: HTTP Request (Listar archivos de la carpeta)**
- **Tipo**: HTTP Request
- **Method**: GET
- **URL**: `https://www.googleapis.com/drive/v3/files`
- **Query Parameters**:
  - `q`: `='{{ $json.folder_id }}' in parents and trashed=false`
  - `fields`: `=files(id,name,mimeType,webViewLink)`
  - `pageSize`: `=50`
- **Headers**:
  - Clave: `Authorization`
  - Valor: `=Bearer {{ $json.access_token }}`
- **Response**: JSON

**Resultado esperado**:
```json
{
  "files": [
    {
      "kind": "drive#file",
      "id": "1AbC...",
      "name": "Mi Documento.docx",
      "mimeType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    },
    ...
  ]
}
```

---

#### **Nodo 6: Split In Batches**
- **Tipo**: Split In Batches
- **Batch Size**: `1`
- **Input**: `files` (para iterar sobre cada archivo)

**Efecto**: El workflow ahora procesa un archivo a la vez en los nodos siguientes.

---

#### **Nodo 7: Switch (Filtrar por tipo MIME)**
- **Tipo**: Switch
- **Expresión a evaluar**: `={{ $json.mimeType }}`

**Casos**:

**Caso 1**: application/vnd.google-apps.document (Google Docs)
- **Condición**: `equals`
- **Valor**: `application/vnd.google-apps.document`

**Caso 2**: application/pdf
- **Condición**: `equals`
- **Valor**: `application/pdf`

**Caso 3**: application/vnd.openxmlformats-officedocument.wordprocessingml.document (DOCX)
- **Condición**: `equals`
- **Valor**: `application/vnd.openxmlformats-officedocument.wordprocessingml.document`

**Default**: No Operation

---

#### **Nodo 8A: HTTP Request (Descargar Google Docs como texto)**
- **Tipo**: HTTP Request
- **Conectado a**: Caso 1 del Switch
- **Method**: GET
- **URL**: `=https://www.googleapis.com/drive/v3/files/{{ $json.id }}/export?mimeType=text/plain`
- **Headers**:
  - `Authorization`: `=Bearer {{ $node["Set"].json.access_token }}`
- **Response**: Text

---

#### **Nodo 8B: HTTP Request (Descargar PDF/DOCX como binario)**
- **Tipo**: HTTP Request
- **Conectado a**: Caso 2 y 3 del Switch
- **Method**: GET
- **URL**: `=https://www.googleapis.com/drive/v3/files/{{ $json.id }}?alt=media`
- **Headers**:
  - `Authorization`: `=Bearer {{ $node["Set"].json.access_token }}`
- **Response**: Binary
- **Response Format**: Binary

**Nota**: Para PDF y DOCX necesitarías `PyPDF2` o `python-docx`, pero por simplicidad asumimos que n8n puede manejar esto o pasamos el binario al backend para procesarlo.

---

#### **Nodo 9: Code (Chunking de texto)**
- **Tipo**: Code
- **Language**: JavaScript
- **Script**:

```javascript
// Obtener contenido del archivo anterior (según el caso del Switch)
const content = typeof $input.item.json.body === 'string' 
  ? $input.item.json.body 
  : '';

const chunkSize = 500;
const overlap = 50;
const chunks = [];

for (let i = 0; i < content.length; i += chunkSize - overlap) {
  chunks.push({
    project_id: $node["Set"].json.project_id,
    source_type: 'gdrive',
    source_identifier: $input.item.json.id,  // Google Drive file ID
    title: $input.item.json.name,
    content: content.substring(i, i + chunkSize),
    metadata: {
      gdrive_file_id: $input.item.json.id,
      filename: $input.item.json.name,
      mime_type: $input.item.json.mimeType,
      scraped_at: new Date().toISOString()
    }
  });
}

return chunks.map(c => ({ json: c }));
```

---

#### **Nodo 10: HTTP Request (Guardar chunks en backend)**
- **Tipo**: HTTP Request
- **Method**: POST
- **URL**: `http://localhost:8000/api/internal/context-chunks`
- **Headers**:
  - `X-Internal-Secret`: `={{ $environment.INTERNAL_SECRET }}`
  - `Content-Type`: `application/json`
- **Body** (JSON):
  ```json
  {
    "items": {{ $input.all().map(i => i.json) }}
  }
  ```
- **Response**: JSON

---

#### **Nodo 11: Respond to Webhook**
- **Tipo**: Respond to Webhook
- **Status Code**: `200`
- **Body** (JSON):
  ```json
  {
    "status": "completed",
    "message": "Google Drive procesado correctamente",
    "chunks_processed": {{ $('HTTP Request - Guardar chunks').json.inserted || 0 }}
  }
  ```

---

### Paso 4.3: Conectar los Nodos

Sigue este orden de conexión:

```
Webhook Trigger
    ↓
HTTP Request (Recuperar refresh_token)
    ↓
HTTP Request (Renovar access_token)
    ↓
Set (Guardar variables)
    ↓
HTTP Request (Listar archivos)
    ↓
Split In Batches
    ↓
Switch (Filtrar por MIME)
    ├→ Caso 1 → HTTP Request (Google Docs)
    ├→ Caso 2 → HTTP Request (PDF/DOCX)
    └→ Default → No Operation
    
(Todos convergen)
    ↓
Code (Chunking)
    ↓
HTTP Request (Guardar chunks)
    ↓
Respond to Webhook
```

---

## 5. Probar el Workflow

### Test 1: Test directo en n8n

1. En el nodo **Webhook Trigger**, haz click derecho → **Execute Node**
2. En el body, envía:
   ```json
   {
     "project_id": "123e4567-e89b-12d3-a456-426614174000",
     "folder_id": "1ABC...XYZ"
   }
   ```
3. Si todo está bien, verás el flujo completarse hasta el final.

### Test 2: Desde el frontend

1. Autentica un proyecto en el frontend: ve a **Data sources** → **Conectar Google Drive**
2. En la ventana emergente, autoriza con tu cuenta de Google
3. Después de autorizar, verás "✓ Google Drive conectado"
4. Haz click en **Importar archivos**
5. El frontend debería llamar a `/api/datasources/gdrive` del backend
6. El backend invocará el webhook de n8n en `http://n8n:5678/webhook/gdrive`
7. Monitorea el workflow en n8n para ver si se ejecuta correctamente

### Test 3: Revisar resultados en MongoDB

```bash
# Conecta a MongoDB
mongo mongodb://mongo:27017/chatbot_db

# Revisa los chunks guardados
db.context_chunks.find({ "source_type": "gdrive", "project_id": "tu-project-id" })
```

---

## 6. Solución de Problemas

### Error: "State token inválido o expirado"

**Causa**: El usuario tardó demasiado en autorizar (> 10 minutos)

**Solución**: Aumenta el TTL en `oauth_controller.py`:
```python
"expires_at": datetime.utcnow() + timedelta(minutes=30)  # Cambiar de 10 a 30
```

---

### Error: "No se recibió refresh_token"

**Causa**: `access_type=offline` no está en la URL de Google

**Verificación**: En el nodo **HTTP Request (Renovar access_token)**, el `refresh_token` debe venir del backend.

**Solución**: Asegúrate de que en `oauth_controller.py` está:
```python
"access_type": "offline",
"prompt": "consent",
```

---

### Error: "Acceso denegado" al acceder a Google Drive API

**Causa**: 
1. El usuario no autorizó el scope correcto
2. Las credenciales de Google son incorrectas
3. El refresh_token expiró

**Soluciones**:
1. En `oauth_controller.py`, cambia `prompt=consent` para que fuerza re-consentimiento
2. Verifica que `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET` sean correctos
3. Si el refresh_token expira (raro), pide al usuario que reconecte

---

### Error: "INTERNAL_SECRET inválido" en n8n

**Causa**: El valor de `INTERNAL_SECRET` en n8n no coincide con el del backend

**Solución**: Verifica que en `.env` y en docker-compose.yml tienen el mismo valor:
```bash
# En .env
INTERNAL_SECRET=super_secret_internal_key_change_in_prod

# En docker-compose.yml
- INTERNAL_SECRET=super_secret_internal_key_change_in_prod
```

---

## 7. Optimizaciones Futuras

1. **Caché de access_token**: Almacenar el access_token renovado en n8n para evitar llamadas repetidas
2. **Reintentos automáticos**: Si la API de Google falla, reintentar 3 veces
3. **Logging detallado**: Guardar logs de cada archivo procesado
4. **Límites de tamaño**: Limitar archivos > 50MB que entren en el procesamiento
5. **Procesamiento de PDFs**: Usar OCR para extraer texto de PDFs escaneados

---

## 8. Resumen de URLs Importantes

| Componente | URL |
|---|---|
| Backend | `http://localhost:8000` |
| n8n | `http://localhost:5678` |
| Webhook de Google Drive | `http://n8n:5678/webhook/gdrive` |
| OAuth Start | `GET /api/auth/google/start` |
| OAuth Callback | `GET /api/auth/google/callback` |
| Contexto interno | `POST /api/internal/context-chunks` |
| Recuperar proyecto | `GET /api/internal/project/{project_id}` |

---

**Documento de configuración técnica. Para soporte, contacta al equipo de backend.**
