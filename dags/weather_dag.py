
from datetime import datetime, timedelta
from airflow.decorators import dag, task
from airflow.operators.python import get_current_context
from pathlib import Path
import sys
import re
import logging

sys.path.insert(0, '/opt/airflow/src')

from extract_data import extract_weather_data
from load_data import load_data
from transform_data import data_transformations


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

url = 'https://api.openweathermap.org/data/2.5/weather'

# Danh sách thành phố cần lấy dữ liệu
CITIES = [
            'Ho Chi Minh City,VN',
            'Hanoi,VN',
            'Da Nang,VN',
            'Binh Dinh,VN'
        ]

DATA_DIR = Path('/opt/airflow/data')


def create_slug(value: str) -> str:
    """Convert city name or run_id to a safe filename."""
    return re.sub(
        r'[^a-z0-9]+',
        '_',
        value.lower()
    ).strip('_')


@dag(
    dag_id='weather_pipeline',
    default_args={
        'owner': 'airflow',
        'depends_on_past': False,
        'retries': 2,
        'retry_delay': timedelta(minutes=5)
    },
    description='Weather ETL Pipeline - Multiple Cities',
    schedule='0 */1 * * *',
    start_date=datetime(2026, 2, 7),
    catchup=False,
    tags=['weather', 'etl', 'dynamic-mapping']
)
def weather_pipeline():

    # 1. EXTRACT
    @task
    def extract(city: str):
        context = get_current_context()
        run_id = create_slug(context['run_id'])
        city_slug = create_slug(city)

        output_path = (
            DATA_DIR
            / 'bronze'
            / f'{city_slug}_{run_id}.json'
        )

        extract_weather_data(
            url,
            city=city,
            output_path=output_path
        )

        logging.info(f'Extract completed: {output_path}')

        return str(output_path)

    # 2. TRANSFORM
    @task
    def transform(json_path: str):
        json_file = Path(json_path)

        parquet_path = (
            DATA_DIR
            / 'silver'
            / f'{json_file.stem}.parquet'
        )

        data_transformations(
            input_path=json_file,
            output_path=parquet_path
        )

        logging.info(f'Transform completed: {parquet_path}')

        return str(parquet_path)

    # 3. LOAD
    @task
    def load(parquet_paths: list):
        import pandas as pd

        logging.info(
            f'Loading {len(parquet_paths)} Parquet files'
        )

        dataframes = [
            pd.read_parquet(path)
            for path in parquet_paths
        ]

        full_df = pd.concat(
            dataframes,
            ignore_index=True
        )

        logging.info(
            f'Total rows to load: {len(full_df)}'
        )

        load_data('weather_data', full_df)

        logging.info('Load completed successfully')

    # Dynamic Task Mapping
    raw_files = extract.expand(city=CITIES)

    parquet_files = transform.expand(
        json_path=raw_files
    )

    load(parquet_files)


weather_pipeline()
