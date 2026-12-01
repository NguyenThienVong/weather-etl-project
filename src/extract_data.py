import json
import logging
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent.parent / "config" / ".env"
load_dotenv(env_path)
API_KEY = os.getenv("API_KEY")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


def extract_weather_data(
    url: str,
    city: str = "Ho Chi Minh City,VN",
    output_path: str | Path = "data/weather_data.json",
) -> dict:
    """Fetch current weather data for a city and save raw JSON to output_path."""
    params = {
        "q": city,
        "units": "metric",
        "appid": API_KEY,
    }

    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

    except requests.exceptions.RequestException as e:
        logging.error(f"API request failed: {e}")
        raise

    except ValueError as e:
        logging.error(f"Invalid JSON response: {e}")
        raise

    if not data:
        raise ValueError("API returned empty weather data")

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    logging.info(f"Extracted weather data saved to {output_file}")

    return data
