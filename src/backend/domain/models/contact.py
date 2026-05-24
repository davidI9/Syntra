from dataclasses import dataclass
from datetime import datetime


@dataclass
class Contact:
    """Model de contacto para registro de leads"""
    full_name: str
    phone_number: str
    email: str
    address: str
    source: str = "chatbot_web_form"
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

    def to_dict(self) -> dict:
        return {
            "full_name": self.full_name,
            "phone_number": self.phone_number,
            "email": self.email,
            "address": self.address,
            "source": self.source,
            "timestamp": self.timestamp.isoformat(),
        }
