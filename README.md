# Everwod IA — Generador de FAQs

Sistema que lee el historial de conversaciones de un chatbot almacenado en PostgreSQL, detecta automáticamente las preguntas más frecuentes agrupando mensajes similares con inteligencia artificial, y presenta esas sugerencias en un panel web para que un humano las apruebe o rechace antes de publicarlas.

---

## Cómo funciona (resumen visual)

```
PostgreSQL
  └─ chat_messages, workspaces, agent_faqs
          │
          ▼
  ingest_service  (puerto 8001)
  Lee conversaciones históricas y las guarda como pares
  pregunta/respuesta en  data/conversations.jsonl
          │
          ▼
  suggestion_service  (puerto 8003)
  Convierte preguntas en vectores numéricos (embeddings),
  las agrupa por empresa con DBSCAN y genera una FAQ
  representativa por grupo → data/faq_suggestions.json
          │
          ▼
  validation_service  (puerto 8004)
  Permite aprobar, rechazar o marcar FAQs para revisión.
  Guarda las decisiones en data/faq_validations.json
  y exporta un .xlsx con las aprobadas.
          │
          ▼
  frontend/index.html
  Panel web con estética de terminal. Muestra las FAQs
  por empresa, permite filtrarlas y validarlas con un click.
```

---

## Requisitos previos

Antes de empezar necesitas tener instalado:

| Herramienta | Versión mínima | Para qué se usa |
|---|---|---|
| Python | 3.10 | Ejecutar todos los servicios |
| PostgreSQL | 13+ | Base de datos con el historial de conversaciones |
| pip | incluido con Python | Instalar dependencias |

> **No se necesita Docker, Node.js ni ninguna otra herramienta.**

---

## Estructura del proyecto

```
Everwod_IA_FAQs/
│
├── frontend/                    # Panel web (no requiere servidor)
│   ├── index.html
│   ├── css/styles.css
│   └── js/app.js
│
├── data/                        # Se crea automáticamente al primer uso
│   ├── conversations.jsonl      # Generado por ingest_service
│   ├── faq_suggestions.json     # Generado por suggestion_service
│   └── faq_validations.json     # Generado por validation_service
│
├── faq_common.py                # Conexión a BD y utilidades compartidas
├── faq_models.py                # Modelos de datos (Pydantic)
├── ingest_service.py            # Servicio de ingesta        → puerto 8001
├── embed_service.py             # Servicio de embeddings     → puerto 8002
├── suggestion_service.py        # Servicio de sugerencias    → puerto 8003
├── validation_service.py        # Servicio de validación     → puerto 8004
├── scheduler.py                 # Pipeline automático cada 24h (opcional)
├── test_connection.py           # Diagnóstico de conexión a BD
├── requirements.txt             # Dependencias Python
└── .env                        # Credenciales (debes crearlo tú)
```

---

## Paso 1 — Crear el entorno virtual e instalar dependencias

Abre una terminal en la carpeta del proyecto y ejecuta:

```bash
# Crear el entorno virtual
python -m venv venv

# Activarlo (Windows)
venv\Scripts\activate

# Activarlo (Linux / macOS)
source venv/bin/activate
```

Una vez activado, el prompt de la terminal mostrará `(venv)` al inicio. Luego instala las dependencias:

```bash
pip install -r requirements.txt
pip install langdetect openpyxl
```

> La primera vez que levantes `suggestion_service.py` se descargará el modelo de embeddings `paraphrase-multilingual-MiniLM-L12-v2` (~400 MB). Esto solo ocurre una vez.

---

## Paso 2 — Crear el archivo `.env`

Crea un archivo llamado `.env` en la raíz del proyecto con las credenciales de tu base de datos:

```env
# Conexión a PostgreSQL
DB_NAME=nombre_de_tu_base_de_datos
DB_USER=postgres
DB_PASSWORD=tu_contraseña
DB_HOST=localhost
DB_PORT=5432

# Configuración del pipeline de FAQs
FAQ_LLM_ENABLED=false
FAQ_CLUSTER_EPS=0.34
FAQ_MIN_CLUSTER_SIZE=3
FAQ_SKIP_EXISTING=true
FAQ_DUPLICATE_THRESHOLD=0.78
```

