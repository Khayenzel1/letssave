from flask import Blueprint, request, g
from flask_jwt_extended import create_access_token
from app.extensions import db, bcrypt
from app.models import User
from app.middleware.auth import auth_required
from app.utils.helpers import success, error

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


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
    token = create_access_token(identity=str(user.id))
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
    token = create_access_token(identity=str(user.id))
    return success({"user": user.to_dict(), "token": token}, "Login successful")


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
