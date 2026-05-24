from dataclasses import dataclass


@dataclass
class ValidateKeyCommand:
    """Comando para validar una clave de acceso"""
    key: str
