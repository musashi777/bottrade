from fastapi import FastAPI, Request
import hashlib
from sqlalchemy.dialects.postgresql import insert
from app.db import engine
from app.schema import trades
from app.market_data import fetch_ohlc
from app.structure import structure_validation

app = FastAPI(title="Quant Desk Secure API")

def generate_id(data):
    # Basé sur la logique de app/ingest.py
    raw = f"{data.get('date')}_{data.get('asset')}_{data.get('direction')}_{data.get('profit')}"
    return hashlib.sha256(raw.encode()).hexdigest()

def validate_all(data):
    # Validation basique des champs requis
    required = ["asset", "direction", "date", "profit"]
    for field in required:
        if field not in data:
            return "REJECT", f"missing_{field}"
    return "ACCEPT", None

def compute_score(data):
    # Score par défaut
    return data.get("score", 5.0)

def save_reject(reason, raw_data):
    print(f"REJECTED: {reason} | Data: {raw_data}")
    # Optionnel: on pourrait sauvegarder dans une table 'rejects'

@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()
    
    # 1. Validation de base
    status, reason = validate_all(data)
    if status == "REJECT":
        save_reject(reason, str(data))
        return {"status": "rejected", "reason": reason}

    # 2. Récupération des données marché MTF
    symbol = data.get("asset", "EURUSD")
    df_htf = fetch_ohlc(symbol=symbol, timeframe="H1", limit=100)
    df_ltf = fetch_ohlc(symbol=symbol, timeframe="M1", limit=100)

    # 3. Validation de structure SMC MTF
    valid, context = structure_validation(df_ltf, df_htf, data)
    if not valid:
        save_reject(context, str(data))
        return {"status": "rejected", "reason": context}

    # 4. Enrichissement et Sauvegarde
    score = compute_score(data)
    
    trade_record = {
        "trade_id": generate_id(data),
        "date": data.get("date"),
        "asset": data.get("asset"),
        "session": data.get("session", "N/A"),
        "direction": data.get("direction"),
        "score": float(score),
        "rr": float(data.get("rr", 0.0)),
        "result_r": float(data.get("result_r", 0.0)),
        "profit": float(data.get("profit", 0.0))
    }

    try:
        stmt = insert(trades).values(trade_record)
        stmt = stmt.on_conflict_do_nothing(index_elements=["trade_id"])
        
        with engine.begin() as conn:
            conn.execute(stmt)
        
        return {"status": "accepted", "context": context, "trade_id": trade_record["trade_id"]}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/health")
def health():
    return {"status": "ok"}
