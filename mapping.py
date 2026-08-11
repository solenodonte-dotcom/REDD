# -*- coding: utf-8 -*-
"""
Mapeo entre los campos del formulario PADRE (registro de beneficiarios)
y las columnas que espera SRIR2.csv (usado por pulldata() en el formulario HIJO).

Si en algún momento cambias el nombre de una pregunta en el formulario padre
(la columna "name" en la hoja survey), ACTUALIZA este archivo.
"""

# --- 1. Mapeo directo: nombre de campo en el padre -> columna en SRIR2.csv ---
# Los valores None significan "se calcula aparte" (ver build_row en sync.py)
FIELD_MAP = {
    "id_beneficiarios":     "UniqueID",
    "nombre":                "Reg_Nombre_Titular",
    "sexo":                  "Reg_sexo_titular",
    "edad":                  "Edad",
    "documento":             "Doc_Identificacion_titular",
    "numero_doc":            "Reg_No_ID_titular",
    "telefono":              "Numero_de_tel_fono_del_Beneficiario",
    "entidad_ejecutora":     "Q1",
    "doc_propiedad":         "Tipo_de_Documento_de_la_propie",
    "pertenece_organizacion":"Organizacion",
    "organizacion":          "reg_organizacion",
    "region":                "region",
    "provincia":             "provincia",
    "municipio":             "municipio",
    "distrito_municipal":    "Reg_Distrito_Municipal",
    "paraje":                "reg_paraje",
    "actividad_tipo":        "Actividad_Tipo1",
    "fecha_inicio":          "Reg_Fecha_Inicio_Act1",
    "superficie":            "Reg_Superficie_Act1",
    # geopoint / geoshape se procesan aparte (ver sync.py) porque Kobo
    # los entrega como "lat lon altitud precision" en un solo string.
}

# Columnas finales de SRIR2.csv, EN ESTE ORDEN (debe calzar con el archivo
# que ya está subido como media en el formulario hijo).
CSV_COLUMNS = [
    "kobo_id", "id_beneficiarios", "nombre", "label", "sexo", "edad",
    "documento", "numero_doc", "telefono", "entidad_ejecutora",
    "doc_propiedad", "pertenece_organizacion", "organizacion", "region",
    "provincia", "municipio", "distrito_municipal", "paraje",
    "actividad_tipo", "fecha_inicio", "superficie", "geolo_menos_10",
    "geocalizacion", "latitud", "longitud",
]

# --- 2. Traducción de código -> etiqueta legible ---
# Kobo entrega el VALOR (name) de las opciones seleccionadas, no la etiqueta.
# SRIR2.csv históricamente guarda el texto legible, así que traducimos aquí.

SEXO_LABELS = {
    "hombre": "Hombre",
    "mujer": "Mujer",
    "no_aplica": "No Aplica",
}

DOCUMENTO_LABELS = {
    "Cédula": "Cédula",
    "Pasaporte": "Pasaporte",
    "RNC": "Registro Nacional del Contribuyente RNC",
    "Licencia_conducir": "Licencia de conducir",
    "OTRO_DOCUMEN": "OTRO",
}

ORGANIZACION_LABELS = {
    "Si": "Si",
    "No": "No",
    "No_Aplica": "No aplica",
}

DOC_PROPIEDAD_LABELS = {
    "titulo_propiedad": "Titulo de Propiedad",
    "compra_bajo_testigo": "Documento de Compra bajo testigo",
    "declaracion_herederos": "Declaración de herederos",
    "donación": "Documento de donación",
    "arrendamiento": "Documento de arrendamiento",
    "doc_ayuntamiento": "Documento Ayuntamiento Municipal (Alcalde Pedáneo)",
    "C_tranferencia": "Cesion de Transferencia",
}

ACTIVIDAD_TIPO_LABELS = {
    "CAP": "Conservación de bosques en áreas protegidas (CAP)",
    "MFS": "Manejo Forestal Sustentable (MFS)",
    "RNA": "Regeneración Natural asistida de zonas degradadas (RNA)",
    "REF": "Reforestación en el marco de REDD (REF)",
    "SSP": "Sistemas Silvopastoriles - (Arborizacion de fincas ganaderas) (SSP)",
    "SAF": "Sistemas Agroforestales - (produccion de cafe y cacao bajo sombra) SAF",
}

ENTIDAD_LABELS = {
    "DIGEGA/CONALECHE": "1. DIGEGA/CONALECHE",
    "VRF": "2. VICE MINISTERIO RECURSOS FORESTALES DEL MMARN",
    "VAP": "3. VICE MINISTERIO AREAS PROTEGIDAS Y BIODIVERSIDAD DEL MMARN",
    "D.CACAO": "4. DEPARTAMENTO DE CACAO DEL MINISTERIO DE AGRICULTURA",
    "INDOCAFE": "5. INSTITUTO DOMINICANO DEL CAFE",
    "ASODEFOREST": "6. ASOCIACION DE DESARROLLO FORESTAL SOSTENIBLE DE RESTAURACIÓN",
    "S.RAMON": "7. ASOCIACIÓN DE SILVICULTORES SAN RAMON",
    "UTEPDA": "8. UNIDAD TÉCNICA  EJECUTORA DE PROYECTOS DE DESARROLLO AGROFORESTAL (UTEPDA)",
}

# Diccionario de traducción por columna final de SRIR2.csv
LABEL_TRANSLATORS = {
    "sexo": SEXO_LABELS,
    "documento": DOCUMENTO_LABELS,
    "pertenece_organizacion": ORGANIZACION_LABELS,
    "doc_propiedad": DOC_PROPIEDAD_LABELS,
    "actividad_tipo": ACTIVIDAD_TIPO_LABELS,
    "entidad_ejecutora": ENTIDAD_LABELS,
}
