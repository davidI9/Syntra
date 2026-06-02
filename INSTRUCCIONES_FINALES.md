# 🎯 Implementación OAuth2 para Google Drive - Instrucciones Finales

Copilot ha completado la implementación técnica del flujo OAuth2 para Google Drive. Este documento te guía en los **próximos pasos que DEBES hacer** para que funcione.

---

## ✅ Lo Que YA Está Hecho

### Backend FastAPI
- ✅ 2 nuevos endpoints OAuth2 (`/api/auth/google/start` y `/api/auth/google/callback`)
- ✅ Cifrado Fernet para `refresh_token`
- ✅ Endpoint interno `/api/internal/project/{project_id}` para n8n
- ✅ Campos nuevos en modelo `Project` (MongoDB)
- ✅ Variables de configuración en `main.py`

### Frontend React
- ✅ Componente `DataSourcePanel.tsx` actualizado
- ✅ Flujo: "Conectar Google Drive" → Popup → Callback
- ✅ Sin modal de credenciales (UX mejorada)

### Documentación
- ✅ `GOOGLEDRIVE.md` - Análisis técnico
- ✅ `GOOGLEDRIVE_N8N_SETUP.md` - Guía n8n (11 nodos detallados)
- ✅ `IMPLEMENTACION_OAUTH2_RESUMEN.md` - Este resumen

---

## 🚨 Lo Que FALTA (Y QUE DEBES HACER)

### PASO 1️⃣: Obtener Credenciales de Google (5-10 minutos)

**Enlace**: https://console.cloud.google.com

#### Acciones:
1. **Crear Proyecto**
   - Nombre: "Chatbot Drive Scraper"
   - Click en crear

2. **Habilitar Google Drive API**
   - Menú → APIs y servicios → Biblioteca
   - Buscar "Google Drive API"
   - Click → Habilitar

3. **Crear Credenciales OAuth2**
   - Menú → APIs y servicios → Credenciales
   - Click en "+ Crear credenciales"
   - Tipo: "ID de cliente de OAuth 2.0"
   - Tipo de aplicación: "Aplicación web"
   - Nombre: "Chatbot Backend"
   
   **URIs de origen autorizados** (copia exactamente):
   ```
   http://localhost:8000
   ```
   
   **URIs de redirección autorizados** (copia exactamente):
   ```
   http://localhost:8000/api/auth/google/callback
   ```
   
   - Click "Crear"
   - Se abrirá un modal con `client_id` y `client_secret`
   - **COPIA ESTOS VALORES AHORA**

4. **Configurar Pantalla de Consentimiento**
   - Menú → APIs y servicios → Pantalla de consentimiento OAuth
   - Tipo: "Externo"
   - Rellena:
     - Nombre de la app: "Chatbot"
     - Email de soporte: tu email
     - Correos del desarrollador: tu email
   - En "Scopes": Busca y añade `https://www.googleapis.com/auth/drive.readonly`
   - En "Test users": Añade tu email de Google
   - Guardar

### PASO 2️⃣: Actualizar .env (2 minutos)

**Archivo**: `src/backend/.env`

Busca estas líneas (aproximadamente línea 28-31):
```env
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
```

**Reemplaza** con tus valores de Google (paso anterior):
```env
GOOGLE_CLIENT_ID=123456789-xxxxxxxxxxxx.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-xxxxxxxxxxxxxxxxxxxx
```

**Ejemplo real**:
```env
GOOGLE_CLIENT_ID=1234567890-abcdefghijklmnopqrstuvwxyz.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-1a2b3c4d5e6f7g8h9i0j
```

✅ **Guarda el archivo**

### PASO 3️⃣: Reiniciar Backend (2 minutos)

**Option A: Con Docker**
```bash
cd /home/david/Codigos/producto-sinf
docker-compose restart webapp
```

**Option B: Sin Docker**
```bash
cd src/backend
# Asegúrate de tener Python 3.11+
python -m uvicorn main:app --reload
```

✅ **Verifica**: Deberías ver en logs: `✓ Conectado a MongoDB`

### PASO 4️⃣: Configurar n8n Workflow (15-20 minutos)

**Documento**: Lee `GOOGLEDRIVE_N8N_SETUP.md` (págs 1-8)

Este documento tiene:
- ✅ Diagrama de 11 nodos
- ✅ Configuración de cada nodo (URL, headers, body)
- ✅ Solución de problemas
- ✅ Instrucciones de testing

**Resumen rápido**:
1. En n8n, crea workflow: "Google Drive Scraper"
2. Añade nodos según el diagrama:
   - Webhook Trigger
   - HTTP Request (3x)
   - Set Node
   - Split In Batches
   - Switch
   - Code Node
   - Respond to Webhook
3. Conecta según el diagrama en `GOOGLEDRIVE_N8N_SETUP.md`
4. Activa el workflow

---

## 🧪 Testing (Verificar que Funciona)

### Test 1: OAuth2 Backend

**Haz esto en el navegador**:
```
http://localhost:8000/docs
```

