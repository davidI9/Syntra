# Solución Técnica: Credenciales de Google Drive Dinámicas en n8n
## Investigación de Viabilidad y Guía de Implementación

**Contexto:** Este documento resuelve la pregunta de si es posible — y cómo — usar el nodo de Google Drive en n8n pasando credenciales dinámicas por variable, en vez de credenciales estáticas en la interfaz. Incluye un análisis de costes y un plan de implementación listo para código.

---

## 1. Veredicto Rápido (TL;DR)

| Pregunta | Respuesta |
|---|---|
| ¿Se pueden pasar credenciales dinámicas al nodo nativo de Drive de n8n? | ❌ **No.** Imposible por diseño. |
| ¿Hay una alternativa funcional y profesional? | ✅ **Sí.** HTTP Request Node + OAuth2 manual. |
| ¿Es gratuito todo el stack? | ✅ **Sí**, con una excepción de UX explicada abajo. |
| ¿Es viable para un proyecto universitario? | ✅ **Completamente viable.** |

---

## 2. Por Qué Falla el Enfoque Original

### 2.1 Limitación Técnica de n8n

Los nodos nativos de n8n (Google Drive, Google Sheets, etc.) están arquitecturados para usar el **Credential Manager interno** de n8n. Este sistema:

- Almacena las credenciales cifradas en la base de datos de n8n.
- Las **fija en tiempo de diseño** del workflow, no en tiempo de ejecución.
- No expone ningún parámetro en el nodo para inyectar un token dinámicamente desde otro nodo.

Es decir, cuando configuras el nodo de Google Drive nativo, le asignas _cuál credencial almacenada usar_, y eso es inmutable durante la ejecución. No hay un campo "token" que puedas rellenar con una expresión como `{{ $json.access_token }}`.

### 2.2 El Error de Concepto de Negocio (más importante)

El planteamiento original pedía al usuario que introdujera su **Client ID y Client Secret**. Esto tiene dos problemas graves:

1. **UX imposible:** El 99% de los usuarios de una pyme no sabe qué es Google Cloud Console. Jamás crearán una aplicación OAuth2 ellos solos.
2. **Arquitectura incorrecta:** Cada usuario tendría una aplicación de Google diferente, multiplicando la gestión de credenciales infinitamente.

**La arquitectura correcta de cualquier SaaS** es:
> Tú (la agencia/plataforma) tienes **UNA sola aplicación de Google**. Los usuarios te _autorizan a ti_ a acceder a sus Drives. Tú almacenas el `refresh_token` de cada usuario.

---

## 3. La Solución: OAuth2 Server-Side Flow + HTTP Request Node

### 3.1 Diagrama del Flujo Correcto

```mermaid
sequenceDiagram
    participant U as Usuario (Navegador)
    participant F as Frontend (React)
    participant B as Backend (FastAPI)
    participant G as Google OAuth2 Server
    participant DB as MongoDB
    participant N as n8n

    Note over U,N: FASE 1 — Autorización (una sola vez por usuario)

    U->>F: Click "Conectar mi Google Drive"
    F->>B: GET /api/auth/google/start?project_id=xxx
    B->>B: Generar state_token anti-CSRF (UUID, guardar en Redis/memoria con TTL 10min)
    B-->>F: Redirect URL de Google OAuth2
    F->>G: Redirigir usuario a Google Consent Screen
    G->>U: Pantalla "La app X quiere acceder a tu Drive"
    U->>G: Click "Permitir"
    G->>B: GET /api/auth/google/callback?code=AUTH_CODE&state=STATE_TOKEN
    B->>B: Validar state_token (anti-CSRF)
    B->>G: POST /token (intercambiar code → access_token + refresh_token)
    G-->>B: { access_token, refresh_token, expires_in }
    B->>DB: Guardar refresh_token cifrado en projects.gdrive_refresh_token
    B-->>F: { success: true, message: "Google Drive conectado" }

    Note over U,N: FASE 2 — Scraping (cada vez que se activa)

    B->>N: POST /webhook/gdrive { project_id, folder_id }
    N->>DB: Recuperar refresh_token del proyecto
    N->>G: POST https://oauth2.googleapis.com/token (refresh_token → nuevo access_token)
    G-->>N: { access_token (válido 1 hora) }
    N->>G: GET https://www.googleapis.com/drive/v3/files (con Bearer token)
    G-->>N: Lista de archivos
    N->>N: Loop: descargar y procesar cada archivo
    N->>B: POST /api/internal/context-chunks (chunks de texto)
```

