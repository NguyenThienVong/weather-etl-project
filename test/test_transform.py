
import json
import pandas as pd
import pytest

# Import module Transform cần kiểm thử
from src import transform_data


# ============================================================
# 1. FIXTURE: TẠO DỮ LIỆU GIẢ LẬP
# ============================================================

@pytest.fixture
def weather_payload():
    """
    Tạo dữ liệu JSON giả lập có cấu trúc giống OpenWeather API.
    Dùng chung cho nhiều test case.
    """

    return {
        "coord": {
            "lon": 106.7,
            "lat": 10.8
        },
        "weather": [
            {
                "id": 800,
                "main": "Clear",
                "description": "clear sky",
                "icon": "01d"
            }
        ],
        "base": "stations",
        "main": {
            "temp": 30.5,
            "feels_like": 33.0,
            "temp_min": 29.0,
            "temp_max": 32.0,
            "pressure": 1010,
            "humidity": 75,
            "sea_level": 1010,
            "grnd_level": 1008
        },
        "visibility": 10000,
        "wind": {
            "speed": 3.5,
            "deg": 180,
            "gust": 5.0
        },
        "clouds": {
            "all": 20
        },
        "dt": 1735689600,
        "sys": {
            "type": 1,
            "id": 1234,
            "country": "VN",
            "sunrise": 1735689600,
            "sunset": 1735689600
        },
        "timezone": 25200,
        "id": 1566083,
        "name": "Ho Chi Minh City",
        "cod": 200
    }


@pytest.fixture
def raw_weather_file(tmp_path, weather_payload):
    """
    Tạo file JSON tạm để kiểm thử create_dataframe().
    Không sử dụng file weather_data.json thật.
    """

    file_path = tmp_path / "weather_data.json"

    file_path.write_text(
        json.dumps(weather_payload),
        encoding="utf-8"
    )

    return file_path


# ============================================================
# 2. TEST CREATE_DATAFRAME()
# ============================================================

def test_create_dataframe_success(raw_weather_file):
    """
    Kiểm tra đọc JSON thành công và chuyển thành DataFrame.
    """

    # Arrange: Chuẩn bị dữ liệu đầu vào
    # raw_weather_file được tạo bởi fixture.

    # Act: Gọi hàm cần kiểm tra
    df = transform_data.create_dataframe(raw_weather_file)

    # Assert: Kiểm tra kết quả
    assert isinstance(df, pd.DataFrame)

    assert len(df) == 1

    assert df.loc[0, "main.temp"] == 30.5

    assert df.loc[0, "coord.lon"] == 106.7

    assert df.loc[0, "name"] == "Ho Chi Minh City"


def test_create_dataframe_file_not_found(tmp_path):
    """
    Kiểm tra trường hợp file JSON không tồn tại.
    Mong đợi hàm phát sinh FileNotFoundError.
    """

    # Arrange
    missing_file = tmp_path / "missing.json"

    # Act & Assert
    with pytest.raises(FileNotFoundError):
        transform_data.create_dataframe(missing_file)


# ============================================================
# 3. TEST NORMALIZE_WEATHER_COLUMNS()
# ============================================================

def test_normalize_weather_columns(weather_payload):
    """
    Kiểm tra tách dữ liệu từ cột weather thành các cột riêng.
    """

    # Arrange: Tạo DataFrame có cột weather
    df = pd.DataFrame({
        "weather": [weather_payload["weather"]]
    })

    # Act: Chuẩn hóa các trường weather
    result = transform_data.normalize_weather_columns(df)

    # Assert: Kiểm tra các cột được tạo ra
    assert "weather_id" in result.columns

    assert "weather_main" in result.columns

    assert "weather_description" in result.columns

    assert "weather_icon" in result.columns

    # Assert: Kiểm tra giá trị dữ liệu
    assert result.loc[0, "weather_id"] == 800

    assert result.loc[0, "weather_main"] == "Clear"

    assert result.loc[0, "weather_description"] == "clear sky"

    assert result.loc[0, "weather_icon"] == "01d"


# ============================================================
# 4. TEST DROP_COLUMNS()
# ============================================================

def test_drop_columns():
    """
    Kiểm tra các cột không cần thiết được xóa chính xác.
    """

    # Arrange: Chuẩn bị DataFrame
    df = pd.DataFrame({
        "weather": ["weather data"],
        "weather_icon": ["01d"],
        "sys.type": [1],
        "temperature": [30.5]
    })

    columns_to_drop = [
        "weather",
        "weather_icon",
        "sys.type"
    ]

    # Act: Xóa các cột
    result = transform_data.drop_columns(
        df,
        columns_to_drop
    )

    # Assert: Những cột cần xóa không còn tồn tại
    assert "weather" not in result.columns

    assert "weather_icon" not in result.columns

    assert "sys.type" not in result.columns

    # Assert: Cột cần giữ lại vẫn tồn tại
    assert "temperature" in result.columns

    assert result.loc[0, "temperature"] == 30.5


