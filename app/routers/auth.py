from fastapi import APIRouter, Header, HTTPException
import jwt

from app.core.auth import ALGORITHM, access_token, create_refresh_token, hash_password, refresh_user, secret_key, verify_password
from app.core.database import connection
from app.schemas.auth import CurrentUserResponse, LoginRequest, RegisterRequest, TokenResponse

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


def user_roles(cursor, user_id: str) -> list[str]:
    return [row[0] for row in cursor.execute("SELECT r.name FROM identity.roles r JOIN identity.user_roles ur ON ur.role_id = r.role_id WHERE ur.user_id = %s", (user_id,)).fetchall()]


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(request: RegisterRequest) -> TokenResponse:
    with connection() as conn:
        with conn.cursor() as cursor:
            try:
                cursor.execute("INSERT INTO identity.users (email, display_name, password_hash) VALUES (%s, %s, %s) RETURNING user_id", (str(request.email).lower(), request.display_name, hash_password(request.password)))
            except Exception as exc:
                raise HTTPException(status_code=409, detail="Email already registered") from exc
            user_id = str(cursor.fetchone()[0])
            cursor.execute("SELECT role_id FROM identity.roles WHERE name = 'learner'")
            role_id = cursor.fetchone()[0]
            cursor.execute("INSERT INTO identity.user_roles (user_id, role_id) VALUES (%s, %s)", (user_id, role_id))
    return TokenResponse(access_token=access_token(user_id, ["learner"]), refresh_token=create_refresh_token(user_id))


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest) -> TokenResponse:
    with connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT user_id, password_hash FROM identity.users WHERE email = %s AND status = 'active'", (str(request.email).lower(),))
            row = cursor.fetchone()
            if not row or not row[1] or not verify_password(request.password, row[1]):
                raise HTTPException(status_code=401, detail="Invalid email or password")
            roles = user_roles(cursor, str(row[0]))
    return TokenResponse(access_token=access_token(str(row[0]), roles), refresh_token=create_refresh_token(str(row[0])))


@router.post("/refresh", response_model=TokenResponse)
def refresh(refresh_token: str) -> TokenResponse:
    result = refresh_user(refresh_token)
    if not result:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    user_id, roles = result
    return TokenResponse(access_token=access_token(user_id, roles), refresh_token=create_refresh_token(user_id))


@router.get("/me", response_model=CurrentUserResponse)
def me(authorization: str | None = Header(default=None)) -> CurrentUserResponse:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    try:
        payload = jwt.decode(authorization.split(" ", 1)[1], secret_key(), algorithms=[ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid access token") from exc
    with connection() as conn:
        row = conn.execute("SELECT user_id, email, display_name FROM identity.users WHERE user_id = %s", (payload["sub"],)).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="User not found")
    return CurrentUserResponse(user_id=str(row[0]), email=row[1], display_name=row[2], roles=payload.get("roles", []))