---

## 4. Análisis de Viabilidad y Costes — Componente por Componente

### 4.1 Google Cloud Project (OAuth2 App)

| Aspecto | Detalle |
|---|---|
| **Coste de crear la app** | ✅ Gratuito |
| **Coste de usar Drive API** | ✅ Gratuito. Literalmente: _"All use of the Google Drive API is available at no additional cost. Exceeding the quota request limits doesn't incur extra charges."_ (documentación oficial de Google, junio 2026) |
| **Límite de peticiones** | 12.000 queries por 60 segundos. Para un proyecto universitario, es prácticamente ilimitado. |
| **Límite de descarga diaria** | 750 GB por día. Irrelevante para nuestro caso. |

#### ⚠️ El Único Obstáculo Real: La Verificación de la App

Aquí está el único punto donde el proyecto universitario choca con una limitación de Google que debes conocer:

**Si tu app de Google Cloud NO está verificada**, Google aplica estas restricciones:

| Escenario | Efecto |
|---|---|
| App en modo **Testing** (por defecto) | Solo pueden autorizar las cuentas que añadas manualmente como "test users" en Google Cloud Console. Máx. 100 usuarios. Los tokens de esos usuarios **caducan a los 7 días** (obligan a re-autorizar). |
| App en modo **Production** sin verificar | Cualquier usuario puede autorizar, pero verán una pantalla de aviso _"Google no ha verificado esta app"_ con un botón "Avanzado → Ir a [nombre de tu app] (no seguro)". |
| App en modo **Production** verificada | Sin avisos. Flujo limpio. Requiere proceso de revisión de Google (semanas). |

**Conclusión para el proyecto universitario:**
- Para **demo/defensa** con 2-5 cuentas de Google conocidas: usa modo **Testing**, añade esas cuentas como test users. **Sin ninguna fricción.**
- Para **demo pública o producción real**: usa modo Production sin verificar. Los usuarios verán un aviso, pero pueden hacer click en "Avanzado" y continuar. No rompe la funcionalidad.
- La verificación completa solo es necesaria si el producto escala a producción comercial real.

---

### 4.2 n8n (Self-hosted)

| Aspecto | Detalle |
|---|---|
| **Licencia** | Fair-code (Sustainable Use License). Self-hosted es **gratuito** sin límites de workflows ni ejecuciones. |
| **Nodo HTTP Request** | Disponible en todas las versiones, sin restricciones. |
| **Almacenamiento de credenciales** | Las credenciales propias de n8n (como el `ODOO_USER`) se guardan en la DB de n8n cifradas. El `refresh_token` del usuario lo gestionamos nosotros en MongoDB (fuera de n8n). |

---

### 4.3 Google Places API (para Google Maps Scraping)

| Aspecto | Detalle |
|---|---|
| **Coste** | ⚠️ **No es gratuito en producción.** Requiere una cuenta de facturación en Google Cloud. |
| **Crédito gratuito mensual** | Google ofrece $200 USD de crédito mensual gratuito en Google Maps Platform. |
| **Coste por petición (Places Details)** | $0.017 por petición (con el crédito, son ~11.700 consultas gratis al mes). |
| **Para un proyecto universitario** | Los $200 de crédito son más que suficientes para demostraciones. Se requiere añadir una tarjeta de crédito a Google Cloud, pero **no se cobra** hasta superar el crédito. |
| **Alternativa gratuita absoluta** | Usar web scraping directo de la URL de Maps con `httpx` + `BeautifulSoup` en el backend Python, sin pasar por la API oficial. Más frágil, pero funciona para demostración. Ver Sección 6. |

