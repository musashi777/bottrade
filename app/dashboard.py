import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from app.db import engine
from app.metrics import compute_metrics
from app.market_data import fetch_ohlc
from app.structure import structure_validation, detect_order_blocks, compute_risk_management
from sqlalchemy.dialects.postgresql import insert
from app.schema import trades
import hashlib

# Configuration de la page
st.set_page_config(page_title="Quant Desk Secure", layout="wide", initial_sidebar_state="expanded")

# --- STYLE CSS PERSONNALISÉ ---
st.markdown("""
    <style>
    .main { background-color: #0e1117; color: #ffffff; }
    .stMetric { background-color: #161b22; padding: 15px; border-radius: 10px; border: 1px solid #30363d; }
    [data-testid="stSidebar"] { background-color: #0d1117; border-right: 1px solid #30363d; }
    .stTabs [data-baseweb="tab-list"] { gap: 20px; }
    .stTabs [data-baseweb="tab"] { height: 50px; font-weight: bold; border-radius: 5px; }
    .risk-panel { background-color: #1e2327; padding: 20px; border-radius: 10px; border: 1px solid #ff4b4b; }
    </style>
    """, unsafe_allow_html=True)

def generate_id(data):
    raw = f"{data.get('date')}_{data.get('asset')}_{data.get('direction')}_{data.get('profit')}"
    return hashlib.sha256(raw.encode()).hexdigest()

def plot_market_structure(df, obs, risk_data=None):
    fig = go.Figure(data=[go.Candlestick(
        x=df['date'],
        open=df['open'], high=df['high'],
        low=df['low'], close=df['close'],
        name='Price'
    )])
    
    # Ajouter les Order Blocks
    for ob in obs:
        color = "rgba(0, 255, 0, 0.2)" if ob['type'] == "bullish" else "rgba(255, 0, 0, 0.2)"
        fig.add_shape(
            type="rect",
            x0=df['date'].iloc[0], x1=df['date'].iloc[-1],
            y0=ob['bottom'], y1=ob['top'],
            fillcolor=color,
            line=dict(width=0),
            layer="below"
        )
    
    # Ajouter les lignes de Risk Management si présentes
    if risk_data:
        # Stop Loss
        fig.add_hline(y=risk_data['sl_price'], line_dash="dash", line_color="red", annotation_text="Stop Loss")
        # Take Profit
        fig.add_hline(y=risk_data['tp_price'], line_dash="dash", line_color="green", annotation_text="Take Profit")

    fig.update_layout(
        template="plotly_dark",
        xaxis_rangeslider_visible=False,
        height=500,
        margin=dict(l=10, r=10, t=40, b=10)
    )
    return fig

from fpdf import FPDF
import io
from sqlalchemy import text as sql_text

def normalize_asset(symbol):
    """Unifie BTC-USD, BTC/USDT, BTCUSD en BTC/USD."""
    clean = symbol.replace("-", "").replace("/", "").replace("=X", "")
    if clean.startswith("BTC"): return "BTC/USD"
    if clean.startswith("ETH"): return "ETH/USD"
    if clean.startswith("SOL"): return "SOL/USD"
    return symbol.upper()

def create_pdf_report(df):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(190, 10, "Rapport de Trading - Quant Desk Secure", ln=True, align="C")
    pdf.ln(10)
    
    # Header du tableau
    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(200, 220, 255)
    pdf.cell(40, 10, "Date", border=1, fill=True)
    pdf.cell(30, 10, "Actif", border=1, fill=True)
    pdf.cell(30, 10, "Direction", border=1, fill=True)
    pdf.cell(30, 10, "Score", border=1, fill=True)
    pdf.cell(30, 10, "Profit", border=1, fill=True)
    pdf.cell(30, 10, "R:R", border=1, fill=True)
    pdf.ln()
    
    # Données
    pdf.set_font("Arial", "", 9)
    for _, row in df.iterrows():
        pdf.cell(40, 10, str(row['date'])[:16], border=1)
        pdf.cell(30, 10, normalize_asset(str(row['asset'])), border=1)
        pdf.cell(30, 10, str(row['direction']), border=1)
        pdf.cell(30, 10, str(row['score']), border=1)
        pdf.cell(30, 10, f"{row['profit']:.2f}", border=1)
        pdf.cell(30, 10, str(row['rr']), border=1)
        pdf.ln()
        
    return bytes(pdf.output())

# --- HEADER ---
st.title("🛡️ Quant Desk Secure")
st.caption("Système de Recherche et d'Analyse SMC Institutionnel")

# --- NAVIGATION PAR ONGLETS ---
tab_desk, tab_analytics, tab_history = st.tabs(["🚀 Live Desk", "📊 Analytics", "📋 Journal"])