**Descripción de cada variable de configuración:**

| Variable | Valor por defecto | Qué controla |
|---|---|---|
| `FAQ_LLM_ENABLED` | `false` | Activa (`true`) o desactiva (`false`) el modelo local Qwen para redactar respuestas. Con `false` usa la respuesta histórica más frecuente, que es más rápido. |
| `FAQ_LLM_MODEL` | `Qwen/Qwen2.5-0.5B-Instruct` | Modelo de lenguaje local para generar respuestas (solo si `FAQ_LLM_ENABLED=true`). |
| `FAQ_CLUSTER_EPS` | `0.34` | Qué tan similares deben ser dos preguntas para agruparse. Valor más bajo = grupos más estrictos. |
| `FAQ_MIN_CLUSTER_SIZE` | `3` | Mínimo de preguntas iguales necesarias para crear una FAQ. |
| `FAQ_SKIP_EXISTING` | `true` | Omite FAQs que ya existen en la tabla `agent_faqs` de la BD. |
| `FAQ_DUPLICATE_THRESHOLD` | `0.78` | Similitud mínima (0 a 1) para considerar que una FAQ ya existe. |

---

## Paso 3 — Verificar la conexión a la base de datos

```bash
python test_connection.py
```

Si todo está bien, verás algo como:

```
Conexión exitosa a PostgreSQL.
Número de filas en 'chat_messages': 85432
Tablas en la base de datos:
- chat_messages
- agent_chats
- agent_faqs
- agents
- workspaces
- ...
Conexión cerrada.
```

Si aparece un error, revisa que:
- PostgreSQL esté corriendo.
- Las credenciales en `.env` sean correctas.
- El nombre de la base de datos en `DB_NAME` sea el correcto.

---

## Paso 4 — Levantar los servicios

Necesitas **3 terminales abiertas simultáneamente**, todas con el entorno virtual activado (`venv\Scripts\activate`).

### Terminal 1 — Servicio de ingesta
```bash
python ingest_service.py
```
Espera ver: `INFO: Uvicorn running on http://127.0.0.1:8001`

### Terminal 2 — Servicio de sugerencias
```bash
python suggestion_service.py
```
Espera ver: `INFO: Uvicorn running on http://127.0.0.1:8003`
> La primera vez descargará el modelo de IA (~400 MB). Las siguientes veces arranca en segundos.

### Terminal 3 — Servicio de validación
```bash
python validation_service.py
```
Espera ver: `INFO: Uvicorn running on http://127.0.0.1:8004`

---

## Paso 5 — Usar el panel web

Con los 3 servicios corriendo, abre el archivo `frontend/index.html` directamente en tu navegador (doble click o arrastrar al navegador). No necesita servidor web.

### Qué puedes hacer desde el panel

**Barra de Pipeline** (parte superior):
1. Ajusta el límite de mensajes (`LIMIT`) y los días hacia atrás (`DAYS`) que quieres analizar.
2. Haz click en **INGEST** para importar las conversaciones desde PostgreSQL.
3. Haz click en **SUGGEST** para generar las FAQs agrupando preguntas similares.

**Sección de Sugerencias**:
- Filtra por **empresa** para ver solo las FAQs de esa compañía.
- Filtra por **estado** (pendientes, aprobadas, rechazadas).
- Cada tarjeta muestra la pregunta FAQ, la respuesta sugerida y ejemplos reales del cluster.
- Haz click en **[ APROBAR ]** o **[ RECHAZAR ]** para validar cada FAQ.

**Tab de Historial**:
- Muestra todas las validaciones realizadas con fecha, revisor y estado.

**Botón EXPORT XLSX**:
- Descarga un Excel con todas las FAQs aprobadas, listo para importar o compartir.

---

## Paso 6 — Flujo completo explicado