---

## 5. Implementación Detallada: OAuth2 Flow en Backend + n8n

### 5.1 Backend FastAPI — Nuevos Endpoints de Auth Google

#### Endpoint 1: Iniciar flujo OAuth2
```
GET /api/auth/google/start?project_id={uuid}
Headers: Authorization: Bearer <session_token>

Lógica:
1. Validar session_token.
2. Validar que project_id existe.
3. Generar state_token = UUID v4 (almacenar en memoria: {state_token: project_id, expires: now+10min}).
4. Construir URL de autorización de Google:
   https://accounts.google.com/o/oauth2/v2/auth
     ?client_id={GOOGLE_CLIENT_ID}
     &redirect_uri={BACKEND_URL}/api/auth/google/callback
     &response_type=code
     &scope=https://www.googleapis.com/auth/drive.readonly
     &access_type=offline
     &prompt=consent
     &state={state_token}
5. Retornar { "auth_url": "https://accounts.google.com/..." }
   (El frontend abrirá esta URL en una nueva ventana o redirigirá)

Response 200: { "auth_url": "string" }
```

#### Endpoint 2: Callback de Google (recibe el authorization code)
```
GET /api/auth/google/callback?code={auth_code}&state={state_token}
(Este endpoint es llamado DIRECTAMENTE por Google, no por el frontend)

Lógica:
1. Recuperar project_id del state_token (validar que existe y no expiró).
2. POST a https://oauth2.googleapis.com/token:
   - grant_type: authorization_code
   - code: {auth_code}
   - client_id: {GOOGLE_CLIENT_ID}
   - client_secret: {GOOGLE_CLIENT_SECRET}
   - redirect_uri: {BACKEND_URL}/api/auth/google/callback
3. Google devuelve: { access_token, refresh_token, expires_in, token_type }
4. IMPORTANTE: refresh_token solo se devuelve si access_type=offline y prompt=consent.
5. Cifrar refresh_token con Fernet (usando ENCRYPTION_KEY del .env).
6. Guardar en MongoDB: projects.{project_id}.gdrive_refresh_token = cifrado.
7. Redirigir al frontend: {FRONTEND_URL}/?gdrive=connected
   (El frontend detecta el query param y muestra el mensaje de éxito)

Response: HTTP 302 Redirect
```

**Nota crítica:** El `redirect_uri` configurado en Google Cloud Console y el que se usa en el código deben ser **idénticos carácter a carácter**. Este es el error más común en OAuth2.

---

### 5.2 Actualización del Modelo MongoDB — Colección `projects`

Añadir campo al esquema de proyecto:

```json
{
  "_id": "ObjectId",
  "project_id": "UUID",
  "name": "string",
  "api_key_used": "string (SHA-256 hash)",
  "gdrive_refresh_token": "string | null (cifrado con Fernet)",
  "gdrive_connected_at": "ISODate | null",
  "created_at": "ISODate",
  "updated_at": "ISODate",
  "message_history": [ ... ]
}
```

---

### 5.3 n8n Workflow — Google Drive Scraper (Versión Correcta)

Este workflow reemplaza al planteado anteriormente. **No usa el nodo nativo de Drive.** Todo son nodos HTTP Request.

