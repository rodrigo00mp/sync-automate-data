# Sincronización y Automatización de Datos

Proyecto en Python/FastAPI que demuestra **automatización de procesos, integración de sistemas y generación de reportes**, utilizando:
- Python (Pandas, SQLAlchemy, FastAPI)
- MySQL (almacenamiento y reportes)
- APScheduler (automatización de tareas)
- dotenv (gestión de configuración)

---

## 🎯 Propósito
Este proyecto demuestra cómo diseñar un sistema de automatización y orquestación de datos:
- Integra información proveniente de diferentes fuentes en una base de datos estructurada.
- Procesa y transforma los datos aplicando reglas de negocio simples.
- Expone reportes y permite ejecutar procesos manualmente a través de una API.
- Programa tareas automáticas para garantizar la actualización y confiabilidad de la información sin intervención manual.

---

## 🛠 Tecnologías
- **Python 3.10+**
- **FastAPI** para API
- **SQLAlchemy** para acceso a BD
- **Pandas** para parseo y limpieza de CSV
- **APScheduler** para tareas programadas
- **MySQL** como base de datos
- **dotenv** para configuración

---

## 📂 Estructura
```
src/
 ├── app.py                # FastAPI + scheduler
 ├── db.py                 # conexión a BD + healthcheck
 └── etl/
     ├── ingest_crm.py     # ETL de CRM (CSV → BD)
     └── process_survey.py # ETL de encuestas (CSV → Casos)
data/
 ├── crm_export.csv        # Datos de CRM de ejemplo
 └── survey_responses.csv  # Encuestas de ejemplo
sql/
 └── schema.sql            # Esquema inicial de BD
```

---

## ⚙️ Configuración
1. Instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```
2. Crear archivo `.env`:
   ```
   MYSQL_URI=mysql+pymysql://user:pass@localhost:3306/etl_demo
   CRM_CSV=data/crm_export.csv
   SURVEY_CSV=data/survey_responses.csv
   SCHEDULER_ENABLED=true
   ```
3. Crear la base de datos a partir de `sql/schema.sql`.
4. Correr la API:
   ```bash
   uvicorn src.app:app --reload
   ```

---

## 🚀 Endpoints principales
- **Salud del sistema** → `GET /health`
- **Disparar trabajos manualmente**
  - `POST /run/ingest_crm`
  - `POST /run/process_survey`
- **Reportes**
  - `GET /reports/enrollment` (inscripciones por programa/estado)
  - `GET /reports/cases` (casos por categoría/prioridad/estado)
- **Estado del scheduler** (debug)
  - `GET /scheduler/status`

---

## 📊 Qué observar
- Ingesta CRM → tablas `students` y `enrollments` pobladas, sin duplicados.
- Procesamiento de encuestas → detractores con palabras clave → nuevos `cases`.
- Reportes → resúmenes agregados vía API.
- Tabla `job_runs` → log de cada ejecución (hora inicio/fin, éxito, registros procesados).

---

## 🔒 Confiabilidad
- **ETL idempotente**: evita duplicados con upserts.
- **Automatización**: tareas corren cada hora/día vía APScheduler.
- **Feature flag**: se desactiva el scheduler con `.env`.
- **Observabilidad**: reportes + logs en la BD.
