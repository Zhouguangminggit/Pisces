import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def _fernet() -> Fernet:
    configured = settings.IDENTITY_ENCRYPTION_KEY.strip()
    if configured:
        try:
            return Fernet(configured.encode())
        except (TypeError, ValueError) as exc:
            raise ImproperlyConfigured(
                "IDENTITY_ENCRYPTION_KEY 不是有效的 Fernet 密钥"
            ) from exc
    derived = base64.urlsafe_b64encode(
        hashlib.sha256(settings.SECRET_KEY.encode()).digest()
    )
    return Fernet(derived)


def normalize_document_number(value: str) -> str:
    return "".join(value.upper().split())


def encrypt_identity(value: str) -> str:
    return _fernet().encrypt(normalize_document_number(value).encode()).decode()


def decrypt_identity(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise ImproperlyConfigured("实名认证数据无法使用当前密钥解密") from exc


def identity_hash(value: str) -> str:
    return hashlib.sha256(normalize_document_number(value).encode()).hexdigest()
