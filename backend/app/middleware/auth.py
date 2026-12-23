from functools import wraps
from flask import jsonify, request, g
from flask_jwt_extended import verify_jwt_in_request, get_jwt, get_jwt_identity
from app.extensions import db
from app.models import User


def auth_required(fn):
    """Decorator to protect routes. Injects current_user into flask.g."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request()
            user = db.session.get(User, int(get_jwt_identity()))
        except Exception as e:
            return jsonify({"success": False, "error": "Unauthorized", "detail": str(e)}), 401
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 401
        if get_jwt().get("ver", 0) != (user.token_version or 0):
            return jsonify({"success": False, "error": "Signed out by a password reset"}), 401
        g.current_user = user
        return fn(*args, **kwargs)
    return wrapper


def register_middleware(app):
    """Register app-level before/after request hooks."""

    @app.before_request
    def log_request():
        app.logger.debug(f"--> {request.method} {request.path}")

    @app.after_request
    def add_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"success": False, "error": "Route not found"}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"success": False, "error": "Internal server error"}), 500
