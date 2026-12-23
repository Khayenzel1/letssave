import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from flask import Blueprint, current_app, request, g
from flask_jwt_extended import create_access_token
from app.extensions import db, bcrypt
from app.models import PasswordReset, User
from app.middleware.auth import auth_required
from app.utils import mailer
from app.utils.helpers import success, error

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

RESET_MINUTES = 30
RESETS_PER_HOUR = 3   # per account
RESETS_PER_DAY = 100  # everyone together, well inside Brevo's 300 a day


def _token_for(user):
    return create_access_token(identity=str(user.id), additional_claims={"ver": user.token_version or 0})


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


@auth_bp.post("/register")
def register():
    """
    Register a new user.
    ---
    tags:
      - Auth
    security: []
    """
    data = request.get_json() or {}
    email = (data.get("email") or "").strip().lower()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    if not all([email, username, password]):
        return error("email, username, and password are required")
    if len(password) < 8:
        return error("Password must be at least 8 characters")
    if User.query.filter_by(email=email).first():
        return error("Email already registered", 409)
    if User.query.filter_by(username=username).first():
        return error("Username already taken", 409)

    hashed = bcrypt.generate_password_hash(password).decode("utf-8")
    user = User(email=email, username=username, password_hash=hashed)
    db.session.add(user)
    db.session.commit()
    token = _token_for(user)
    return success({"user": user.to_dict(), "token": token}, "Registered successfully", 201)


@auth_bp.post("/login")
def login():
    """
    Login and receive a JWT token.
    ---
    tags:
      - Auth
    security: []
    """
    data = request.get_json() or {}
    user = User.query.filter_by(email=(data.get("email") or "").strip().lower()).first()
    if not user or not bcrypt.check_password_hash(user.password_hash, data.get("password", "")):
        return error("Incorrect email or password", 401)
    token = _token_for(user)
    return success({"user": user.to_dict(), "token": token}, "Login successful")


@auth_bp.post("/forgot-password")
def forgot_password():
    """
    Email a link for setting a new password. The reply never says whether the email has an account.
    ---
    tags:
      - Auth
    security: []
    """
    if not mailer.is_on():
        return error("Password reset emails aren't set up on this server", 503)
    data = request.get_json() or {}
    email = str(data.get("email") or "").strip().lower()
    if not email:
        return error("Enter your email")

    now = _utcnow()
    token = None
    user = User.query.filter_by(email=email).first()
    if user:
        PasswordReset.query.filter(PasswordReset.created_at < now - timedelta(days=1)).delete()
        today = PasswordReset.query.count()
        recent = PasswordReset.query.filter(PasswordReset.user_id == user.id,
                                            PasswordReset.created_at > now - timedelta(hours=1)).count()
        if recent < RESETS_PER_HOUR and today < RESETS_PER_DAY:
            token = secrets.token_urlsafe(32)
            db.session.add(PasswordReset(user_id=user.id, token_hash=_hash(token), created_at=now,
                                         expires_at=now + timedelta(minutes=RESET_MINUTES)))
        else:
            current_app.logger.warning("Reset email held back: too many requests")
        db.session.commit()
        if token:
            _send_reset_email(user, token)
    return success(None, "If that email has an account, a reset link is on its way.")


def _send_reset_email(user, token):
    # The token sits after the #, so browsers never send it to the web host
    link = f"{current_app.config['APP_URL']}/#/reset-password?token={token}"
    text = (f"Someone asked to reset your LetsSave password.\n\nSet a new one here (works once, for "
            f"{RESET_MINUTES} minutes):\n{link}\n\nIf it wasn't you, ignore this email. Your password stays the same.")
    html = f"""<div style="font-family:Arial,sans-serif;max-width:480px;margin:0 auto;padding:24px;color:#1b2a24">
<h2 style="margin:0 0 12px">Reset your LetsSave password</h2>
<p>Someone asked to reset your password. Tap the button to set a new one.</p>
<p style="margin:24px 0"><a href="{link}" style="background:#178a52;color:#ffffff;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:bold">Set a new password</a></p>
<p>The link works once, for {RESET_MINUTES} minutes.</p>
<p style="color:#5b6b64">If it wasn't you, ignore this email. Your password stays the same.</p></div>"""
    mailer.send(user.email, "Reset your LetsSave password", html, text)


@auth_bp.post("/reset-password")
def reset_password():
    """
    Set a new password with the token from the email. Ends every older sign-in.
    ---
    tags:
      - Auth
    security: []
    """
    data = request.get_json() or {}
    new = str(data.get("new_password") or "")
    if len(new) < 8:
        return error("New password must be at least 8 characters")
    if len(new.encode("utf-8")) > 72:
        return error("That password is too long (72 characters at most)")

    row = PasswordReset.query.filter_by(token_hash=_hash(str(data.get("token") or ""))).first()
    # Claimed in one UPDATE, so two requests at once can't both use the link
    claimed = row and PasswordReset.query.filter(
        PasswordReset.id == row.id, PasswordReset.used.is_(False), PasswordReset.expires_at > _utcnow(),
    ).update({"used": True}, synchronize_session=False)
    if not claimed:
        db.session.rollback()
        return error("This link has expired or was already used. Ask for a new one.")

    user = row.owner
    user.password_hash = bcrypt.generate_password_hash(new).decode("utf-8")
    user.token_version = (user.token_version or 0) + 1
    PasswordReset.query.filter_by(user_id=user.id).update({"used": True}, synchronize_session=False)
    db.session.commit()
    return success(None, "Password changed. Sign in with the new one.")


@auth_bp.get("/me")
@auth_required
def me():
    """
    Get the currently authenticated user.
    ---
    tags:
      - Auth
    """
    return success(g.current_user.to_dict())


@auth_bp.put("/me")
@auth_required
def update_me():
    """
    Change username or email.
    ---
    tags:
      - Auth
    """
    data = request.get_json() or {}
    user = g.current_user
    if "username" in data:
        username = (data["username"] or "").strip()
        if not username:
            return error("Username can't be empty")
        taken = User.query.filter(User.username == username, User.id != user.id).first()
        if taken:
            return error("Username already taken", 409)
        user.username = username
    if "email" in data:
        email = (data["email"] or "").strip().lower()
        taken = User.query.filter(User.email == email, User.id != user.id).first()
        if not email or taken:
            return error("That email can't be used", 409)
        user.email = email
    db.session.commit()
    return success(user.to_dict(), "Profile updated")


@auth_bp.post("/change-password")
@auth_required
def change_password():
    """
    Change password.
    ---
    tags:
      - Auth
    """
    data = request.get_json() or {}
    user = g.current_user
    if not bcrypt.check_password_hash(user.password_hash, data.get("current_password", "")):
        return error("Current password is incorrect", 401)
    new = data.get("new_password") or ""
    if len(new) < 8:
        return error("New password must be at least 8 characters")
    user.password_hash = bcrypt.generate_password_hash(new).decode("utf-8")
    db.session.commit()
    return success(None, "Password changed")


@auth_bp.delete("/me")
@auth_required
def delete_me():
    """
    Delete the account and all its data.
    ---
    tags:
      - Auth
    """
    data = request.get_json(silent=True) or {}
    user = g.current_user
    if not bcrypt.check_password_hash(user.password_hash, data.get("password", "")):
        return error("Password is incorrect", 401)
    db.session.delete(user)
    db.session.commit()
    return success(None, "Account deleted")
