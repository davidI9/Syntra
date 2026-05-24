import httpx
from application.command.register_contact_command import RegisterContactCommand


class RegisterContactHandler:
    """Handler para registrar contactos (leads)"""

    def __init__(self, n8n_webhook_url: str, webhook_secret: str | None = None):
        self.n8n_webhook_url = n8n_webhook_url
        self.webhook_secret = webhook_secret

    async def handle(self, command: RegisterContactCommand) -> dict:
        """
        Registrar contacto y enviarlo a n8n/Odoo
        """
        contact = command.to_contact()
        payload = contact.to_dict()

        try:
            headers = {"Content-Type": "application/json"}
            if self.webhook_secret:
                headers["X-Webhook-Secret"] = self.webhook_secret

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    self.n8n_webhook_url,
                    json=payload,
                    headers=headers,
                )

                # n8n retorna 200 OK si todo va bien
                if response.status_code in [200, 201, 202]:
                    return {
                        "success": True,
                        "message": "Tus datos han sido guardados correctamente. Nos pondremos en contacto contigo.",
                    }
                else:
                    return {
                        "success": False,
                        "message": "Error al guardar los datos. Por favor, inténtalo más tarde.",
                    }

        except httpx.TimeoutException:
            return {
                "success": False,
                "message": "Error al guardar los datos. Por favor, inténtalo más tarde.",
            }
        except Exception as e:
            print(f"Error en RegisterContactHandler: {e}")
            return {
                "success": False,
                "message": "Error al guardar los datos. Por favor, inténtalo más tarde.",
            }
