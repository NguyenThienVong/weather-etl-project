
import pandas as pd
import pytest

from sqlalchemy import create_engine, text

from src import load_data


# ============================================================
# 1. FIXTURE: CREATE TEST DATABASE
# ============================================================

@pytest.fixture
def test_engine():
    """
    Create an in-memory SQLite database.

    Database này chỉ tồn tại trong quá trình test,
    không ảnh hưởng PostgreSQL thật.
    """

    engine = create_engine("sqlite:///:memory:")

    yield engine

    # Close database after testing
    engine.dispose()


# ============================================================
# 2. TEST LOAD DATA SUCCESS
# ============================================================

def test_load_data_success(test_engine):
    """
    Kiểm tra DataFrame có được insert vào database không.
    """

    # Arrange: Chuẩn bị dữ liệu đầu vào
    df = pd.DataFrame({
        "city_id": [1566083, 1581130],
        "city_name": [
            "Ho Chi Minh City",
            "Hanoi"
        ],
        "temperature": [30.5, 25.0],
        "humidity": [75, 80]
    })

    table_name = "weather_test"

    # Act: Gọi hàm Load
    load_data.load_data(
        table_name,
        df,
        db_engine=test_engine
    )

    # Assert: Đọc dữ liệu từ database
    result = pd.read_sql(
        text(f'SELECT * FROM "{table_name}"'),
        con=test_engine
    )

    # Kiểm tra số lượng record
    assert len(result) == 2

    # Kiểm tra dữ liệu thực tế
    assert result.loc[0, "city_id"] == 1566083

    assert result.loc[0, "city_name"] == "Ho Chi Minh City"

    assert result.loc[0, "temperature"] == 30.5

    assert result.loc[0, "humidity"] == 75


# ============================================================
# 3. TEST LOAD DATA APPEND
# ============================================================

def test_load_data_append(test_engine):
    """
    Kiểm tra chế độ append có thêm dữ liệu
    mà không ghi đè dữ liệu cũ hay không.
    """

    # Arrange: Batch dữ liệu thứ nhất
    df_first = pd.DataFrame({
        "city_name": ["Ho Chi Minh City"],
        "temperature": [30.5]
    })

    # Batch dữ liệu thứ hai
    df_second = pd.DataFrame({
        "city_name": ["Hanoi"],
        "temperature": [25.0]
    })

    table_name = "weather_append_test"

    # Act: Load batch thứ nhất
    load_data.load_data(
        table_name,
        df_first,
        db_engine=test_engine
    )

    # Load batch thứ hai
    load_data.load_data(
        table_name,
        df_second,
        db_engine=test_engine
    )

    # Assert: Đọc dữ liệu sau khi Load hai lần
    result = pd.read_sql(
        text(f'SELECT * FROM "{table_name}"'),
        con=test_engine
    )

    # Cả hai batch phải được lưu lại
    assert len(result) == 2

    assert result["city_name"].tolist() == [
        "Ho Chi Minh City",
        "Hanoi"
    ]

    assert result["temperature"].tolist() == [
        30.5,
        25.0
    ]


# ============================================================
# 4. TEST DATA TYPE
# ============================================================

def test_load_data_preserves_values(test_engine):
    """
    Kiểm tra các giá trị số và chuỗi sau khi Load.
    """

    # Arrange
    df = pd.DataFrame({
        "temperature": [30.5],
        "humidity": [75],
        "city_name": ["Ho Chi Minh City"]
    })

    table_name = "weather_type_test"

    # Act
    load_data.load_data(
        table_name,
        df,
        db_engine=test_engine
    )

    result = pd.read_sql(
        text(f'SELECT * FROM "{table_name}"'),
        con=test_engine
    )

    # Assert: Kiểm tra giá trị sau khi lưu
    assert result.loc[0, "temperature"] == 30.5

    assert result.loc[0, "humidity"] == 75

    assert result.loc[0, "city_name"] == "Ho Chi Minh City"

    # Kiểm tra kiểu dữ liệu trong DataFrame đọc lại
    assert pd.api.types.is_numeric_dtype(result["temperature"])

    assert pd.api.types.is_numeric_dtype(result["humidity"])

    assert pd.api.types.is_string_dtype(result["city_name"])
