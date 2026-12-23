"""Sends email through Brevo's web API. Render's free plan blocks the usual email (SMTP) ports."""
import json
import threading
import urllib.error
import urllib.request
from flask import current_app

API = "https://api.brevo.com/v3"


def is_on():
    return bool(current_app.config["BREVO_API_KEY"] and current_app.config["MAIL_FROM"])


def _call(key, method, path, body=None):
    req = urllib.request.Request(
        f"{API}{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"api-key": key, "accept": "application/json",
                 "content-type": "application/json", "user-agent": "LetsSave"})
    with urllib.request.urlopen(req, timeout=20) as res:
        return res.status


def _in_background(app, key, method, path, body=None):
    def run():
        try:
            _call(key, method, path, body)
            app.extensions["mail_status"] = "ok"
        except urllib.error.HTTPError as e:
            app.extensions["mail_status"] = "error"
            app.logger.error("Brevo said %s: %s", e.code, e.read().decode("utf-8", "replace")[:300])
        except Exception as e:
            app.extensions["mail_status"] = "error"
            app.logger.error("Could not reach Brevo: %s", type(e).__name__)
    threading.Thread(target=run, daemon=True).start()


def send(to, subject, html, text):
    """Send without making the request wait, so the reply takes the same time for any address."""
    app = current_app._get_current_object()
    _in_background(app, app.config["BREVO_API_KEY"], "POST", "/smtp/email", {
        "sender": {"name": "LetsSave", "email": app.config["MAIL_FROM"]},
        "to": [{"email": to}], "subject": subject, "htmlContent": html, "textContent": text})


def status(app):
    """
    For /api/health: off, checking, ok or error. The first call makes a small read from Brevo,
    which shows whether the key works and keeps it in use (keys expire after 90 days without a
    call). Not done at startup: a thread started there doesn't survive the web server's fork.
    """
    if not is_on():
        return "off"
    if "mail_status" not in app.extensions:
        app.extensions["mail_status"] = "checking"
        _in_background(app, app.config["BREVO_API_KEY"], "GET", "/smtp/statistics/aggregatedReport?days=1")
    return app.extensions["mail_status"]
