import pytest
import pandas as pd
import numpy as np

@pytest.fixture
def uptrend_df():
    # Génère une tendance haussière claire (SMA va monter)
    dates = pd.date_range("2023-01-01", periods=20, freq="1min")
    close_prices = np.linspace(1.0, 1.1, 20)
    
    df = pd.DataFrame({
        "date": dates,
        "open": close_prices - 0.001,
        "high": close_prices + 0.002,
        "low": close_prices - 0.002,
        "close": close_prices
    })
    return df

@pytest.fixture
def downtrend_df():
    # Génère une tendance baissière claire
    dates = pd.date_range("2023-01-01", periods=20, freq="1min")
    close_prices = np.linspace(1.1, 1.0, 20)
    
    df = pd.DataFrame({
        "date": dates,
        "open": close_prices + 0.001,
        "high": close_prices + 0.002,
        "low": close_prices - 0.002,
        "close": close_prices
    })
    return df

@pytest.fixture
def range_df():
    # Génère un range plat
    dates = pd.date_range("2023-01-01", periods=20, freq="1min")
    close_prices = np.full(20, 1.05)
    
    df = pd.DataFrame({
        "date": dates,
        "open": close_prices,
        "high": close_prices + 0.001,
        "low": close_prices - 0.001,
        "close": close_prices
    })
    return df

@pytest.fixture
def bos_bullish_df():
    # Crée un Break of Structure haussier
    # Les 4 dernières bougies ont un max bas, et la dernière clôture au dessus
    dates = pd.date_range("2023-01-01", periods=10, freq="1min")
    closes = [1.0] * 5 + [1.02, 1.01, 1.03, 1.02, 1.05]
    highs =  [1.01] * 5 + [1.03, 1.02, 1.04, 1.03, 1.06]
    lows =   [0.99] * 5 + [1.01, 1.00, 1.02, 1.01, 1.04]
    
    df = pd.DataFrame({
        "date": dates,
        "open": closes, # Simplifié
        "high": highs,
        "low": lows,
        "close": closes
    })
    return df

@pytest.fixture
def order_block_df():
    # Crée un order block évident
    # Une petite bougie baissière suivie d'une énorme bougie haussière
    dates = pd.date_range("2023-01-01", periods=20, freq="1min")
    opens = [1.0] * 20
    closes = [1.0] * 20
    highs = [1.01] * 20
    lows = [0.99] * 20
    
    # Injection de l'order block (bougie 10 est l'OB baissier, bougie 11 est l'engulfing haussière)
    opens[10], closes[10] = 1.01, 1.00 # Baissière
    highs[10], lows[10] = 1.015, 0.995
    
    opens[11], closes[11] = 1.00, 1.05 # Énorme impulsion haussière
    highs[11], lows[11] = 1.055, 0.995
    
    df = pd.DataFrame({
        "date": dates,
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes
    })
    return df
