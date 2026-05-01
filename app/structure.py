import pandas as pd

def detect_trend(df: pd.DataFrame):
    if df.empty or len(df) < 20:
        return "range"
    
    df['sma'] = df['close'].rolling(window=10).mean()
    last_sma = df['sma'].iloc[-1]
    prev_sma = df['sma'].iloc[-10]
    
    change_pct = (last_sma - prev_sma) / prev_sma * 100
    threshold = 0.005 
    
    if change_pct > threshold:
        return "uptrend"
    elif change_pct < -threshold:
        return "downtrend"
    return "range"

def detect_bos(df: pd.DataFrame):
    if df.empty or len(df) < 5:
        return None
    last_close = df["close"].iloc[-1]
    prev_high = df["high"].iloc[-5:-1].max()
    prev_low = df["low"].iloc[-5:-1].min()
    if last_close > prev_high:
        return "bullish_bos"
    elif last_close < prev_low:
        return "bearish_bos"
    return None

def detect_pullback(df: pd.DataFrame):
    if df.empty or len(df) < 10:
        return False
    last_close = df["close"].iloc[-1]
    mean_price = df["close"].rolling(10).mean().iloc[-1]
    range_total = df["high"].max() - df["low"].min()
    if range_total == 0: return True
    return abs(last_close - mean_price) < range_total * 0.2

def detect_order_blocks(df: pd.DataFrame):
    if df.empty or len(df) < 20:
        return []
    
    obs = []
    for i in range(len(df) - 5, 5, -1):
        body_size = abs(df['close'].iloc[i] - df['open'].iloc[i])
        avg_body = abs(df['close'] - df['open']).mean()
        
        if body_size > avg_body * 2: 
            direction = "bullish" if df['close'].iloc[i] > df['open'].iloc[i] else "bearish"
            ob_candle = df.iloc[i-1]
            obs.append({
                "type": direction,
                "top": ob_candle['high'],
                "bottom": ob_candle['low']
            })
            if len(obs) >= 2: break
    return obs

def compute_risk_management(price, ob_zone, capital, risk_pct, reward_ratio=3.0):
    if not ob_zone or capital <= 0:
        return None
        
    sl_price = ob_zone['bottom'] * 0.999 if ob_zone['type'] == "bullish" else ob_zone['top'] * 1.001
    risk_per_unit = abs(price - sl_price)
    if risk_per_unit == 0: return None
    
    total_risk_amount = capital * (risk_pct / 100)
    position_size = total_risk_amount / risk_per_unit
    tp_price = price + (price - sl_price) * reward_ratio if ob_zone['type'] == "bullish" else price - (sl_price - price) * reward_ratio

    return {
        "sl_price": round(sl_price, 5),
        "tp_price": round(tp_price, 5),
        "position_size": round(position_size, 6),
        "risk_amount": round(total_risk_amount, 2),
        "potential_gain": round(total_risk_amount * reward_ratio, 2)
    }

def detect_fvg(df: pd.DataFrame):
    """Détecte les déséquilibres de prix (Fair Value Gaps)."""
    if df.empty or len(df) < 5:
        return []
    
    fvgs = []
    for i in range(len(df) - 3, 1, -1):
        # FVG Haussier (Trou entre le haut de bougie 1 et le bas de bougie 3)
        if df['low'].iloc[i] > df['high'].iloc[i-2]:
            fvgs.append({
                "type": "bullish",
                "top": df['low'].iloc[i],
                "bottom": df['high'].iloc[i-2],
                "status": "gap"
            })
        # FVG Baissier (Trou entre le bas de bougie 1 et le haut de bougie 3)
        elif df['high'].iloc[i] < df['low'].iloc[i-2]:
            fvgs.append({
                "type": "bearish",
                "top": df['low'].iloc[i-2],
                "bottom": df['high'].iloc[i],
                "status": "gap"
            })
        if len(fvgs) >= 3: break
    return fvgs

def compute_smc_score(context):
    score = 0
    if "uptrend" in context.get("htf_trend", ""): score += 1.5
    if "uptrend" in context.get("ltf_trend", ""): score += 1.5
    if context.get("bos") == "bullish_bos": score += 2
    if context.get("near_ob"): score += 3
    if context.get("near_fvg"): score += 2 # Nouveau critère FVG
    return round(min(score, 10), 1)

def structure_validation(df_ltf, df_htf, signal):
    if df_ltf.empty or df_htf.empty:
        return False, "market_data_unavailable"
        
    direction = signal["direction"]
    htf_trend = detect_trend(df_htf)
    ltf_trend = detect_trend(df_ltf)
    bos = detect_bos(df_ltf)
    obs = detect_order_blocks(df_ltf)
    fvgs = detect_fvg(df_ltf)
    
    last_price = df_ltf['close'].iloc[-1]
    
    # Check Proximité OB
    near_ob = any(o['type'] == ("bullish" if direction == "long" else "bearish") and (o['bottom']*0.999 <= last_price <= o['top']*1.001) for o in obs)
    
    # Check Proximité FVG (Le prix "aspire" vers le gap)
    near_fvg = any(f['type'] == ("bullish" if direction == "long" else "bearish") and (f['bottom']*0.999 <= last_price <= f['top']*1.001) for f in fvgs)

    context = {
        "htf_trend": str(htf_trend),
        "ltf_trend": str(ltf_trend),
        "bos": str(bos) if bos else None,
        "near_ob": bool(near_ob),
        "near_fvg": bool(near_fvg),
        "active_zones": int(len(obs) + len(fvgs))
    }
    
    score = compute_smc_score(context)
    context["probability_score"] = float(score)
    is_valid = bool(score >= 5.0)
    return is_valid, context