### ¿Qué hace el INGEST?

Lee la tabla `chat_messages` de PostgreSQL, agrupa los mensajes por conversación y empresa (`workspace`), y extrae pares de pregunta (mensaje del usuario) + respuesta (mensaje del asistente). El resultado se guarda en `data/conversations.jsonl`.

Parámetros que puedes ajustar:
- **LIMIT**: máximo de mensajes a leer (100 – 35.000).
- **DAYS**: cuántos días hacia atrás consultar (1 – 730).

### ¿Qué hace el SUGGEST?

1. Carga las conversaciones del JSONL.
2. Filtra solo los mensajes que parecen preguntas reales de FAQ (descarta saludos, mensajes con correos o teléfonos, mensajes muy cortos, etc.).
3. Convierte cada pregunta en un vector numérico usando el modelo multilingüe `paraphrase-multilingual-MiniLM-L12-v2`.
4. Agrupa preguntas similares con el algoritmo DBSCAN, **procesando cada empresa por separado** para que las FAQs no se mezclen entre compañías.
5. Por cada grupo, selecciona la pregunta más representativa y construye una respuesta basada en las respuestas históricas del asistente.
6. Aplica redacción automática para **eliminar nombres, correos y teléfonos** de las preguntas y respuestas antes de mostrarlos.
7. Descarta clusters que ya existen en `agent_faqs` (si `FAQ_SKIP_EXISTING=true`).
8. Guarda el resultado en `data/faq_suggestions.json`.

### ¿Qué hace el VALIDATE?

Registra las decisiones humanas (aprobar / rechazar) sobre cada FAQ sugerida. Las decisiones se guardan en `data/faq_validations.json` y se pueden exportar a Excel.

---

## Pipeline automático (opcional)

Si quieres que el sistema se actualice solo cada 24 horas sin intervención manual, ejecuta en una terminal aparte:

```bash
python scheduler.py
```

Esto correrá el INGEST + SUGGEST automáticamente cada día. Para detenerlo, presiona `Ctrl + C`.

> El `scheduler.py` necesita que `ingest_service.py` y `suggestion_service.py` estén importables en el mismo entorno, no que estén corriendo como servidores separados.

---

## Verificar que los servicios están activos

Puedes abrir estas URLs en el navegador para confirmar que cada servicio responde:

| Servicio | URL de salud |
|---|---|
| Ingesta | http://127.0.0.1:8001/health |
| Sugerencias | http://127.0.0.1:8003/health |
| Validación | http://127.0.0.1:8004/health |

Todas deben responder: `{"status": "ok", ...}`

---

## Solución de problemas frecuentes

**El panel web muestra "ERR: NO SE PUDO CONECTAR AL SERVICIO 8003"**
→ El servicio de sugerencias no está corriendo. Ejecuta `python suggestion_service.py` en una terminal.

**`python test_connection.py` falla con "tabla chat_messages no existe"**
→ El nombre de la tabla puede ser diferente. Revisa la lista de tablas que imprime el script y ajusta la consulta en `ingest_service.py` si es necesario.

**`suggestion_service.py` tarda mucho en arrancar**
→ Está descargando el modelo de embeddings por primera vez (~400 MB). Solo ocurre en el primer arranque.

**El filtro de empresa no muestra nada al seleccionar una empresa**
→ Haz click en **RELOAD** para recargar las sugerencias. Si el problema persiste, ejecuta el pipeline completo (INGEST → SUGGEST) de nuevo.

**"Insufficient user messages to generate FAQ suggestions"**
→ El rango de días o el límite de mensajes es muy pequeño, o las conversaciones disponibles no contienen suficientes preguntas válidas. Aumenta `LIMIT` o `DAYS` en el panel y vuelve a ejecutar.

**Las FAQs muestran `[persona]`, `[correo]` o `[telefono]` en el texto**
→ Esto es correcto. El sistema redacta automáticamente los datos personales antes de mostrar las FAQs, reemplazándolos con etiquetas neutras para proteger la privacidad.
