from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import datetime

doc = Document()

# ── Márgenes ──
for section in doc.sections:
    section.top_margin    = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin   = Cm(3)
    section.right_margin  = Cm(2.5)

# ── Paleta (hex strings sin #) ──
C_VERDE_OSCURO = "1a3a2a"
C_VERDE_MEDIO  = "2e7d52"
C_GRIS_TEXTO   = "2c2c2c"
C_BLANCO       = "FFFFFF"
C_FILA_PAR     = "f5faf7"
C_CODE_BG      = "f0f4f0"
C_NOTE_BG      = "e8f5ee"
C_GRIS_CLARO   = "f5f5f5"

def rgb(hex_str):
    h = hex_str.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

# ── Helpers ──
def set_cell_bg(cell, hex_color):
    tc   = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd  = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color.upper())
    tcPr.append(shd)

def set_para_bg(para, hex_color):
    pPr = para._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color.upper())
    pPr.append(shd)

def add_hr(doc, hex_color=C_VERDE_MEDIO):
    p   = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pb  = OxmlElement("w:pBdr")
    bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"),   "single")
    bot.set(qn("w:sz"),    "6")
    bot.set(qn("w:space"), "1")
    bot.set(qn("w:color"), hex_color.upper())
    pb.append(bot)
    pPr.append(pb)
    p.paragraph_format.space_after  = Pt(4)
    p.paragraph_format.space_before = Pt(0)
    return p

def heading1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(text.upper())
    run.bold           = True
    run.font.size      = Pt(13)
    run.font.color.rgb = rgb(C_VERDE_OSCURO)
    add_hr(doc, C_VERDE_MEDIO)

def heading2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after  = Pt(2)
    run = p.add_run(text)
    run.bold           = True
    run.font.size      = Pt(11)
    run.font.color.rgb = rgb(C_VERDE_MEDIO)

def body(doc, text, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after  = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)
    run = p.add_run(text)
    run.font.size      = Pt(10.5)
    run.font.color.rgb = rgb(C_GRIS_TEXTO)

def bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after  = Pt(3)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.left_indent  = Cm(0.8)
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True; r.font.size = Pt(10.5); r.font.color.rgb = rgb(C_GRIS_TEXTO)
        r2 = p.add_run(text)
        r2.font.size = Pt(10.5); r2.font.color.rgb = rgb(C_GRIS_TEXTO)
    else:
        r = p.add_run(text)
        r.font.size = Pt(10.5); r.font.color.rgb = rgb(C_GRIS_TEXTO)

