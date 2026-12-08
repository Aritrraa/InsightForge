from cryptography.fernet import Fernet
import os
import base64

def get_fernet() -> Fernet:
    key = os.getenv("ENCRYPTION_KEY", "")
    if not key:
        raise ValueError("FATAL: ENCRYPTION_KEY environment variable is missing. Cannot boot.")
    # Ensure key is valid Fernet format
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except Exception:
        # Fallback: derive a valid key
        import hashlib
        raw = hashlib.sha256(key.encode()).digest()
        valid_key = base64.urlsafe_b64encode(raw)
        return Fernet(valid_key)

def encrypt_key(plaintext: str) -> str:
    f = get_fernet()
    return f.encrypt(plaintext.encode()).decode()

def decrypt_key(ciphertext: str) -> str:
    f = get_fernet()
    return f.decrypt(ciphertext.encode()).decode()
