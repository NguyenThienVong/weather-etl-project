# Weather ETL Pipeline

An end-to-end data engineering project that collects current weather for multiple Vietnamese cities (`Ho Chi Minh City,VN`, `Hanoi,VN`, `Da Nang,VN`, `Binh Dinh,VN`) from the OpenWeather API, transforms the responses with Python and Pandas, and upserts the results into PostgreSQL. Apache Airflow orchestrates the workflow with Dynamic Task Mapping, and Docker Compose runs Airflow, PostgreSQL, and Redis.

## Architecture

[Open the Weather ETL architecture diagram in Lucidchart](https://lucid.app/lucidchart/c9dfcf0c-0c62-4f41-88e7-f88123487cef/edit?viewport_loc=-40%2C-214%2C1400%2C938%2C0_0&invitationId=inv_7552b718-3a54-4bb5-9042-46397011eedb)

The link opens the Lucidchart diagram editor. To embed a rendered image here, replace it with a publicly accessible image URL; the provided URL is an editor link, not a direct image URL.

```text
OpenWeather API (4 cities in parallel)
      |
      v
Extract JSON (data/bronze/) -> Transform with Pandas (data/silver/) -> Upsert into PostgreSQL (weather_dwh)
                                       ^                                      ^
                                       |                                      |
                        Airflow DAG (weather_pipeline), Dynamic Task Mapping (hourly)
                                       |
                        Docker Compose: Airflow + PostgreSQL + Redis
```

## ETL workflow

1. **Extract (Bronze):** Request current weather from OpenWeather for each configured city in parallel (`extract.expand`) and save raw JSON files to `data/bronze/{city}_{run_id}.json`.
2. **Transform (Silver):** Flatten and rename fields, normalize weather attributes, convert Unix timestamps to `Asia/Ho_Chi_Minh` time, and save Parquet files to `data/silver/{city}_{run_id}.parquet`.
3. **Load (Upsert):** Concatenate all city DataFrames and perform an idempotent upsert (`ON CONFLICT (city_id, datetime) DO UPDATE`) via a staging table into the `weather_data` table in PostgreSQL (`weather_dwh`).
4. **Orchestrate:** The Airflow DAG `weather_pipeline` runs hourly (`0 */1 * * *`) using `CeleryExecutor` and TaskFlow API (`@dag`, `@task`).

The project provides pipeline data for querying and further analysis; it does not include a BI dashboard.

## Technology

| Technology | Purpose |
| --- | --- |
| OpenWeather API | Current weather source |
| Python, Pandas, PyArrow | ETL logic, Parquet storage, and transformation |
| Apache Airflow | Scheduling, Dynamic Task Mapping, and monitoring |
| Docker Compose | Local service orchestration |
| PostgreSQL | Airflow metadata (`airflow`) and Data Warehouse (`weather_dwh`) |
| Redis | Airflow Celery task broker |
| Pytest | Unit testing with mocks and in-memory SQLite |

## Requirements

- Docker Desktop with Docker Compose
- An OpenWeather API key
- Git (to clone the repository)

Python 3.x and the packages in `requirements.txt` are needed only if running the ETL or unit tests directly on the host instead of through Docker.

## Run with Docker Compose

### 1. Clone the repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd weather-etl-project
```

### 2. Configure environment variables

Create `config/.env` from the example template:

```bash
cp config/.env.example config/.env
```

On Windows PowerShell:

```powershell
Copy-Item config\.env.example config\.env
```

Edit `config/.env` and replace the placeholder values (`API_KEY`, `POSTGRES_PASSWORD`, `DB_PASSWORD`, `REDIS_PASSWORD`, `AIRFLOW_FERNET_KEY`, `_AIRFLOW_WWW_USER_PASSWORD`):

```dotenv
API_KEY=your_openweather_api_key

POSTGRES_USER=airflow
POSTGRES_PASSWORD=airflow
POSTGRES_DB=airflow

DB_HOST=postgres
DB_PORT=5432
DB_NAME=weather_dwh
DB_USER=airflow
DB_PASSWORD=airflow

REDIS_PASSWORD=your_redis_password
AIRFLOW_UID=50000
AIRFLOW_FERNET_KEY=your_fernet_key
_AIRFLOW_WWW_USER_USERNAME=airflow
_AIRFLOW_WWW_USER_PASSWORD=airflow
```

`DB_HOST=postgres` resolves inside the Compose network. Keep `config/.env` private; it is excluded from Git.

### 3. Initialize and start the services

Run database migration and create the initial Airflow admin user (first time only):

```bash
docker compose --env-file config/.env up airflow-init
```

Start all services in the background:

```bash
docker compose --env-file config/.env up -d
```

Create the target `weather_dwh` database inside the PostgreSQL container (first time only):

```bash
docker compose --env-file config/.env exec postgres psql -U airflow -c "CREATE DATABASE weather_dwh;"
```

Check container status:

```bash
docker compose --env-file config/.env ps
```

The Compose file uses the official `apache/airflow:3.1.7` image and does not define a custom build, so `--build` is not required.

### 4. Open Airflow

Go to [http://localhost:8080](http://localhost:8080). Sign in with `_AIRFLOW_WWW_USER_USERNAME` and `_AIRFLOW_WWW_USER_PASSWORD` from `config/.env`.

In the Airflow UI, find `weather_pipeline`, enable it if paused, then trigger it manually or wait for its hourly schedule. Check the task logs to monitor each mapped city task and the final load step.

### 5. Query the result

PostgreSQL is available to other Compose services under hostname `postgres` on port `5432`. The Compose file does not publish the database port to the host. To query from the PostgreSQL container, run:

```bash
docker compose --env-file config/.env exec postgres psql -U airflow -d weather_dwh -c "SELECT city_id, city_name, datetime, temperature, humidity FROM weather_data ORDER BY datetime DESC;"
```

### Stop the services

```bash
docker compose --env-file config/.env down
```

To also remove the PostgreSQL database volume and its stored data:

```bash
docker compose --env-file config/.env down -v
```

## Run the pipeline directly (optional)

Install the Python dependencies from `requirements.txt`, ensure `config/.env` is configured, then run:

```bash
python main.py
```

The PostgreSQL host and port must be reachable from the host if running outside Docker. `DB_HOST=postgres` only resolves inside the Compose network; for a host-side run, publish port `5432:5432` in `docker-compose.yaml` and set `DB_HOST=localhost`.

## Run tests

Unit tests use mocked HTTP requests, temporary directories, and an in-memory SQLite database so they run without calling the OpenWeather API or touching PostgreSQL:

```bash
python -m pytest test -v
```

## Project structure

```text
.
├── config/                 # Airflow config, .env, and .env.example
├── dags/                   # Airflow DAG definition (Dynamic Task Mapping)
├── data/                   # Bronze (raw JSON) and Silver (Parquet) layers
├── docs/                   # Project documentation
├── notebooks/              # Analysis notebook
├── src/                    # Extract, transform, and load (upsert) modules
├── test/                   # Pytest unit tests for extract, transform, and load
├── docker-compose.yaml
├── main.py                 # Run the ETL directly
└── requirements.txt
```

## Lessons learned

- Building an end-to-end Extract, Transform, Load workflow with Bronze/Silver data layers.
- Requesting REST API data in parallel using Airflow Dynamic Task Mapping.
- Cleaning and reshaping nested JSON data with Pandas and Parquet.
- Implementing idempotent PostgreSQL upserts (`ON CONFLICT DO UPDATE`) to prevent duplicate records.
- Writing isolated unit tests with `pytest`, `monkeypatch`, and in-memory SQLite.
- Running Airflow (`CeleryExecutor`), PostgreSQL, and Redis with Docker Compose.

## Contact

**Nguyen Thien Vong** — Aspiring Data Engineer  
GitHub: [NguyenThienVong](https://github.com/NguyenThienVong)
