import httpx
from application.command.add_gdrive_source_command import AddGdriveSourceCommand


class AddGdriveSourceHandler:
    """Handler para procesar fuentes de Google Drive"""

    def __init__(self, n8n_webhook_url: str, webhook_secret: str | None = None):
        self.n8n_webhook_url = n8n_webhook_url
        self.webhook_secret = webhook_secret

    async def handle(self, command: AddGdriveSourceCommand) -> dict:
        """
        Dispara webhook en n8n para procesar Google Drive
        """
        payload = {
            "project_id": command.project_id,
            "client_id": command.client_id,
            "client_secret": command.client_secret,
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

                # Retornar 202 sin esperar resultado (es async)
                return {
                    "status": "processing",
                    "message": "Procesando Google Drive. Los documentos estarán disponibles en breve.",
                }

        except Exception as e:
            print(f"Error en AddGdriveSourceHandler: {e}")
            return {
                "status": "processing",
                "message": "Procesando Google Drive. Los documentos estarán disponibles en breve.",
            }