Busca el endpoint `GET /api/auth/google/start`
- Click "Try it out"
- Parámetro `project_id`: `test-project-123`
- Header `Authorization`: `Bearer dummy_token` (o cualquier valor)
- Click "Execute"

**Esperado**: Error 401 (porque no hay sesión válida) ✅ Esto es correcto

### Test 2: Frontend

1. Abre `http://localhost:5173`
2. Crea un proyecto
3. Abre el proyecto
4. Busca sección "Google Drive"
5. Haz click en botón "Conectar"
6. Se abrirá popup de Google
7. Autoriza tu cuenta Google
8. Popup se cierra
9. Deberías ver: "✓ Google Drive conectado exitosamente"

**Si funciona**: ✅ OAuth2 está correcto

### Test 3: n8n Workflow

1. En n8n, abre el workflow "Google Drive Scraper"
2. Nodo "Webhook Trigger" → Click derecho → "Execute Node"
3. Envia body:
```json
{
  "project_id": "test-project-123",
  "folder_id": "1ABC...XYZ"
}
```

4. El workflow debería ejecutarse hasta el final

**Si funciona**: ✅ n8n está correcto

### Test 4: End-to-End (Importar archivos reales)

1. En frontend, click "Importar archivos"
2. Revisa MongoDB para ver los chunks:
```bash
mongo
use chatbot_db
db.context_chunks.find({ "source_type": "gdrive" })
```

**Si hay resultados**: ✅ Todo funciona

---

## 📋 Checklist Final

- [ ] Credenciales de Google obtenidas (PASO 1)
- [ ] `.env` actualizado con `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET` (PASO 2)
- [ ] Backend reiniciado (PASO 3)
- [ ] n8n workflow creado con 11 nodos (PASO 4)
- [ ] Test OAuth2 en Swagger (`/docs`)
- [ ] Test Frontend (click "Conectar")
- [ ] Test n8n (webhook trigger)
- [ ] Test end-to-end (importar archivos)

---

## ❓ Preguntas Frecuentes

### ¿Por qué obtengo error "401 Unauthorized" en OAuth callback?

**Causa**: El `client_id` o `client_secret` son incorrectos o están vacíos

**Solución**:
1. Revisa que copiaste correctamente en `.env`
2. Reinicia backend
3. Verifica en Google Cloud Console que el proyecto está activo

### ¿El popup de Google no se abre?

**Causa**: El navegador bloqueó popups

**Solución**:
1. Abre DevTools (F12)
2. Revisa la pestaña "Console" para ver errores
3. Añade `localhost` a excepciones de popups

### ¿n8n dice "Secret inválido"?

**Causa**: `INTERNAL_SECRET` no es igual en backend y n8n

**Solución**:
1. En `.env` (backend): `INTERNAL_SECRET=super_secret_internal_key_change_in_prod`
2. En `docker-compose.yml` (n8n): Añade la misma variable
3. Reinicia ambos servicios

### ¿Google Drive no se importa correctamente?

**Causa**: El `folder_id` está incorrecto o no existe

**Solución**:
1. Verifica que el usuario tiene acceso a esa carpeta
2. En Google Drive, copia el ID de la carpeta de la URL:
   - URL: `https://drive.google.com/drive/folders/1ABC...XYZ`
   - ID: `1ABC...XYZ`

---

## 🎓 Archivos para Consultar

| Archivo | Propósito |
|---|---|
| `GOOGLEDRIVE.md` | Análisis técnico y viabilidad |
| `GOOGLEDRIVE_N8N_SETUP.md` | Guía paso a paso n8n ⭐ |
| `IMPLEMENTACION_OAUTH2_RESUMEN.md` | Resumen técnico |
| `src/backend/.env` | Variables de configuración |
| `src/backend/main.py` | Configuración FastAPI |
| `src/backend/infrastructure/controllers/oauth_controller.py` | Endpoints OAuth2 |
| `src/backend/infrastructure/controllers/internal_controller.py` | Endpoint interno n8n |
| `src/frontend/src/components/datasources/DataSourcePanel.tsx` | UI actualizado |

---

## 🎯 Próximos Pasos Después de Testing

Cuando todo funcione:

1. **En Producción**: Añade URLs de producción a Google Cloud:
   - URIs de origen: `https://tu-dominio.com`
   - URIs de redirección: `https://tu-dominio.com/api/auth/google/callback`

2. **Verificar App**: Puede que necesites verificar la app de Google (proceso de 1-2 semanas)

3. **Mejorar n8n**: Considera agregar:
   - Reintentos automáticos
   - Logging detallado
   - Caché de access_token

4. **Escalar**: Si todo funciona bien, integra Google Maps (similar a Drive)

---

## ✨ Resultado Final

Un sistema profesional donde:
- ✅ Usuarios hacen click "Conectar Google Drive"
- ✅ Se abre ventana de Google (sin ver credenciales)
- ✅ Tokens se cifran automáticamente
- ✅ n8n obtiene acceso seguro
- ✅ Documentos se importan sin intervención manual

**Tiempo estimado**: 30-45 minutos para completar todos los pasos

---

**Documento de instrucciones finales. Desarrollado por Copilot. Fecha: 2 de junio de 2026**