```
[Webhook Trigger]
  URL: /webhook/gdrive
  Method: POST
  Headers validados: X-N8N-Secret
  Body esperado: { "project_id": "UUID", "folder_id": "string" }
        ↓
[HTTP Request Node — Recuperar refresh_token de MongoDB]
  Method: GET
  URL: http://webapp:8000/api/internal/project/{{ $json.project_id }}
  Headers: X-Internal-Secret: {{ $env.INTERNAL_SECRET }}
  Response: { "gdrive_refresh_token": "string cifrado" }
        ↓
[HTTP Request Node — Paso 1: Renovar access_token]
  Method: POST
  URL: https://oauth2.googleapis.com/token
  Body (Form URL-encoded):
    grant_type=refresh_token
    refresh_token={{ $json.gdrive_refresh_token }}
    client_id={{ $env.GOOGLE_CLIENT_ID }}
    client_secret={{ $env.GOOGLE_CLIENT_SECRET }}
  Response: { "access_token": "ya29.xxx", "expires_in": 3600 }
        ↓
[Set Node — Guardar access_token como variable del workflow]
  access_token = {{ $json.access_token }}
  project_id = {{ $('Webhook').item.json.project_id }}
  folder_id = {{ $('Webhook').item.json.folder_id }}
        ↓
[HTTP Request Node — Paso 2: Listar archivos de la carpeta]
  Method: GET
  URL: https://www.googleapis.com/drive/v3/files
  Query Parameters:
    q: '{{ $json.folder_id }}' in parents and trashed=false
    fields: files(id,name,mimeType)
    pageSize: 50
  Headers:
    Authorization: Bearer {{ $json.access_token }}
  Response: { "files": [ {id, name, mimeType}, ... ] }
        ↓
[Split In Batches Node]
  Batch size: 1
  (Itera sobre cada archivo)
        ↓
[Switch Node — Filtrar por tipo MIME]
  Caso 1: mimeType = "application/vnd.google-apps.document"
    → [HTTP Request] GET https://www.googleapis.com/drive/v3/files/{{ $json.id }}/export
        ?mimeType=text/plain
        Authorization: Bearer {{ $node["Set Node"].json.access_token }}
  Caso 2: mimeType = "text/plain" o "text/markdown"
    → [HTTP Request] GET https://www.googleapis.com/drive/v3/files/{{ $json.id }}
        ?alt=media
        Authorization: Bearer {{ ... }}
  Default → [No Operation] (Saltar archivos binarios, imágenes, etc.)
        ↓
[Code Node — Chunking del texto]
  const text = $input.item.json.body;  // texto extraído
  const chunkSize = 500;
  const overlap = 50;
  const chunks = [];
  for (let i = 0; i < text.length; i += chunkSize - overlap) {
    chunks.push({
      project_id: $node["Set Node"].json.project_id,
      source_type: 'gdrive',
      source_identifier: $node["Split"].json.id,
      content: text.substring(i, i + chunkSize),
      metadata: {
        gdrive_file_id: $node["Split"].json.id,
        filename: $node["Split"].json.name,
        scraped_at: new Date().toISOString()
      }
    });
  }
  return chunks.map(c => ({ json: c }));
        ↓
[HTTP Request Node — Guardar chunks en backend]
  Method: POST
  URL: http://webapp:8000/api/internal/context-chunks
  Headers: X-Internal-Secret: {{ $env.INTERNAL_SECRET }}
  Body (JSON): { "chunks": {{ $input.all().map(i => i.json) }} }
        ↓
[Respond to Webhook]
  Status: 200
  Body: { "status": "completed", "message": "Drive procesado correctamente" }
```

---

### 5.4 Variables de Entorno Adicionales

Añadir al `.env` del backend:

```bash
# Google OAuth2 (una sola app para todos los usuarios)
GOOGLE_CLIENT_ID=123456789-xxxx.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-xxxxxxxxxxxx
GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback

# Cifrado de tokens en reposo
ENCRYPTION_KEY=clave_fernet_de_32_bytes_en_base64_generada_una_vez

# Frontend URL (para redirect tras callback)
FRONTEND_URL=http://localhost:5173
```