# ============================================================
# 5. TEST RENAME_COLUMNS()
# ============================================================

def test_rename_columns():
    """
    Kiểm tra đổi tên các cột dữ liệu.
    """

    # Arrange: Tạo DataFrame ban đầu
    df = pd.DataFrame({
        "main.temp": [30.5],
        "main.humidity": [75],
        "coord.lon": [106.7]
    })

    columns_mapping = {
        "main.temp": "temperature",
        "main.humidity": "humidity",
        "coord.lon": "longitude"
    }

    # Act: Đổi tên cột
    result = transform_data.rename_columns(
        df,
        columns_mapping
    )

    # Assert: Kiểm tra tên cột mới
    assert "temperature" in result.columns

    assert "humidity" in result.columns

    assert "longitude" in result.columns

    # Assert: Kiểm tra giá trị dữ liệu không bị thay đổi
    assert result.loc[0, "temperature"] == 30.5

    assert result.loc[0, "humidity"] == 75

    assert result.loc[0, "longitude"] == 106.7


# ============================================================
# 6. TEST NORMALIZE_DATETIME_COLUMNS()
# ============================================================

def test_normalize_datetime_columns():
    """
    Kiểm tra chuyển Unix timestamp sang datetime
    theo múi giờ Asia/Ho_Chi_Minh.
    """

    # Arrange: Tạo DataFrame chứa Unix timestamp
    df = pd.DataFrame({
        "datetime": [1735689600],
        "sunrise": [1735689600],
        "sunset": [1735689600]
    })

    columns_to_convert = [
        "datetime",
        "sunrise",
        "sunset"
    ]

    # Act: Chuyển đổi datetime
    result = transform_data.normalize_datetime_columns(
        df,
        columns_to_convert
    )

    # Assert: Kiểm tra giá trị datetime
    expected_datetime = pd.Timestamp(
        "2025-01-01 07:00:00",
        tz="Asia/Ho_Chi_Minh"
    )

    assert result.loc[0, "datetime"] == expected_datetime

    # Assert: Kiểm tra múi giờ
    for column in columns_to_convert:
        assert str(result[column].dt.tz) == "Asia/Ho_Chi_Minh"


def test_normalize_datetime_invalid_value():
    """
    Kiểm tra trường hợp Unix timestamp không hợp lệ.
    Mong đợi phát sinh lỗi chuyển đổi dữ liệu.
    """

    # Arrange: Dữ liệu timestamp sai
    df = pd.DataFrame({
        "datetime": ["invalid_timestamp"]
    })

    # Act & Assert
    with pytest.raises((ValueError, TypeError)):
        transform_data.normalize_datetime_columns(
            df,
            ["datetime"]
        )


# ============================================================
# 7. INTEGRATION TEST: DATA_TRANSFORMATIONS()
# ============================================================

def test_data_transformations_success(
    tmp_path,
    weather_payload,
    monkeypatch
):
    """
    Kiểm tra toàn bộ quy trình Transform:
    JSON -> DataFrame -> Normalize -> Drop -> Rename -> Datetime.
    """

    # Arrange: Tạo file JSON đầu vào
    file_path = tmp_path / "weather_data.json"

    file_path.write_text(
        json.dumps(weather_payload),
        encoding="utf-8"
    )

    # Thay đổi path_name để sử dụng file JSON tạm
    monkeypatch.setattr(
        transform_data,
        "path_name",
        file_path
    )

    # Act: Chạy toàn bộ quy trình Transform
    result = transform_data.data_transformations()

    # Assert: Kiểm tra kết quả trả về
    assert isinstance(result, pd.DataFrame)

    assert len(result) == 1

    # Kiểm tra các cột quan trọng
    assert "city_name" in result.columns

    assert "temperature" in result.columns

    assert "humidity" in result.columns

    assert "weather_id" in result.columns

    assert "weather_main" in result.columns

    assert "weather_description" in result.columns

    # Kiểm tra giá trị dữ liệu
    assert result.loc[0, "city_name"] == "Ho Chi Minh City"

    assert result.loc[0, "temperature"] == 30.5

    assert result.loc[0, "humidity"] == 75

    assert result.loc[0, "weather_id"] == 800

    assert result.loc[0, "weather_main"] == "Clear"

    # Kiểm tra datetime đã chuyển đổi đúng
    assert result.loc[0, "datetime"] == pd.Timestamp(
        "2025-01-01 07:00:00",
        tz="Asia/Ho_Chi_Minh"
    )

    # Kiểm tra các cột không cần thiết đã bị loại bỏ
    assert "weather" not in result.columns

    assert "weather_icon" not in result.columns

    assert "sys.type" not in result.columns
