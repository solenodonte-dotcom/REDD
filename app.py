# -*- coding: utf-8 -*-
"""
Endpoint webhook para el "REST Service" del formulario PADRE en KoboToolbox.
Cada vez que llega una respuesta nueva, Kobo hace un POST a esta URL,
y aquí disparamos la resincronización completa de SRIR2.csv.

Uso local (pruebas):
    export KOBO_API_TOKEN=...
    export PADRE_ASSET_UID=...
    export HIJO_ASSET_UID=...
    export WEBHOOK_SECRET=algo-secreto-largo
    python app.py

Para producción usa gunicorn (ver README.md):
    gunicorn app:app --bind 0.0.0.0:$PORT
"""

import os
import logging
import threading

from flask import Flask, request, jsonify

from sync import run_sync

log = logging.getLogger("srir_webhook")
logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

# Token simple para que no cualquiera pueda llamar tu webhook.
# Configúralo también como query param ?secret=... en la URL del REST Service en Kobo.
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET")

_lock = threading.Lock()
_sync_in_progress = False


def _background_sync():
    global _sync_in_progress
    with _lock:
        if _sync_in_progress:
            log.info("Ya hay una sincronización en curso, se ignora este disparo.")
            return
        _sync_in_progress = True
    try:
        n = run_sync()
        log.info("Sincronización completa: %d beneficiarios.", n)
    except Exception:
        log.exception("Falló la sincronización de SRIR2.csv")
    finally:
        with _lock:
            _sync_in_progress = False


@app.route("/webhook/kobo-padre", methods=["POST"])
def kobo_webhook():
    if WEBHOOK_SECRET and request.args.get("secret") != WEBHOOK_SECRET:
        return jsonify({"error": "unauthorized"}), 401

    # No necesitamos el payload en sí -- solo usamos el disparo como señal
    # para volver a traer TODAS las respuestas del padre (más robusto que
    # confiar en el contenido puntual del webhook, que no avisa de ediciones
    # o borrados).
    threading.Thread(target=_background_sync, daemon=True).start()
    return jsonify({"status": "sync_started"}), 202


@app.route("/sync-now", methods=["POST"])
def sync_now():
    """Para disparar manualmente una sincronización (protegido por el mismo secret)."""
    if WEBHOOK_SECRET and request.args.get("secret") != WEBHOOK_SECRET:
        return jsonify({"error": "unauthorized"}), 401
    n = run_sync()
    return jsonify({"status": "ok", "beneficiarios": n}), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