**Generar ENCRYPTION_KEY:**
```python
from cryptography.fernet import Fernet
print(Fernet.generate_key().decode())
# Guardar este valor en .env, nunca regenerarlo (perdería tokens existentes)
```

Añadir al `docker-compose.yml` en el servicio `n8n`:
```yaml
- GOOGLE_CLIENT_ID=${GOOGLE_CLIENT_ID}
- GOOGLE_CLIENT_SECRET=${GOOGLE_CLIENT_SECRET}
```

---

### 5.5 Dependencia Python Adicional

Añadir al `pyproject.toml`:
```toml
"cryptography>=42.0.0",   # Para Fernet (cifrado de refresh_token)
```

---

## 6. Alternativa Gratuita al Google Places API (Maps Scraping)

Si se quiere evitar registrar una tarjeta de crédito en Google Cloud para el scraping de reseñas, existe una alternativa completamente gratuita usando scraping directo.

### 6.1 Estrategia: Scraping con httpx + BeautifulSoup

**Advertencia:** El scraping directo de Google Maps puede romper si Google cambia su HTML. Es válido para un proyecto universitario, no para producción.

```python
# En el handler: add_gmaps_source_handler.py
import httpx
from bs4 import BeautifulSoup
import re

async def scrape_gmaps_reviews(maps_url: str) -> list[str]:
    """
    Scraping básico de reseñas de Google Maps.
    Limitación: Google carga las reseñas dinámicamente con JS,
    por lo que este método solo captura las reseñas pre-renderizadas.
    Para una demo es suficiente.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
        response = await client.get(maps_url, headers=headers)
    
    # Google Maps usa JS para renderizar reseñas; el HTML raw tiene datos limitados
    # Estrategia: buscar patrones de texto de reseña en el HTML
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Buscar bloques de texto que sean reseñas (heurística)
    reviews = []
    for span in soup.find_all('span', {'class': re.compile('wiI7pd')}):
        text = span.get_text(strip=True)
        if len(text) > 30:  # Filtrar textos muy cortos
            reviews.append(text)
    
    return reviews
```

### 6.2 Alternativa Recomendada: Outscraper (Gratuito con límite)

**Outscraper** es una API de terceros que extrae reseñas de Google Maps. Tiene un **tier gratuito de 50 peticiones/mes**. Para una demo universitaria es más que suficiente.

```
API endpoint: https://api.app.outscraper.com/maps/reviews-v3
Parámetros: url={maps_url}&limit=20
Header: X-API-KEY: {OUTSCRAPER_API_KEY}
```

Registro gratuito en: `https://outscraper.com`

---

## 7. Actualización del Frontend: Botón "Conectar Google Drive"

El flujo de UI cambia respecto al diseño original. Ya no se piden credenciales al usuario.

