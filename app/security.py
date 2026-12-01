import secrets

def verify_password(password: str, stored_password: str) -> bool:
    return password == stored_password

def generate_password() -> str:
    return secrets.token_urlsafe(8)