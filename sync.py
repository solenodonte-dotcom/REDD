# -*- coding: utf-8 -*-
"""
Regenera SRIR2.csv a partir de las respuestas actuales del formulario PADRE
en KoboToolbox, y lo sube (reemplazando el existente) como archivo de media
del formulario HIJO, para que sus pulldata() siempre lean datos frescos.

Requiere variables de entorno:
  KOBO_SERVER        ej. https://kf.kobotoolbox.org   (sin / al final)
  KOBO_API_TOKEN     tu token de API (Cuenta > Configuración > API de KoboToolbox)
  PADRE_ASSET_UID    uid del formulario de registro (padre)
  HIJO_ASSET_UID     uid del formulario de salvaguardas (hijo)
  SRIR_FILENAME      nombre del archivo tal como está subido en el hijo
                      (por defecto: SRIR2.csv)
"""

import os
import io
import csv
import logging
import requests

from mapping import FIELD_MAP, CSV_COLUMNS, LABEL_TRANSLATORS

log = logging.getLogger("srir_sync")
logging.basicConfig(level=logging.INFO)

KOBO_SERVER = os.environ.get("KOBO_SERVER", "https://kf.kobotoolbox.org").rstrip("/")
KOBO_API_TOKEN = os.environ["KOBO_API_TOKEN"]
PADRE_ASSET_UID = os.environ["PADRE_ASSET_UID"]
HIJO_ASSET_UID = os.environ["HIJO_ASSET_UID"]
SRIR_FILENAME = os.environ.get("SRIR_FILENAME", "SRIR2.csv")

HEADERS = {"Authorization": f"Token {KOBO_API_TOKEN}"}


def fetch_all_submissions(asset_uid: str) -> list[dict]:
    """Trae TODAS las respuestas actuales del formulario (paginado)."""
    url = f"{KOBO_SERVER}/api/v2/assets/{asset_uid}/data.json"
    results, params = [], {"limit": 1000, "start": 0}
    while True:
        r = requests.get(url, headers=HEADERS, params=params, timeout=60)
        r.raise_for_status()
        payload = r.json()
        batch = payload.get("results", [])
        results.extend(batch)
        if len(batch) < params["limit"]:
            break
        params["start"] += params["limit"]
    log.info("Descargadas %d respuestas del padre (%s)", len(results), asset_uid)
    return results


def parse_geopoint(value):
    """Kobo entrega geopoint como 'lat lon altitud precision'."""
    if not value:
        return "", ""
    parts = str(value).split()
    lat = parts[0] if len(parts) > 0 else ""
    lon = parts[1] if len(parts) > 1 else ""
    return lat, lon


def translate(column, raw_value):
    table = LABEL_TRANSLATORS.get(column)
    if not table or raw_value in (None, ""):
        return raw_value or ""
    return table.get(raw_value, raw_value)  # si no está mapeado, deja el crudo


def build_row(submission: dict) -> dict:
    row = {col: "" for col in CSV_COLUMNS}
    row["kobo_id"] = submission.get("_uuid", submission.get("_id", ""))

    for csv_col, kobo_field in FIELD_MAP.items():
        raw = submission.get(kobo_field, "")
        row[csv_col] = translate(csv_col, raw)

    # label = usado por select_one_from_file para mostrar en el dropdown
    row["label"] = row["nombre"]

    # geopoint (actividades < 10 ha)
    lat, lon = parse_geopoint(submission.get("Geolocalizacion_punto_Act1"))
    row["geolo_menos_10"] = submission.get("Geolocalizacion_punto_Act1", "")
    row["latitud"], row["longitud"] = lat, lon

    # geoshape (actividades >= 10 ha) — se guarda el polígono completo
    row["geocalizacion"] = submission.get("Geolocalizacion_poligono_Act1_", "")

    return row


def build_csv_bytes(rows: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, delimiter=";")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue().encode("latin-1", errors="replace")


def get_existing_media_file_url(asset_uid: str, filename: str):
    """Encuentra el archivo de media actual con ese nombre en el hijo, si existe."""
    url = f"{KOBO_SERVER}/api/v2/assets/{asset_uid}/files/"
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    for f in r.json().get("results", []):
        if f.get("metadata", {}).get("filename") == filename or f.get("filename") == filename:
            return f["url"]
    return None


def replace_media_file(asset_uid: str, filename: str, content: bytes):
    """Borra el media file anterior (si existe) y sube el nuevo con el mismo nombre."""
    existing_url = get_existing_media_file_url(asset_uid, filename)
    if existing_url:
        r = requests.delete(existing_url, headers=HEADERS, timeout=30)
        if r.status_code not in (204, 200):
            log.warning("No se pudo borrar el archivo anterior (%s): %s", r.status_code, r.text)
        else:
            log.info("Archivo anterior %s eliminado.", filename)

    url = f"{KOBO_SERVER}/api/v2/assets/{asset_uid}/files/"
    files = {"content": (filename, content, "text/csv")}
    data = {
        "description": "SRIR2 auto-actualizado",
        "file_type": "form_media",
        "metadata": '{"filename": "%s"}' % filename,
    }
    r = requests.post(url, headers=HEADERS, data=data, files=files, timeout=60)
    r.raise_for_status()
    log.info("Nuevo %s subido correctamente al formulario hijo.", filename)


def run_sync():
    submissions = fetch_all_submissions(PADRE_ASSET_UID)
    rows = [build_row(s) for s in submissions]
    csv_bytes = build_csv_bytes(rows)
    replace_media_file(HIJO_ASSET_UID, SRIR_FILENAME, csv_bytes)
    return len(rows)


if __name__ == "__main__":
    n = run_sync()
    print(f"Listo. {n} beneficiarios sincronizados en {SRIR_FILENAME}.")