```typescript
// components/datasources/GDriveForm.tsx

const GDriveForm = ({ projectId }: { projectId: string }) => {
  const [status, setStatus] = useState<'idle' | 'connecting' | 'connected' | 'error'>('idle');
  const [folderId, setFolderId] = useState('');

  const handleConnect = async () => {
    setStatus('connecting');
    // 1. Pedir al backend la URL de autorización de Google
    const res = await fetch(`/api/auth/google/start?project_id=${projectId}`, {
      headers: { Authorization: `Bearer ${sessionStorage.getItem('token')}` }
    });
    const { auth_url } = await res.json();
    
    // 2. Abrir la pantalla de Google en una ventana popup
    const popup = window.open(auth_url, 'google_auth', 'width=500,height=600');
    
    // 3. Escuchar cuando el popup se cierre (el backend redirige al frontend con ?gdrive=connected)
    const interval = setInterval(() => {
      if (popup?.closed) {
        clearInterval(interval);
        // Comprobar si la URL actual tiene ?gdrive=connected
        const urlParams = new URLSearchParams(window.location.search);
        if (urlParams.get('gdrive') === 'connected') {
          setStatus('connected');
          // Limpiar el query param de la URL
          window.history.replaceState({}, '', window.location.pathname);
        } else {
          setStatus('error');
        }
      }
    }, 500);
  };

  const handleScrape = async () => {
    await fetch('/api/datasources/gdrive', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${sessionStorage.getItem('token')}`
      },
      body: JSON.stringify({ project_id: projectId, folder_id: folderId })
    });
  };

  return (
    <div>
      {status === 'idle' && (
        <button onClick={handleConnect}>
          Conectar con Google Drive
        </button>
      )}
      {status === 'connected' && (
        <>
          <p>✅ Google Drive conectado</p>
          <input
            placeholder="ID de carpeta de Google Drive"
            value={folderId}
            onChange={e => setFolderId(e.target.value)}
          />
          <button onClick={handleScrape}>Importar documentos</button>
        </>
      )}
    </div>
  );
};
```

---

## 8. Resumen de Costes del Stack Completo

| Componente | Coste | Notas |
|---|---|---|
| n8n self-hosted | ✅ Gratuito | Fair-code, sin límites en self-hosted |
| Google Drive API | ✅ Gratuito | Sin cargos aunque se supere la cuota |
| Google OAuth2 App (Cloud Console) | ✅ Gratuito | Solo requiere cuenta de Google |
| App verificada por Google | ⚠️ Gratuita, pero lleva semanas | Solo necesaria para producción comercial. Para demo: no verificada es suficiente. |
| Google Maps Places API | ⚠️ $200 crédito/mes (requiere tarjeta) | Alternativa gratuita: Outscraper (50 req/mes gratis) o scraping directo |
| MongoDB | ✅ Gratuito | Self-hosted en Docker |
| FastAPI / Python | ✅ Gratuito | Open source |
| Vite / React / Tailwind | ✅ Gratuito | Open source |
| Anthropic Claude API | ❌ De pago (por tokens) | ~$0.003 por mensaje en Sonnet. Para demo con pocos mensajes, es insignificante. |
| Odoo | Depende | Self-hosted es gratuito (Community). Cloud tiene coste. |

**Coste real para un proyecto universitario: ~$0 a ~$5/mes** (solo si se usa la API de IA intensivamente).

---

## 9. Checklist de Implementación

### Google Cloud Console (una sola vez)
- [ ] Crear proyecto en https://console.cloud.google.com
- [ ] Activar "Google Drive API" en la biblioteca de APIs
- [ ] Crear credenciales OAuth2: Tipo "Web application"
- [ ] Añadir `redirect_uri`: `http://localhost:8000/api/auth/google/callback`
- [ ] Copiar `client_id` y `client_secret` al `.env`
- [ ] En "OAuth consent screen": agregar las cuentas de test como "Test users"
- [ ] Scopes requeridos: `https://www.googleapis.com/auth/drive.readonly`

### Backend FastAPI
- [ ] Añadir endpoints `/api/auth/google/start` y `/api/auth/google/callback`
- [ ] Añadir endpoint `/api/internal/project/{project_id}` (uso interno de n8n)
- [ ] Instalar dependencia `cryptography`
- [ ] Generar y guardar `ENCRYPTION_KEY` en `.env`
- [ ] Actualizar modelo `Project` en MongoDB con campo `gdrive_refresh_token`

### n8n
- [ ] Crear workflow `gdrive_scraper` con los nodos HTTP Request descritos
- [ ] Configurar variables de entorno en docker-compose: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`
- [ ] Activar el workflow

### Frontend
- [ ] Reemplazar `GDriveForm.tsx` con el componente del flujo OAuth2 (botón "Conectar")
- [ ] Manejar el redirect callback (`?gdrive=connected` en la URL)

---

*Documento de investigación técnica para uso académico. Todos los límites de API y condiciones de servicio mencionados corresponden a la documentación oficial de Google a fecha de junio de 2026.*
