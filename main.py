from src.extract_data import extract_weather_data
from src.load_data import load_data
from src.transform_data import data_transformations

import os
from pathlib import Path
from dotenv import load_dotenv

import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

env_path = Path(__file__).resolve().parent / 'config' / '.env'
load_dotenv(env_path)

API_KEY = os.getenv('API_KEY')

if not API_KEY:
    raise ValueError("API key not found in .env")
url = 'https://api.openweathermap.org/data/2.5/weather'

table_name = 'weather_data'

def pipeline():

    try:
        logging.info("=" * 60)
        logging.info("STARTING WEATHER ETL PIPELINE")
        logging.info("=" * 60)

        cities = [
            'Ho Chi Minh City,VN',
            'Hanoi,VN',
            'Da Nang,VN',
            'Binh Dinh,VN'
        ]

        dataframes = []

        for city in cities:

            city_slug = city.lower().replace(' ', '_').replace(',', '_')

            # 1. EXTRACT
            logging.info(f"STEP 1: EXTRACT - {city}")

            json_path = Path('data') / 'bronze' / f'{city_slug}.json'

            extract_weather_data(
                url,
                city=city,
                output_path=json_path
            )

            # 2. TRANSFORM
            logging.info(f"STEP 2: TRANSFORM - {city}")

            parquet_path = Path('data') / 'silver' / f'{city_slug}.parquet'

            data_transformations(
                input_path=json_path,
                output_path=parquet_path
            )

            # Read transformed data
            import pandas as pd

            df = pd.read_parquet(parquet_path)
            dataframes.append(df)

        # 3. LOAD
        logging.info("STEP 3: LOAD")

        full_df = pd.concat(dataframes, ignore_index=True)

        logging.info(f"Total transformed rows: {len(full_df)}")

        load_data(
            table_name,
            full_df
        )

        logging.info("=" * 60)
        logging.info("WEATHER ETL PIPELINE COMPLETED")
        logging.info("=" * 60)

    except Exception:
        logging.exception("WEATHER ETL PIPELINE FAILED")
        raise


if __name__ == "__main__":
    pipeline()

