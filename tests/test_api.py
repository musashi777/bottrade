import pytest
from fastapi.testclient import TestClient
from app.api import app, generate_id, validate_all
import pandas as pd
from unittest.mock import patch

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_generate_id():
    data1 = {"date": "2023-01-01", "asset": "EURUSD", "direction": "long", "profit": 100}
    data2 = {"date": "2023-01-01", "asset": "EURUSD", "direction": "long", "profit": 100}
    data3 = {"date": "2023-01-02", "asset": "EURUSD", "direction": "long", "profit": 100}
    
    assert generate_id(data1) == generate_id(data2)
    assert generate_id(data1) != generate_id(data3)

def test_validate_all():
    valid_data = {"asset": "EURUSD", "direction": "long", "date": "2023-01-01", "profit": 100}
    status, reason = validate_all(valid_data)
    assert status == "ACCEPT"
    assert reason is None

    invalid_data = {"asset": "EURUSD", "date": "2023-01-01"}
    status, reason = validate_all(invalid_data)
    assert status == "REJECT"
    assert "missing_direction" in reason

@patch('app.api.fetch_ohlc')
@patch('app.api.engine')
def test_webhook_valid(mock_engine, mock_fetch_ohlc, uptrend_df):
    # Mock yfinance response
    mock_fetch_ohlc.return_value = uptrend_df
    
    payload = {
        "asset": "EURUSD",
        "direction": "long",
        "date": "2023-01-01",
        "profit": 150,
        "score": 8.0,
        "rr": 3.0,
        "result_r": 3.0
    }
    
    # We mock engine.begin to avoid writing to real DB during unit tests
    # Actually, structure_validation needs real data for SMC logic, 
    # but the mock returns uptrend_df for both HTF and LTF.
    # uptrend_df + 'long' gives score 1.5 + 1.5 = 3.0. 
    # Wait, if score < 5.0, it will reject. Let's mock structure_validation instead to guarantee accept.

    with patch('app.api.structure_validation') as mock_validation:
        mock_validation.return_value = (True, {"probability_score": 8.0})
        
        response = client.post("/webhook", json=payload)
        
        assert response.status_code == 200
        assert response.json()["status"] == "accepted"
        assert "trade_id" in response.json()

def test_webhook_invalid_payload():
    payload = {"asset": "EURUSD"} # Missing fields
    response = client.post("/webhook", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "rejected"
