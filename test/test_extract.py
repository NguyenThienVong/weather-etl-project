
import json
from unittest.mock import Mock
import pytest
import requests

import src.extract_data as extract_data


def test_extract_weather_data_success(monkeypatch, tmp_path):

    # 1. Giả lập dữ liệu API trả về
    fake_data = {
        "name": "Ho Chi Minh City",
        "main": {
            "temp": 30.5,
            "humidity": 75
        },
        "weather": [
            {"description": "clear sky"}
        ]
    }

    # 2. Giả lập response từ API
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = fake_data

    # 3. Thay requests.get bằng Mock
    mock_get = Mock(return_value=mock_response)
    monkeypatch.setattr(
        extract_data.requests,
        "get",
        mock_get
    )

    output_file = tmp_path / "data" / "bronze" / "ho_chi_minh_city_vn.json"

    # 4. Gọi hàm Extract với city & output_path mới
    result = extract_data.extract_weather_data(
        "https://api.openweathermap.org/data/2.5/weather",
        city="Ho Chi Minh City,VN",
        output_path=output_file,
    )

    # 5. Kiểm tra kết quả và file JSON được tạo đúng chỗ
    assert result == fake_data
    assert output_file.exists()

    saved_data = json.loads(output_file.read_text(encoding="utf-8"))
    assert saved_data == fake_data

    mock_get.assert_called_once()
    _, kwargs = mock_get.call_args
    assert kwargs["params"]["q"] == "Ho Chi Minh City,VN"
    assert kwargs["timeout"] == 30


def test_extract_weather_data_request_error(monkeypatch, tmp_path):
    mock_get = Mock(side_effect=requests.exceptions.Timeout("Request timed out"))
    monkeypatch.setattr(extract_data.requests, "get", mock_get)

    with pytest.raises(requests.exceptions.Timeout):
        extract_data.extract_weather_data(
            "https://api.openweathermap.org/data/2.5/weather",
            city="Hanoi,VN",
            output_path=tmp_path / "hanoi.json",
        )


def test_extract_weather_data_empty_payload(monkeypatch, tmp_path):
    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {}

    monkeypatch.setattr(extract_data.requests, "get", Mock(return_value=mock_response))

    with pytest.raises(ValueError, match="empty"):
        extract_data.extract_weather_data(
            "https://api.openweathermap.org/data/2.5/weather",
            city="Da Nang,VN",
            output_path=tmp_path / "danang.json",
        )
