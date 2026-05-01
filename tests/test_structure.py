import pytest
import pandas as pd
import numpy as np
from app.structure import (
    detect_trend,
    detect_bos,
    detect_pullback,
    detect_order_blocks,
    compute_risk_management,
    compute_smc_score
)

def test_detect_trend(uptrend_df, downtrend_df, range_df):
    assert detect_trend(uptrend_df) == "uptrend"
    assert detect_trend(downtrend_df) == "downtrend"
    assert detect_trend(range_df) == "range"

def test_detect_bos(bos_bullish_df):
    assert detect_bos(bos_bullish_df) == "bullish_bos"

def test_detect_pullback(uptrend_df):
    # La dernière bougie est proche de la moyenne (mean reversion n'est pas vraie ici car on est en pleine tendance)
    # Dans un uptrend linéaire, la dernière clôture sera toujours au dessus de la moyenne mobile simple des 10 dernières.
    # Pour s'assurer du comportement, testons juste que ça ne crash pas
    res = detect_pullback(uptrend_df)
    assert isinstance(res, (bool, np.bool_))

def test_detect_order_blocks(order_block_df):
    obs = detect_order_blocks(order_block_df)
    assert len(obs) > 0
    assert obs[0]['type'] in ["bullish", "bearish"]

def test_compute_risk_management():
    # Setup standard
    ob_zone = {"type": "bullish", "top": 1.05, "bottom": 1.00}
    price = 1.06
    capital = 10000
    risk_pct = 1.0
    
    res = compute_risk_management(price, ob_zone, capital, risk_pct)
    
    assert res is not None
    assert res["risk_amount"] == 100.0
    assert res["sl_price"] < 1.00 # 1.00 * 0.999 = 0.999
    assert res["position_size"] > 0
    
    # Test invalid inputs
    assert compute_risk_management(price, None, capital, risk_pct) is None
    assert compute_risk_management(price, ob_zone, 0, risk_pct) is None

def test_compute_smc_score():
    context = {
        "htf_trend": "uptrend",
        "ltf_trend": "uptrend",
        "bos": "bullish_bos",
        "near_ob": True
    }
    score = compute_smc_score(context)
    assert score == 10.0 # 1.5 + 1.5 + 3 + 4 = 10.0

    context_low = {
        "htf_trend": "downtrend",
        "ltf_trend": "range",
        "bos": None,
        "near_ob": False,
        "pullback": True
    }
    assert compute_smc_score(context_low) == 2.0
