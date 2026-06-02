# Implementación OAuth2 para Google Drive - Resumen Ejecutivo

**Fecha**: 2 de junio de 2026  
**Estado**: ✅ Implementación completada

---

## 📋 Resumen de Cambios

Se ha implementado un **flujo OAuth2 seguro y profesional** para la integración de Google Drive, reemplazando el enfoque problemático de credenciales estáticas por parte del usuario.

### Problema Original
❌ Se pedía a los usuarios sus `Client ID` y `Client Secret` personales  
❌ Imposible técnicamente: n8n no soporta credenciales dinámicas en nodos nativos  
❌ Mala UX: 99% de usuarios no sabe crear aplicaciones OAuth2  

### Solución Implementada
✅ **Backend OAuth2 Server-Side Flow**
- El backend (FastAPI) es ahora la "aplicación de Google" autorizada
- Los usuarios simplemente hacen click en "Conectar Google Drive"
- Los `refresh_tokens` se cifran y almacenan en MongoDB
- n8n recupera los tokens del backend cuando necesita acceder

---

## 🔧 Cambios de Código

### 1. **Backend FastAPI** (`src/backend/`)

#### Nuevo archivo: `infrastructure/controllers/oauth_controller.py`
- 2 endpoints nuevos:
  - `GET /api/auth/google/start` - Inicia flujo OAuth2
  - `GET /api/auth/google/callback` - Recibe callback de Google

#### Actualizado: `domain/models/project.py`
- Nuevos campos:
  - `gdrive_refresh_token: str | None` (cifrado)
  - `gdrive_connected_at: datetime | None`

#### Actualizado: `infrastructure/persistence/mongo_project_repository.py`
- Actualizado `find_by_id()` y `find_by_api_key_hash()` para incluir campos nuevos

#### Actualizado: `infrastructure/controllers/internal_controller.py`
- Nuevo endpoint `GET /api/internal/project/{project_id}` para n8n
- Desencripta y devuelve el `refresh_token`

#### Actualizado: `main.py`
- Nuevas variables de configuración:
  - `google_client_id`
  - `google_client_secret`
  - `google_redirect_uri`
  - `encryption_key` (Fernet)
  - `frontend_url`
- Registra rutas OAuth2

#### Actualizado: `.env`
- Añadidas variables de Google OAuth2 (vacías, requieren valores del usuario)
- Generada `ENCRYPTION_KEY` válida

### 2. **Frontend React** (`src/frontend/src/`)

#### Actualizado: `components/datasources/DataSourcePanel.tsx`
- **Cambio radical**: Modal antiguo de credenciales → Botón "Conectar"
- Abre popup de Google OAuth2
- Escucha callback `?gdrive=connected` en la URL
- UX más limpia y moderna

### 3. **Documentación**

#### Nuevo archivo: `GOOGLEDRIVE_N8N_SETUP.md`
- Guía paso a paso de 8 secciones
- Instrucciones para Google Cloud Console
- Configuración completa de n8n
- Diagrama de nodos y conexiones
- Solución de problemas

#### Anterior: `GOOGLEDRIVE.md` (mantenido)
- Análisis técnico completo y fundamentos

---

## 🚀 Próximos Pasos para el Usuario

### PASO 1: Configurar Google Cloud Project (5-10 min)

```bash
# Ve a https://console.cloud.google.com
# 1. Crear proyecto: "Chatbot Drive Scraper"
# 2. Habilitar: Google Drive API
# 3. Crear OAuth2 credentials:
#    - Type: Web application
#    - Redirect URI: http://localhost:8000/api/auth/google/callback
# 4. Copiar Client ID y Client Secret
```

Luego edita `src/backend/.env`:
```env
GOOGLE_CLIENT_ID=tu_client_id_aqui
GOOGLE_CLIENT_SECRET=tu_client_secret_aqui
```

### PASO 2: Reiniciar Backend

```bash
cd src/backend
docker-compose restart webapp
# O si ejecutas localmente:
# python -m uvicorn main:app --reload
```

### PASO 3: Configurar n8n (Sigue guía `GOOGLEDRIVE_N8N_SETUP.md`)

Los pasos están documentados en detalle. Resumen:
1. Crear nuevo workflow "Google Drive Scraper"
2. Añadir 11 nodos HTTP/Set/Split/Switch/Code
3. Conectarlos según el diagrama

### PASO 4: Probar End-to-End

1. Frontend: Click "Conectar Google Drive" → Popup de Google
2. Usuario autoriza en Google
3. Popup se cierra, frontend muestra "✓ Conectado"
4. Click "Importar archivos" → n8n procesa Drive
5. Documentos aparecen en "Contexto IA"

---

## 🔐 Aspectos de Seguridad

### Cifrado
- ✅ `refresh_token` se cifra con **Fernet** (simétrico, seguro)
- ✅ Clave de encriptación (`ENCRYPTION_KEY`) se guarda en `.env`
- ✅ Tokens nunca se exponen en logs

