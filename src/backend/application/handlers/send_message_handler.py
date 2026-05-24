from datetime import datetime
from application.command.send_message_command import SendMessageCommand
from domain.repositories.project_repository import ProjectRepository
from domain.repositories.context_repository import ContextRepository
from google import genai
from google.genai import types


class SendMessageHandler:
    """Handler para enviar mensajes al chatbot IA con Gemini"""

    def __init__(
        self,
        project_repo: ProjectRepository,
        context_repo: ContextRepository,
        gemini_api_key: str,
        gemini_model: str = "gemini-2.5-flash",
        max_tokens: int = 4096,
    ):
        self.project_repo = project_repo
        self.context_repo = context_repo
        self.max_tokens = max_tokens

        # Configurar Gemini
        self.client = genai.Client(api_key=gemini_api_key)
        self.gemini_model = gemini_model

    async def handle(self, command: SendMessageCommand) -> dict:
        """
        Manejar mensaje del usuario:
        1. Validar que el proyecto existe
        2. Recuperar historial de mensajes
        3. Recuperar contexto (chunks)
        4. Construir prompt
        5. Llamar a Gemini
        6. Guardar mensaje y respuesta en historial
        """
        # Validar proyecto
        project = await self.project_repo.find_by_id(command.project_id)
        if not project:
            return {
                "success": False,
                "error": "Proyecto no encontrado",
                "status_code": 404,
            }

        # Recuperar historial (últimos 10 pares)
        message_history = await self.project_repo.get_message_history(
            command.project_id, limit=20
        )

        # Recuperar contexto
        context_chunks = await self.context_repo.get_chunks_for_project(
            command.project_id, limit=50, max_chars=6000
        )

        # Construir string de contexto
        context_text = ""
        for chunk in context_chunks:
            title = getattr(chunk, "title", "") or getattr(chunk, "source_identifier", "")
            context_text += f"[{title}]\n{chunk.content}\n---\n"

        # Construir system instruction separando el contexto del mensaje del usuario
        system_instruction = self._build_system_prompt()
        if context_text:
            system_instruction += (
                "\n\nCONTEXTO DEL PROYECTO (extraído de documentos del usuario):\n"
                f"{context_text}"
            )

        # Construir historial de conversación para Gemini
        conversation_messages = self._build_conversation_history(
            message_history, command.message
        )

        try:
            # Llamar a Gemini
            response = self.client.models.generate_content(
                model=self.gemini_model,
                contents=conversation_messages,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    max_output_tokens=self.max_tokens,
                    temperature=0.7,
                ),
            )

            # Intentar leer la respuesta completa. Si el SDK indica que la generación
            # terminó por límite de tokens (MAX_TOKENS) acceder a `response.text` lanzará
            # una excepción; en ese caso haremos un reintento para continuar la respuesta.
            try:
                ai_response = response.text
                finish_reason = None
                # intentar obtener finish_reason si está disponible
                try:
                    finish_reason = response.candidates[0].finish_reason
                except Exception:
                    finish_reason = None
            except ValueError as ve:
                # Reconstruir el texto parcial disponible desde `candidates`.
                try:
                    candidate = response.candidates[0]
                    parts = candidate.content.parts
                    texts = []
                    for part in parts:
                        if hasattr(part, "text") and part.text:
                            texts.append(part.text)
                    ai_response = "\n".join(texts)
                    finish_reason = candidate.finish_reason
                except Exception:
                    # si no podemos reconstruir, relanzar
                    raise ve

            # Si la respuesta quedó cortada por límite de tokens, intentar continuarla una vez.
            try_continue = False
            if finish_reason is not None:
                try:
                    # El finish_reason puede ser un enum con atributo `name`, o un int/str.
                    fr_name = getattr(finish_reason, "name", None)
                    if fr_name:
                        if "MAX" in fr_name.upper() and "TOKEN" in fr_name.upper():
                            try_continue = True
                    else:
                        fr_str = str(finish_reason).upper()
                        if "MAX" in fr_str or "TOKEN" in fr_str or "MAX_TOKENS" in fr_str:
                            try_continue = True
                except Exception:
                    try_continue = False

            if try_continue:
                # Construir prompt para pedir que continúe la respuesta
                continuation_prompt = (
                    conversation_messages
                    + "\n\nAsistente parcial:\n" + ai_response + "\n\nUsuario: Por favor, continúa la respuesta anterior.\n\nAsistente:"
                )

                # Limitar el reintento a un tamaño razonable
                continuation_tokens = min(self.max_tokens * 2, 16384)
                cont_response = self.client.models.generate_content(
                    model=self.gemini_model,
                    contents=continuation_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        max_output_tokens=continuation_tokens,
                        temperature=0.7,
                    ),
                )

                # Extraer texto continuado (intentamos acceder a .text; si falla, reconstruimos)
                try:
                    cont_text = cont_response.text
                except Exception:
                    try:
                        cnd = cont_response.candidates[0]
                        parts = cnd.content.parts
                        texts = [p.text for p in parts if hasattr(p, "text") and p.text]
                        cont_text = "\n".join(texts)
                    except Exception:
                        cont_text = ""

                # Concatenar la parte continuada al texto original
                if cont_text:
                    ai_response = ai_response + "\n\n" + cont_text

            # Guardar mensaje del usuario en historial
            await self.project_repo.update_message_history(
                command.project_id,
                {
                    "role": "user",
                    "content": command.message,
                    "timestamp": datetime.utcnow().isoformat(),
                },
            )

            # Guardar respuesta IA en historial
            await self.project_repo.update_message_history(
                command.project_id,
                {
                    "role": "assistant",
                    "content": ai_response,
                    "timestamp": datetime.utcnow().isoformat(),
                },
            )

            return {
                "success": True,
                "response": ai_response,
                "project_id": command.project_id,
            }

        except Exception as e:
            print(f"Error en SendMessageHandler (Gemini): {e}")
            error_text = str(e)
            if "RESOURCE_EXHAUSTED" in error_text or "429" in error_text or "quota" in error_text.lower():
                return {
                    "success": False,
                    "error": "La cuota de Gemini se ha agotado temporalmente. Inténtalo más tarde o revisa la facturación.",
                    "status_code": 429,
                }
            return {
                "success": False,
                "error": f"Error al generar respuesta: {str(e)}",
                "status_code": 500,
            }

    def _build_system_prompt(self) -> str:
        """Construir el system prompt del chatbot"""
        return """Eres un consultor experto en digitalización de negocios y arquitecto de soluciones tecnológicas.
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
- Prioriza soluciones prácticas sobre soluciones teóricas."""

    def _build_conversation_history(
        self, message_history: list[dict], new_message: str
    ) -> str:
        """
        Construir el historial de conversación para el modelo.
        Gemini SDK espera un string o lista de contenidos.
        """
        # Construir diálogo precedente
        dialogue = ""
        for msg in message_history:
            role = "Usuario" if msg.get("role") == "user" else "Asistente"
            dialogue += f"{role}: {msg.get('content', '')}\n\n"

        # Agregar nuevo mensaje
        dialogue += f"Usuario: {new_message}\n\nAsistente:"

        return dialogue
