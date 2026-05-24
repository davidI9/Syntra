from dataclasses import dataclass


@dataclass
class SendMessageCommand:
    """Comando para enviar un mensaje al chatbot"""
    project_id: str
    message: str
