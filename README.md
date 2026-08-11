# Sincronización automática SRIR2.csv (padre → hijo)

Cuando llega una respuesta nueva al formulario **padre** (registro de
beneficiarios), este servicio:

1. Descarga **todas** las respuestas actuales del padre vía la API de KoboToolbox.
2. Las transforma al formato de `SRIR2.csv` (usando `mapping.py`).
3. Reemplaza el archivo `SRIR2.csv` que está adjunto como *media* del
   formulario **hijo** (evaluación de salvaguardas), para que sus `pulldata()`
   siempre lean datos frescos.

No necesitas volver a publicar el formulario hijo para que tome los datos
nuevos — Kobo sirve el archivo de media directamente.

---

## 1. Consigue lo que necesitas de KoboToolbox

- **Token de API**: entra a kf.kobotoolbox.org → ícono de tu cuenta →
  **Configuración de la cuenta** → **API de KoboToolbox** → copia el token.
- **UID del formulario padre**: ábrelo en Kobo, la URL se ve así
  `.../#/forms/aXXXXXXXXXXXXXXXXXXXXXX/...` — ese `aXXXX...` es el UID.
- **UID del formulario hijo**: igual, desde la URL del formulario de
  salvaguardas.

## 2. Despliega el servicio (elige una opción)

Necesitas un lugar donde este servicio quede corriendo 24/7 con una URL
pública HTTPS (Kobo tiene que poder alcanzarlo). Opciones sencillas y con
capa gratuita:

- **Render.com** (más simple): "New Web Service" → conecta este repo/carpeta
  → Build command `pip install -r requirements.txt` → Start command
  `gunicorn app:app --bind 0.0.0.0:$PORT`.
- **Railway.app**: similar, detecta Python automáticamente.
- **Tu propio servidor** (VPS): `pip install -r requirements.txt` y corre
  con `gunicorn` detrás de nginx, o como servicio systemd.

En cualquiera de estas, configura las variables de entorno:

| Variable | Valor |
|---|---|
| `KOBO_SERVER` | `https://kf.kobotoolbox.org` |
| `KOBO_API_TOKEN` | tu token del paso 1 |
| `PADRE_ASSET_UID` | uid del formulario padre |
| `HIJO_ASSET_UID` | uid del formulario hijo |
| `SRIR_FILENAME` | `SRIR2.csv` (déjalo así, salvo que lo hayas subido con otro nombre) |
| `WEBHOOK_SECRET` | invéntate una cadena larga y secreta, ej. `openssl rand -hex 20` |

## 3. Configura el REST Service en Kobo (el disparador)

En el formulario **padre**:

1. Ve a **Settings** → **REST Services** → **Add a REST Service**.
2. **Name**: `Sincronizar SRIR2`.
3. **Endpoint URL**:
   `https://TU-DOMINIO/webhook/kobo-padre?secret=TU_WEBHOOK_SECRET`
4. **Content type**: `JSON` (el contenido no importa, solo usamos el POST
   como disparador).
5. Guarda. Kobo hará un POST a esa URL **cada vez que llegue una respuesta
   nueva** (o se edite una existente, dependiendo de tu configuración de
   REST Service).

## 4. Primera carga / sincronización manual

Para no esperar a la próxima respuesta, dispara una sincronización manual
una vez desplegado:

```bash
curl -X POST "https://TU-DOMINIO/sync-now?secret=TU_WEBHOOK_SECRET"
```

Debería responder algo como:
```json
{"status": "ok", "beneficiarios": 6225}
```

## 5. Probar localmente antes de desplegar (opcional pero recomendado)

```bash
cd srir_sync
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

export KOBO_SERVER=https://kf.kobotoolbox.org
export KOBO_API_TOKEN=tu_token
export PADRE_ASSET_UID=aXXXXXXXXXXXXXXXXXXXXXX
export HIJO_ASSET_UID=aYYYYYYYYYYYYYYYYYYYYYY

python sync.py
```

Esto corre la sincronización una sola vez desde la terminal, sin necesidad
de levantar el webhook, y te deja ver si algo falla (permisos, nombres de
campo, etc.) antes de exponerlo como servicio.

---

## ⚠️ Cosas que debes revisar antes de usarlo en producción

1. **`mapping.py` asume los nombres de campo actuales del formulario padre**
   (`Reg_Nombre_Titular`, `UniqueID`, `Q1`, etc.). Si renombras una pregunta
   en Kobo, actualiza `FIELD_MAP` en `mapping.py` o se romperá la
   sincronización de esa columna.
2. **El separador del CSV es `;`** y la codificación es `latin-1`, igual que
   el `SRIR2.csv` que ya tenías. Si algún día cambias eso en el formulario
   hijo, ajusta `build_csv_bytes()` en `sync.py`.
3. **IDs duplicados**: si dos personas terminan con el mismo `UniqueID`
   (mismo `Reg_No_ID_titular` bajo la misma entidad), `pulldata()` en el
   hijo seguirá jalando los datos de la primera coincidencia. Esta
   automatización *no* corrige eso — solo mantiene el CSV al día. Vale la
   pena agregar una validación en el padre (`constraint` sobre
   `Reg_No_ID_titular` verificando que no se repita) para prevenirlo en el
   origen.
4. **`replace_media_file` borra y vuelve a crear** el archivo de media en
   vez de "actualizarlo in-place", porque la API de Kobo no ofrece un PATCH
   directo de contenido. Si dos sincronizaciones se disparan casi al mismo
   tiempo (dos respuestas seguidas), hay una ventana breve en la que el
   archivo no existe. El `_lock` en `app.py` evita que corran dos
   sincronizaciones en paralelo, pero no elimina del todo esa ventana.
5. **No pude probar esto contra tu cuenta real de Kobo** (no tengo acceso
   ni credenciales) — probé la lógica de transformación con los datos que
   me compartiste, pero antes de conectarlo al webhook en vivo, corre el
   paso 5 (prueba local) para confirmar que `sync.py` sincroniza bien.