### Autenticación
- ✅ `/api/auth/google/start` requiere sesión válida (Bearer token)
- ✅ `/api/auth/google/callback` valida `state_token` (anti-CSRF)
- ✅ `/api/internal/project/{project_id}` requiere `X-Internal-Secret`

### Scopes
- ✅ Scope limitado: `drive.readonly` (solo lectura)
- ✅ Los usuarios nunca ven credenciales

---

## 📊 Cambios Técnicos por Archivo

| Archivo | Tipo | Cambio |
|---|---|---|
| `oauth_controller.py` | ✨ Nuevo | OAuth2 flow completo |
| `main.py` | 🔧 Modificado | +config OAuth2, +rutas |
| `project.py` | 🔧 Modificado | +campos gdrive |
| `mongo_project_repository.py` | 🔧 Modificado | +campos en queries |
| `internal_controller.py` | 🔧 Modificado | +endpoint proyecto |
| `.env` | 🔧 Modificado | +variables Google |
| `DataSourcePanel.tsx` | 🔧 Modificado | OAuth2 flow, sin modal |
| `GOOGLEDRIVE_N8N_SETUP.md` | ✨ Nuevo | Guía de setup |

---

## ⚡ Arquitectura del Flujo

```
┌─────────────────────────────────────────────────────┐
│ USUARIO (Frontend React)                            │
└────────┬────────────────────────────────────────────┘
         │ 1. Click "Conectar"
         ▼
┌─────────────────────────────────────────────────────┐
│ BACKEND (FastAPI)                                   │
│ GET /api/auth/google/start                          │
│ → Genera state_token                                │
│ → Retorna URL de Google                             │
└────────┬────────────────────────────────────────────┘
         │ 2. Abre popup con URL
         ▼
┌─────────────────────────────────────────────────────┐
│ GOOGLE OAUTH2                                       │
│ Usuario autoriza                                    │
│ Google redirige a: /api/auth/google/callback        │
└────────┬────────────────────────────────────────────┘
         │ 3. Callback con code
         ▼
┌─────────────────────────────────────────────────────┐
│ BACKEND (FastAPI)                                   │
│ GET /api/auth/google/callback                       │
│ → Intercambia code por refresh_token                │
│ → Cifra y guarda en MongoDB                         │
│ → Redirige al frontend                              │
└────────┬────────────────────────────────────────────┘
         │ 4. Redirige con ?gdrive=connected
         ▼
┌─────────────────────────────────────────────────────┐
│ USUARIO (Frontend)                                  │
│ Muestra: "✓ Google Drive conectado"                │
│ Botón "Importar" habilitado                         │
└─────────────────────────────────────────────────────┘

         | 5. Click "Importar"
         ▼
┌─────────────────────────────────────────────────────┐
│ BACKEND (FastAPI)                                   │
│ POST /api/datasources/gdrive                        │
│ → Invoca webhook n8n                                │
└────────┬────────────────────────────────────────────┘
         │ 6. Webhook
         ▼
┌─────────────────────────────────────────────────────┐
│ N8N Workflow (Google Drive Scraper)                │
│ 1. Recupera refresh_token del backend               │
│ 2. Renueva access_token en Google                   │
│ 3. Descarga documentos                              │
│ 4. Chunking y procesamiento                         │
│ 5. POST /api/internal/context-chunks                │
└────────┬────────────────────────────────────────────┘
         │ 7. Guarda chunks
         ▼
┌─────────────────────────────────────────────────────┐
│ BACKEND (FastAPI) + MongoDB                         │
│ Chunks guardados, listos para IA                    │
└─────────────────────────────────────────────────────┘
```

---

## 📝 Archivos de Referencia

1. **GOOGLEDRIVE.md** - Análisis técnico y viabilidad (mantener)
2. **GOOGLEDRIVE_N8N_SETUP.md** - Guía paso a paso (usar para setup)
3. **oauth_controller.py** - Implementación OAuth2
4. **.env** - Variables de entorno (completar con valores reales)

---

## ✅ Checklist Final

- [x] Backend OAuth2 endpoints implementados
- [x] MongoDB schema actualizado
- [x] Cifrado Fernet configurado
- [x] Frontend actualizado (sin modal de credenciales)
- [x] n8n internal endpoint para recuperar tokens
- [x] Documentación completa de n8n
- [x] Guía de Google Cloud Console

**Falta**:
- [ ] Usuario llena `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET` en `.env`
- [ ] Usuario sigue guía n8n para crear workflow
- [ ] Pruebas end-to-end

---

## 🎯 Resultado Final

Un sistema profesional, seguro y escalable donde:
- ✅ Usuarios conectan su Google Drive con 1 click
- ✅ Tokens se cifran automáticamente
- ✅ n8n obtiene acceso sin ver credenciales
- ✅ Documentos se importan automáticamente
- ✅ Todo sin cambios de credenciales por usuario

**Para preguntas**, consulta GOOGLEDRIVE_N8N_SETUP.md o los comentarios en el código.
