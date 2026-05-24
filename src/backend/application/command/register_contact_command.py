from dataclasses import dataclass
from domain.models.contact import Contact


@dataclass
class RegisterContactCommand:
    """Comando para registrar un contacto"""
    full_name: str
    phone_number: str
    email: str
    address: str

    def to_contact(self) -> Contact:
        return Contact(
            full_name=self.full_name,
            phone_number=self.phone_number,
            email=self.email,
            address=self.address,
        )
