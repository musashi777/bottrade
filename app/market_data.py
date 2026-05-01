import yfinance as yf
import pandas as pd
import os

def fetch_ohlc(symbol="EURUSD", timeframe="M1", limit=100):
    # Mapping des timeframes pour yfinance
    tf_map = {
        "M1": "1m",
        "M5": "5m",
        "M15": "15m",
        "H1": "1h",
        "D1": "1d"
    }
    interval = tf_map.get(timeframe, "1m")

    # Ajustement des tickers pour Yahoo Finance
    yf_symbol = symbol
    if symbol == "BTCUSD":
        yf_symbol = "BTC-USD"
    elif symbol == "XAUUSD":
        yf_symbol = "GC=F" # Gold Futures
    elif len(symbol) == 6 and not any(c in symbol for c in ["-", "=", "."]):
        yf_symbol = f"{symbol}=X"

    try:
        # Téléchargement via yfinance
        period = "1d" if timeframe in ["M1", "M5", "M15"] else "1mo"

        df = yf.download(
            tickers=yf_symbol,
            interval=interval,
            period=period,
            progress=False,
            auto_adjust=True
        )

        if df.empty:
            print(f"Aucune donnée trouvée pour {yf_symbol}")
            return pd.DataFrame()

        # Nettoyage des colonnes (yfinance 0.2+ peut retourner un MultiIndex)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.reset_index()
        df.columns = [str(col).lower() for col in df.columns]

        # Renommage de la colonne temporelle
        if 'datetime' in df.columns:
            df = df.rename(columns={'datetime': 'date'})
        elif 'index' in df.columns:
            df = df.rename(columns={'index': 'date'})

        # Sélection et nettoyage final
        required = ['date', 'open', 'high', 'low', 'close']
        df = df[required].tail(limit)

        return df
    except Exception as e:
        print(f"Erreur yfinance ({yf_symbol}, {timeframe}) : {e}")
        return pd.DataFrame()