with tab_desk:
    # (Garder la logique Live Desk intacte)
    col_input, col_chart = st.columns([1, 3])
    with col_input:
        st.subheader("1. Recherche")
        symbol = st.text_input("Symbole", "BTC-USD")
        direction = st.selectbox("Direction", ["long", "short"])
        st.subheader("2. Paramètres de Risque")
        capital = st.number_input("Capital (€)", value=1000.0, step=100.0)
        risk_pct = st.slider("Risque par trade (%)", 0.1, 5.0, 1.0)
        rr_target = st.number_input("Objectif R:R", value=3.0, step=0.5)
        
        if st.button("Lancer l'Analyse & Calcul", use_container_width=True):
            with st.spinner("Analyse en cours..."):
                df_htf = fetch_ohlc(symbol=symbol, timeframe="H1", limit=100)
                df_ltf = fetch_ohlc(symbol=symbol, timeframe="M5", limit=100)
                if not df_ltf.empty:
                    valid, context = structure_validation(df_ltf, df_htf, {"direction": direction})
                    obs = detect_order_blocks(df_ltf)
                    risk_info = None
                    if obs:
                        current_price = df_ltf['close'].iloc[-1]
                        target_ob = next((ob for ob in obs if ob['type'] == ("bullish" if direction == "long" else "bearish")), None)
                        if target_ob:
                            risk_info = compute_risk_management(current_price, target_ob, capital, risk_pct, rr_target)
                    st.session_state['last_analysis'] = {"symbol": symbol, "df": df_ltf, "obs": obs, "valid": valid, "context": context, "direction": direction, "risk": risk_info, "capital": capital}

    if 'last_analysis' in st.session_state:
        ans = st.session_state['last_analysis']
        with col_chart:
            fig = plot_market_structure(ans['df'], ans['obs'], ans['risk'])
            st.plotly_chart(fig, use_container_width=True)
            r_col1, r_col2, r_col3 = st.columns(3)
            r_col1.metric("Score Probabilité", f"{ans['context']['probability_score']}/10")
            if ans['risk']:
                r_col2.metric("Taille Position", f"{ans['risk']['position_size']}")
                r_col3.metric("Risque Réel (€)", f"{ans['risk']['risk_amount']}€")
                if st.button("Confirmer et Log ce Trade", use_container_width=True):
                    new_trade = {"trade_id": generate_id({"date": pd.Timestamp.now(), "asset": normalize_asset(ans['symbol']), "direction": ans['direction'], "profit": 0.0}), "date": str(pd.Timestamp.now()), "asset": normalize_asset(ans['symbol']), "session": "MANUAL_RISK", "direction": ans['direction'], "score": ans['context']['probability_score'], "rr": rr_target, "result_r": 0.0, "profit": 0.0}
                    with engine.begin() as conn: conn.execute(insert(trades).values(new_trade).on_conflict_do_nothing())
                    st.toast("Trade enregistré !")

with tab_analytics:
    try:
        winrate, pf, expectancy = compute_metrics()
        a_col1, a_col2, a_col3 = st.columns(3)
        a_col1.metric("Winrate", f"{winrate:.2%}")
        a_col2.metric("Profit Factor", f"{pf:.2f}")
        a_col3.metric("Espérance (€)", f"{expectancy:.2f}€", help="Gain moyen attendu par trade")
        
        # Filtre de date pour corriger l'incohérence temporelle
        st.divider()
        st.subheader("Courbe d'Equity")
        df_perf = pd.read_sql("SELECT profit, date FROM trades ORDER BY date", engine)
        if not df_perf.empty:
            df_perf["date"] = pd.to_datetime(df_perf["date"])
            start_date = st.date_input("Du", value=df_perf["date"].min())
            end_date = st.date_input("Au", value=df_perf["date"].max())
            mask = (df_perf["date"] >= pd.Timestamp(start_date)) & (df_perf["date"] <= pd.Timestamp(end_date))
            filtered_df = df_perf.loc[mask].copy()
            filtered_df["equity"] = filtered_df["profit"].cumsum()
            st.line_chart(filtered_df, x="date", y="equity")
    except Exception as e: st.error(f"Erreur : {e}")

with tab_history:
    st.subheader("Gestion des Positions")
    df_history = pd.read_sql("SELECT * FROM trades ORDER BY date DESC", engine)
    
    if not df_history.empty:
        # Mise à jour des profits (Corriger les 0.00)
        with st.expander("📝 Clôturer un Trade / Modifier Profit"):
            trade_to_update = st.selectbox("Sélectionner le trade", df_history["trade_id"])
            new_profit = st.number_input("Nouveau Profit (€)", value=0.0)
            if st.button("Mettre à jour le profit"):
                with engine.begin() as conn:
                    conn.execute(sql_text("UPDATE trades SET profit = :p WHERE trade_id = :id"), {"p": new_profit, "id": trade_to_update})
                st.success("Profit mis à jour ! Rafraîchissez pour voir les stats.")
                st.rerun()

        pdf_bytes = create_pdf_report(df_history)
        st.download_button(label="📥 Exporter le Journal Audité (PDF)", data=pdf_bytes, file_name="trading_audit.pdf", mime="application/pdf", use_container_width=True)
        
        # Affichage avec normalisation visuelle
        df_history['asset'] = df_history['asset'].apply(normalize_asset)
        st.dataframe(df_history, use_container_width=True)
