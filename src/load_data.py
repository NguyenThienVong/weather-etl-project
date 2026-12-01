
from sqlalchemy import create_engine, text
import os
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

env_path = Path(__file__).resolve().parent.parent / 'config' / '.env'
load_dotenv(env_path)

user = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")
host = os.getenv("DB_HOST")
port = os.getenv("DB_PORT")
database = os.getenv("DB_NAME")


def get_engine():
    return create_engine(
        f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{database}"
    )


engine = get_engine()


def load_data(table_name: str, df: pd.DataFrame, db_engine=None):

    if db_engine is None:
        db_engine = engine

    if df.empty:
        logging.warning("No data to load")
        return

    # Create table if not exists
    df.head(0).to_sql(
        name=table_name,
        con=db_engine,
        if_exists="append",
        index=False
    )

    # Create unique index for weather table
    if table_name == "weather_data":

        with db_engine.begin() as conn:
            conn.execute(text(f"""
                CREATE UNIQUE INDEX IF NOT EXISTS
                idx_weather_data_city_dt
                ON "{table_name}" ("city_id", "datetime")
            """))

    # Insert data
    df.to_sql(
        name=table_name,
        con=db_engine,
        if_exists="append",
        index=False
    )

    logging.info(f"Loaded {len(df)} records into {table_name}")
