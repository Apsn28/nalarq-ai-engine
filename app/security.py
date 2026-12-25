import hashlib
import os
import re
import secrets
from threading import Lock
from time import monotonic, time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from .db import Audit, LoginSession, SessionLocal, User

HASHER = PasswordHasher()
DUMMY = HASHER.hash(secrets.token_urlsafe(32))
COOKIE = "nalarq_session"
SESSION_SECONDS = 60*60*8
COOKIE_SECURE = os.getenv("NALARQ_SECURE_COOKIE","0") == "1"
ORIGINS = {origin.strip() for origin in os.getenv("NALARQ_ORIGINS","http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:5173,http://localhost:5173").split(",")}
login_rates = {}
login_lock = Lock()


def database():
    with SessionLocal() as session:
        yield session


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def allowed_username(username):
    return bool(re.fullmatch(r"[a-z0-9_.-]{3,80}",username))


def limit_login(ip):
    stamp = monotonic()
    with login_lock:
        if len(login_rates) >= 2048:
            for expired in [key for key,value in login_rates.items() if value[0] <= stamp]:
                del login_rates[expired]
        expires, count = login_rates.get(ip, (stamp+60,0))
        if expires <= stamp:
            expires, count = stamp+60,0
        if count >= 15 or len(login_rates) >= 2048 and ip not in login_rates:
            raise HTTPException(429,"Terlalu banyak percobaan masuk. Coba lagi dalam satu menit.")
        login_rates[ip] = (expires,count+1)


def login(db, username, password):
    account = db.scalar(select(User).where(User.username == username))
    try:
        verified = HASHER.verify(account.password if account else DUMMY,password)
    except (VerificationError, InvalidHashError):
        verified = False
    if not account or not verified:
        raise HTTPException(401,"Nama pengguna atau kata sandi salah.")
    if HASHER.check_needs_rehash(account.password):
        account.password = HASHER.hash(password)
    token = secrets.token_urlsafe(32)
    db.execute(delete(LoginSession).where(LoginSession.expires <= int(time())))
    db.add(LoginSession(token_hash=digest(token),user_id=account.id,expires=int(time())+SESSION_SECONDS))
    audit(db,account,"login","session")
    commit(db)
    return account, token


def active_user(request: Request, db=Depends(database)):
    token = request.cookies.get(COOKIE,"")
    session = db.get(LoginSession,digest(token)) if len(token)==43 else None
    if not session or session.expires <= int(time()):
        raise HTTPException(401,"Silakan masuk.")
    account = db.get(User,session.user_id)
    if not account:
        raise HTTPException(401,"Sesi telah berakhir.")
    return account


def roles(*allowed):
    def check(user=Depends(active_user)):
        if user.role not in allowed:
            raise HTTPException(403,"Akun tidak mempunyai akses.")
        return user
    return check


def audit(db, user, action, resource):
    db.add(Audit(actor_id=user.id if user else None,action=action,resource=str(resource)))


def commit(db):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409,"Data duplikat atau relasi tidak valid.") from exc