def code_block(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(8)
    p.paragraph_format.left_indent  = Cm(0.5)
    p.paragraph_format.right_indent = Cm(0.5)
    set_para_bg(p, C_CODE_BG)
    run = p.add_run(text)
    run.font.name      = "Courier New"
    run.font.size      = Pt(9)
    run.font.color.rgb = rgb("1a5c38")

def note_box(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after  = Pt(10)
    p.paragraph_format.left_indent  = Cm(0.5)
    set_para_bg(p, C_NOTE_BG)
    r1 = p.add_run("  Nota:  ")
    r1.bold = True; r1.font.size = Pt(10); r1.font.color.rgb = rgb(C_VERDE_MEDIO)
    r2 = p.add_run(text)
    r2.font.size = Pt(10); r2.font.color.rgb = rgb(C_GRIS_TEXTO)

def make_table(doc, headers, rows_data, col_widths):
    tbl = doc.add_table(rows=len(rows_data) + 1, cols=len(headers))
    tbl.style     = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit   = False
    for i, row in enumerate(tbl.rows):
        for j, cell in enumerate(row.cells):
            cell.width = col_widths[j]
    # Encabezado
    for j, h in enumerate(headers):
        c = tbl.rows[0].cells[j]
        set_cell_bg(c, C_VERDE_OSCURO)
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True; r.font.size = Pt(10); r.font.color.rgb = rgb(C_BLANCO)
    # Filas
    for i, row_d in enumerate(rows_data):
        row = tbl.rows[i + 1]
        bg  = C_FILA_PAR if i % 2 == 0 else C_BLANCO
        for j, val in enumerate(row_d):
            c = row.cells[j]
            set_cell_bg(c, bg)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j < 2 and len(headers) > 2 else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(val))
            r.font.size = Pt(9.5); r.font.color.rgb = rgb(C_GRIS_TEXTO)
            if j == 0 and len(headers) == 3:
                r.font.name = "Courier New"; r.font.size = Pt(9); r.bold = True
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return tbl

# ════════════════════════════════════════
#  PORTADA
# ════════════════════════════════════════
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(60)
p.paragraph_format.space_after  = Pt(4)
r = p.add_run("Everwod IA — Sistema de FAQs")
r.bold = True; r.font.size = Pt(24); r.font.color.rgb = rgb(C_VERDE_OSCURO)

p2 = doc.add_paragraph()
p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
p2.paragraph_format.space_after = Pt(2)
r2 = p2.add_run("Documentación técnica y guía de uso")
r2.font.size = Pt(13); r2.font.color.rgb = rgb(C_VERDE_MEDIO)

p3 = doc.add_paragraph()
p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
p3.paragraph_format.space_after = Pt(60)
r3 = p3.add_run(f"v1.0  ·  {datetime.date.today().strftime('%B %Y')}")
r3.font.size = Pt(10); r3.font.color.rgb = rgb("888888")

add_hr(doc, C_VERDE_OSCURO)

# ════════════════════════════════════════
#  1. QUÉ ES
# ════════════════════════════════════════
heading1(doc, "1. ¿Qué es este sistema?")
body(doc,
    "Everwod IA FAQs es una herramienta interna que analiza el historial de conversaciones "
    "del chatbot de cada empresa cliente y detecta automáticamente las preguntas más frecuentes "
    "que los usuarios hacen. A partir de esas conversaciones, el sistema genera sugerencias de "
    "FAQ que un revisor humano puede aprobar o rechazar antes de publicarlas."
)
body(doc,
    "El objetivo es eliminar el trabajo manual de revisar miles de conversaciones para "
    "descubrir patrones. El sistema lo hace en segundos, y el revisor solo interviene al "
    "final para validar la calidad del resultado."
)
heading2(doc, "Problema que resuelve")
body(doc,
    "Los chatbots acumulan decenas de miles de conversaciones. Sin esta herramienta, "
    "identificar qué preguntan realmente los usuarios requeriría leer conversación por "
    "conversación. Con el sistema, ese análisis se ejecuta con un solo click y los "
    "resultados aparecen ordenados por empresa en un panel web."
)

# ════════════════════════════════════════
#  2. ARQUITECTURA
# ════════════════════════════════════════
heading1(doc, "2. Arquitectura del sistema")
body(doc,
    "El sistema está compuesto por tres microservicios independientes que se comunican "
    "a través de archivos intermedios y una API REST. Cada uno corre en su propio proceso "
    "y puerto, lo que permite levantarlos o reiniciarlos por separado."
)

make_table(doc,
    ["Servicio", "Puerto", "Responsabilidad"],
    [
        ("ingest_service",      "8001", "Lee conversaciones de PostgreSQL y genera conversations.jsonl"),
        ("embed_service",       "8002", "Convierte textos en vectores numéricos. Servicio auxiliar."),
        ("suggestion_service",  "8003", "Agrupa preguntas similares por empresa y genera sugerencias de FAQ"),
        ("validation_service",  "8004", "Registra aprobaciones y rechazos. Exporta el Excel final."),
    ],
    [Cm(4.5), Cm(2.2), Cm(9.3)]
)

heading2(doc, "Flujo de datos")
body(doc, "Los servicios no se llaman entre sí directamente. El resultado de cada etapa queda en un archivo que el siguiente servicio lee cuando lo necesita:")
code_block(doc,
    "PostgreSQL  →  ingest_service  →  data/conversations.jsonl\n"
    "                    ↓\n"
    "           suggestion_service  →  data/faq_suggestions.json\n"
    "                    ↓\n"
    "           validation_service  →  data/faq_validations.json\n"
    "                    ↓\n"
    "              frontend/index.html  (panel web)"
)

heading2(doc, "Privacidad de datos")
body(doc,
    "Antes de guardar cualquier sugerencia, el sistema aplica redacción automática sobre "
    "preguntas y respuestas. Los nombres de personas, correos electrónicos y números de "
    "teléfono son reemplazados por etiquetas neutras: [persona], [correo] y [telefono]. "
    "El nombre de la empresa se protege explícitamente para no ser reemplazado por error."
)

# ════════════════════════════════════════
#  3. REQUISITOS
# ════════════════════════════════════════
heading1(doc, "3. Requisitos previos")
body(doc, "No se requiere Docker, Node.js ni ningún otro entorno adicional.")
make_table(doc,
    ["Herramienta", "Versión mínima", "Para qué se usa"],
    [
        ("Python",      "3.10+",      "Ejecutar todos los servicios del backend"),
        ("PostgreSQL",  "13+",        "Base de datos con el historial de conversaciones"),
        ("pip",         "incluido",   "Gestión de dependencias Python"),
    ],
    [Cm(4), Cm(3), Cm(9)]
)

# ════════════════════════════════════════
#  4. INSTALACIÓN
# ════════════════════════════════════════
heading1(doc, "4. Instalación paso a paso")

heading2(doc, "4.1  Entorno virtual y dependencias")
body(doc, "Abre una terminal en la carpeta del proyecto y ejecuta:")
code_block(doc,
    "# Crear el entorno virtual\n"
    "python -m venv venv\n\n"
    "# Activarlo (Windows)\n"
    "venv\\Scripts\\activate\n\n"
    "# Activarlo (Linux / macOS)\n"
    "source venv/bin/activate\n\n"
    "# Instalar dependencias\n"
    "pip install -r requirements.txt\n"
    "pip install langdetect openpyxl"
)
note_box(doc,
    "La primera vez que se levante suggestion_service.py se descargará el modelo de "
    "embeddings paraphrase-multilingual-MiniLM-L12-v2 (~400 MB). Esto solo ocurre una vez."
)

heading2(doc, "4.2  Archivo de configuración .env")
body(doc, "Crea un archivo llamado .env en la raíz del proyecto con las credenciales de tu base de datos:")
code_block(doc,
    "# Conexión a PostgreSQL\n"
    "DB_NAME=nombre_de_tu_base_de_datos\n"
    "DB_USER=postgres\n"
    "DB_PASSWORD=tu_contraseña\n"
    "DB_HOST=localhost\n"
    "DB_PORT=5432\n\n"
    "# Parámetros del pipeline\n"
    "FAQ_LLM_ENABLED=false\n"
    "FAQ_CLUSTER_EPS=0.34\n"
    "FAQ_MIN_CLUSTER_SIZE=3\n"
    "FAQ_SKIP_EXISTING=true\n"
    "FAQ_DUPLICATE_THRESHOLD=0.78"
)

heading2(doc, "4.3  Verificar la conexión a la base de datos")
body(doc, "Antes de levantar los servicios, confirma que la BD responde:")
code_block(doc, "python test_connection.py")
body(doc, "Una salida correcta muestra el número de filas en chat_messages y la lista de tablas disponibles.")

# ════════════════════════════════════════
#  5. EJECUCIÓN
# ════════════════════════════════════════
heading1(doc, "5. Cómo ejecutar el sistema")
body(doc,
    "Se necesitan tres terminales abiertas simultáneamente, todas con el entorno virtual activado. "
    "Cada terminal ejecuta un servicio independiente."
)

heading2(doc, "Terminal 1 — Servicio de ingesta (puerto 8001)")
code_block(doc, "python ingest_service.py\n# Confirma: INFO: Uvicorn running on http://127.0.0.1:8001")

heading2(doc, "Terminal 2 — Servicio de sugerencias (puerto 8003)")
code_block(doc, "python suggestion_service.py\n# Confirma: INFO: Uvicorn running on http://127.0.0.1:8003")

heading2(doc, "Terminal 3 — Servicio de validación (puerto 8004)")
code_block(doc, "python validation_service.py\n# Confirma: INFO: Uvicorn running on http://127.0.0.1:8004")

body(doc,
    "Con los tres servicios corriendo, abre el archivo frontend/index.html directamente en "
    "el navegador. No requiere servidor web adicional."
)
note_box(doc,
    "Para verificar que un servicio está activo, abre su URL de salud en el navegador: "
    "http://127.0.0.1:8001/health · http://127.0.0.1:8003/health · http://127.0.0.1:8004/health"
)

# ════════════════════════════════════════
#  6. PANEL WEB
# ════════════════════════════════════════
heading1(doc, "6. Uso del panel web")
body(doc,
    "El panel es la interfaz principal del sistema. Desde ahí se ejecuta todo el pipeline "
    "y se gestionan las FAQs sin necesidad de usar la terminal o Postman."
)

heading2(doc, "Barra de Pipeline")
body(doc, "Controla la ingesta y la generación de sugerencias. El flujo correcto siempre es INGEST primero, luego SUGGEST.")
bullet(doc, "Define cuántos mensajes leer de la BD (entre 100 y 35.000).", "LIMIT:  ")
bullet(doc, "Define cuántos días hacia atrás consultar (recomendado: 365).", "DAYS:  ")
bullet(doc, "Lee las conversaciones de PostgreSQL y genera el archivo intermedio.", "INGEST:  ")
bullet(doc, "Procesa las conversaciones y genera las sugerencias de FAQ.", "SUGGEST:  ")
doc.add_paragraph()

heading2(doc, "Filtros de Sugerencias")
bullet(doc, "Muestra únicamente las FAQs de la empresa seleccionada.", "Empresa:  ")
bullet(doc, "Filtra por pendientes, aprobadas o rechazadas.", "Estado:  ")
doc.add_paragraph()

heading2(doc, "Tarjetas de FAQ")
body(doc,
    "Cada tarjeta muestra la empresa, el tamaño del cluster (N), el score de cohesión, "
    "la pregunta representativa, la respuesta sugerida y ejemplos reales de conversaciones "
    "que forman ese grupo."
)
bullet(doc, "Marca la FAQ como válida y lista para publicar.", "[ APROBAR ]:  ")
bullet(doc, "Descarta la FAQ.", "[ RECHAZAR ]:  ")
doc.add_paragraph()

heading2(doc, "Tab de Historial")
body(doc, "Muestra todas las decisiones tomadas con fecha, revisor y estado. Útil para auditar qué se aprobó y quién lo hizo.")

heading2(doc, "Exportar a Excel")
body(doc,
    "El botón EXPORT XLSX descarga un archivo con todas las FAQs aprobadas, incluyendo "
    "empresa, pregunta, respuesta, tamaño de cluster, score y fecha de revisión."
)

# ════════════════════════════════════════
#  7. CÓMO FUNCIONA EL SUGGEST
# ════════════════════════════════════════
heading1(doc, "7. Cómo funciona el proceso de sugerencias")
body(doc,
    "Este es el núcleo del sistema. Entender cada paso ayuda a interpretar los "
    "resultados y ajustar los parámetros cuando sea necesario."
)

pasos = [
    ("Paso 1 — Filtrado de mensajes válidos",
     "No todos los mensajes son candidatos a FAQ. Se descartan saludos, despedidas, "
     "mensajes con correos o teléfonos, textos menores a 3 palabras, textos mayores a "
     "280 caracteres y preguntas sobre agendas personales. Solo pasan los mensajes que "
     "tienen señal de pregunta e intención de negocio reconocible."),
    ("Paso 2 — Generación de embeddings",
     "Cada pregunta válida se convierte en un vector numérico usando el modelo "
     "paraphrase-multilingual-MiniLM-L12-v2, que entiende semántica en más de 50 idiomas. "
     "Frases con el mismo significado pero distintas palabras quedan cerca en el espacio vectorial."),
    ("Paso 3 — Clustering por empresa",
     "Las preguntas se agrupan usando el algoritmo DBSCAN. Cada empresa se procesa de forma "
     "completamente independiente, así que las FAQs de una empresa nunca se mezclan con las "
     "de otra. Un grupo se forma cuando al menos FAQ_MIN_CLUSTER_SIZE mensajes están "
     "suficientemente cerca entre sí (controlado por FAQ_CLUSTER_EPS)."),
    ("Paso 4 — Pregunta representativa",
     "De cada grupo se elige la pregunta que está más cerca del centro geométrico del cluster. "
     "Esa pregunta se convierte en el título de la FAQ."),
    ("Paso 5 — Generación de la respuesta",
     "Con FAQ_LLM_ENABLED=false (recomendado), la respuesta es la más frecuente entre las "
     "respuestas históricas del asistente para ese grupo. Con true, el modelo Qwen redacta "
     "una respuesta nueva usando las respuestas históricas como contexto."),
    ("Paso 6 — Redacción de datos personales",
     "Antes de guardar la pregunta y la respuesta, el sistema aplica expresiones regulares "
     "para detectar y reemplazar datos sensibles. El nombre de la empresa se protege "
     "explícitamente para no ser reemplazado por error."),
    ("Paso 7 — Descarte de duplicados",
     "Si FAQ_SKIP_EXISTING=true, el sistema compara cada sugerencia con las FAQs ya "
     "existentes en agent_faqs. Si la similitud supera FAQ_DUPLICATE_THRESHOLD, la sugerencia se omite."),
]
for titulo, desc in pasos:
    heading2(doc, titulo)
    body(doc, desc, space_after=8)

# ════════════════════════════════════════
#  8. VARIABLES DE CONFIGURACIÓN
# ════════════════════════════════════════
heading1(doc, "8. Variables de configuración")
body(doc, "Todas las variables se definen en el archivo .env. Después de cambiar cualquier variable hay que reiniciar el servicio correspondiente.")

make_table(doc,
    ["Variable", "Default", "Qué controla"],
    [
        ("FAQ_LLM_ENABLED",        "false", "Activa el modelo local Qwen para generar respuestas. Con false usa la respuesta histórica más frecuente."),
        ("FAQ_LLM_MODEL",          "Qwen/Qwen2.5-0.5B-Instruct", "Modelo de lenguaje local. Solo aplica si LLM_ENABLED=true."),
        ("FAQ_CLUSTER_EPS",        "0.34",  "Radio del cluster DBSCAN. Valores más altos agrupan preguntas menos similares."),
        ("FAQ_MIN_CLUSTER_SIZE",   "3",     "Mínimo de preguntas similares para crear una FAQ. Bajar a 2 genera más FAQs."),
        ("FAQ_SKIP_EXISTING",      "true",  "Omite FAQs que ya existen en la tabla agent_faqs de la BD."),
        ("FAQ_DUPLICATE_THRESHOLD","0.78",  "Similitud semántica mínima (0–1) para considerar que una FAQ ya existe."),
        ("DB_NAME / DB_USER / ...", "—",    "Credenciales de conexión a PostgreSQL. Obligatorias."),
    ],
    [Cm(5), Cm(2.5), Cm(8.5)]
)

# ════════════════════════════════════════
#  9. SCHEDULER
# ════════════════════════════════════════
heading1(doc, "9. Pipeline automático (scheduler)")
body(doc,
    "Para entornos donde se quiere actualizar las FAQs sin intervención manual, "
    "scheduler.py ejecuta el pipeline completo cada 24 horas:"
)
code_block(doc, "python scheduler.py")
body(doc,
    "Corre en primer plano y muestra el resultado de cada ejecución en la terminal. "
    "Para detenerlo, presiona Ctrl + C. No requiere que los servicios estén levantados "
    "como servidores; importa directamente las funciones internas."
)

# ════════════════════════════════════════
#  10. PROBLEMAS FRECUENTES
# ════════════════════════════════════════
heading1(doc, "10. Problemas frecuentes y soluciones")

problemas = [
    ("ERR: INGEST FAILED en el panel",
     "El servicio de ingesta no está corriendo o se cayó por un error de base de datos. "
     "Revisa la Terminal 1 donde corre ingest_service.py. Si se cerró, vuélvela a abrir "
     "y ejecuta python ingest_service.py."),
    ("Solo aparecen 2 o 3 empresas en el filtro",
     "El dropdown solo muestra empresas con al menos una FAQ generada. Si el rango de días "
     "es muy corto, pocas empresas tendrán suficientes preguntas repetidas. Solución: "
     "subir DAYS a 365 y volver a correr INGEST → SUGGEST."),
    ("Pocas FAQs generadas a pesar de muchos mensajes",
     "Los filtros de calidad descartan la mayoría de los mensajes. Para generar más FAQs: "
     "aumentar DAYS, bajar FAQ_MIN_CLUSTER_SIZE a 2, o poner FAQ_SKIP_EXISTING=false."),
    ("El panel muestra [persona], [correo] o [telefono] en los textos",
     "Esto es el comportamiento esperado. El sistema redacta automáticamente los datos "
     "personales antes de mostrar cualquier sugerencia."),
    ("suggestion_service.py tarda mucho en arrancar",
     "La primera vez descarga el modelo de embeddings (~400 MB). Las siguientes veces "
     "carga desde caché y arranca en pocos segundos."),
    ("Insufficient user messages to generate FAQ suggestions",
     "El rango de días o el límite de mensajes es demasiado pequeño. Aumentar DAYS y LIMIT suele resolverlo."),
]
for titulo, desc in problemas:
    heading2(doc, titulo)
    body(doc, desc, space_after=10)

# ════════════════════════════════════════
#  11. ESTRUCTURA DE ARCHIVOS
# ════════════════════════════════════════
heading1(doc, "11. Estructura de archivos del proyecto")
code_block(doc,
    "Everwod_IA_FAQs/\n"
    "│\n"
    "├── frontend/                    # Panel web (sin servidor)\n"
    "│   ├── index.html\n"
    "│   ├── css/styles.css\n"
    "│   └── js/app.js\n"
    "│\n"
    "├── data/                        # Generado automáticamente\n"
    "│   ├── conversations.jsonl      # Salida de ingest_service\n"
    "│   ├── faq_suggestions.json     # Salida de suggestion_service\n"
    "│   └── faq_validations.json     # Salida de validation_service\n"
    "│\n"
    "├── faq_common.py                # Conexión a BD y utilidades\n"
    "├── faq_models.py                # Modelos de datos (Pydantic)\n"
    "├── ingest_service.py            # Puerto 8001\n"
    "├── embed_service.py             # Puerto 8002 (auxiliar)\n"
    "├── suggestion_service.py        # Puerto 8003\n"
    "├── validation_service.py        # Puerto 8004\n"
    "├── scheduler.py                 # Pipeline automático cada 24h\n"
    "├── test_connection.py           # Diagnóstico de BD\n"
    "├── requirements.txt\n"
    "└── .env                        # Credenciales (no subir a git)"
)

# ── Pie de página ──
doc.add_paragraph()
add_hr(doc, C_VERDE_OSCURO)
pf = doc.add_paragraph()
pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
pf.paragraph_format.space_before = Pt(8)
rf = pf.add_run(f"Everwod IA FAQs  ·  Documentación interna  ·  {datetime.date.today().year}")
rf.font.size = Pt(8.5); rf.font.color.rgb = rgb("aaaaaa")

# ── Guardar ──
output = "Everwod_IA_FAQs_Documentacion.docx"
doc.save(output)
print(f"Documento generado: {output}")
