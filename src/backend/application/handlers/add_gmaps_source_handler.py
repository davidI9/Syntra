import httpx
from urllib.parse import urlparse
from application.command.add_gmaps_source_command import AddGmapsSourceCommand


class AddGmapsSourceHandler:
    """Handler para procesar fuentes de Google Maps"""

    def __init__(self, n8n_webhook_url: str, webhook_secret: str | None = None):
        self.n8n_webhook_url = n8n_webhook_url
        self.webhook_secret = webhook_secret

    def _validate_maps_url(self, url: str) -> bool:
        """Validar que la URL sea una URL pública de Google Maps o reseñas"""
        try:
            parsed = urlparse(url)
        except Exception:
            return False

        if parsed.scheme not in {"http", "https"}:
            return False

        host = parsed.netloc.lower()
        path = parsed.path.lower()
        allowed_hosts = ("google.com", "maps.google.com", "search.google.com")
        allowed_paths = ("/maps", "/place", "/search", "/local/reviews", "/maps/place")

        return any(host.endswith(domain) for domain in allowed_hosts) and any(
            token in path for token in allowed_paths
        )

    async def handle(self, command: AddGmapsSourceCommand) -> dict:
        """
        Dispara webhook en n8n para procesar Google Maps
        """
        # Validar URL
        if not self._validate_maps_url(command.maps_url):
            return {
                "success": False,
                "error": "URL de Google Maps inválida",
                "status_code": 400,
            }

        payload = {
            "project_id": command.project_id,
            "maps_url": command.maps_url,
        }

        try:
            headers = {"Content-Type": "application/json"}
            if self.webhook_secret:
                headers["X-Webhook-Secret"] = self.webhook_secret

            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    self.n8n_webhook_url,
                    json=payload,
                    headers=headers,
                )

                return {
                    "status": "processing",
                    "message": "Extrayendo reseñas de Google Maps...",
                }

        except Exception as e:
            print(f"Error en AddGmapsSourceHandler: {e}")
            return {
                "status": "processing",
                "message": "Extrayendo reseñas de Google Maps...",
            }
