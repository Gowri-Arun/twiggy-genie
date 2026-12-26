import hashlib, secrets
from datetime import datetime, timedelta
from passlib.context import CryptContext
from .models import SessionToken

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
def hash_token(token): return hashlib.sha256(token.encode()).hexdigest()
def new_token(db, user_id):
    token = secrets.token_urlsafe(32)
    db.add(SessionToken(token_hash=hash_token(token), user_id=user_id, expires_at=datetime.utcnow()+timedelta(days=7)))
    return token
