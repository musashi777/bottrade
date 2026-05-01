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

# --- HEADER ---
st.title("🛡️ Quant Desk Secure")
st.caption("Système de Recherche et d'Analyse SMC Institutionnel")

# --- NAVIGATION PAR ONGLETS ---
tab_desk, tab_analytics, tab_history = st.tabs(["🚀 Live Desk", "📊 Analytics", "📋 Journal"])

with tab_desk:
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
                    
                    # Calcul du Risk Management si on est près d'un OB
                    risk_info = None
                    if obs:
                        current_price = df_ltf['close'].iloc[-1]
                        # On prend l'OB le plus proche de la direction
                        target_ob = next((ob for ob in obs if ob['type'] == ("bullish" if direction == "long" else "bearish")), None)
                        if target_ob:
                            risk_info = compute_risk_management(current_price, target_ob, capital, risk_pct, rr_target)

                    st.session_state['last_analysis'] = {
                        "symbol": symbol, "df": df_ltf, "obs": obs,
                        "valid": valid, "context": context, "direction": direction,
                        "risk": risk_info, "capital": capital
                    }
                else:
                    st.error("Données introuvables.")

    if 'last_analysis' in st.session_state:
        ans = st.session_state['last_analysis']
        with col_chart:
            fig = plot_market_structure(ans['df'], ans['obs'], ans['risk'])
            st.plotly_chart(fig, use_container_width=True)
            
            # --- PANEL DE RÉSULTATS ---
            r_col1, r_col2, r_col3 = st.columns(3)
            r_col1.metric("Score Probabilité", f"{ans['context']['probability_score']}/10")
            
            if ans['risk']:
                r_col2.metric("Taille Position (Lots)", f"{ans['risk']['position_size']}", help="Quantité exacte à acheter/vendre")
                r_col3.metric("Risque Réel (€)", f"{ans['risk']['risk_amount']}€")
                
                st.markdown(f"""
                <div class='risk-panel'>
                <h4>📊 Plan d'Exécution Réel</h4>
                <ul>
                    <li><b>Entrée :</b> {ans['df']['close'].iloc[-1]:.2f}</li>
                    <li><b>Stop Loss :</b> {ans['risk']['sl_price']:.2f}</li>
                    <li><b>Take Profit :</b> {ans['risk']['tp_price']:.2f}</li>
                    <li><b>Profit Potentiel :</b> <span style='color: #00ff00;'>+{ans['risk']['potential_gain']}€</span></li>
                </ul>
                </div>
                """, unsafe_allow_html=True)
                
                if st.button("Confirmer et Log ce Trade", use_container_width=True):
                    new_trade = {
                        "trade_id": generate_id({"date": pd.Timestamp.now(), "asset": ans['symbol'], "direction": ans['direction'], "profit": 0.0}),
                        "date": str(pd.Timestamp.now()),
                        "asset": ans['symbol'],
                        "session": "MANUAL_RISK",
                        "direction": ans['direction'],
                        "score": ans['context']['probability_score'],
                        "rr": rr_target,
                        "result_r": 0.0,
                        "profit": 0.0 # Sera mis à jour manuellement plus tard
                    }
                    with engine.begin() as conn:
                        conn.execute(insert(trades).values(new_trade).on_conflict_do_nothing())
                    st.toast("Trade enregistré avec les paramètres de risque !")
            else:
                st.warning("⚠️ Aucun Order Block trouvé pour calculer le risque. Attendez un meilleur setup.")

with tab_analytics:
    # (Logique analytics inchangée, toujours fonctionnelle)
    try:
        winrate, pf = compute_metrics()
        a_col1, a_col2 = st.columns(2)
        a_col1.metric("Winrate", f"{winrate:.2%}")
        a_col2.metric("Profit Factor", f"{pf:.2f}")
        df_perf = pd.read_sql("SELECT profit, date FROM trades ORDER BY date", engine)
        if not df_perf.empty:
            df_perf["equity"] = df_perf["profit"].cumsum()
            st.line_chart(df_perf, x="date", y="equity")
    except Exception as e: st.error(f"Erreur : {e}")

from fpdf import FPDF
import io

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
        pdf.cell(30, 10, str(row['asset']), border=1)
        pdf.cell(30, 10, str(row['direction']), border=1)
        pdf.cell(30, 10, str(row['score']), border=1)
        pdf.cell(30, 10, f"{row['profit']:.2f}", border=1)
        pdf.cell(30, 10, str(row['rr']), border=1)
        pdf.ln()
        
    # Crucial : convertir bytearray en bytes pour Streamlit
    return bytes(pdf.output())

with tab_history:
    st.subheader("Historique des Signaux et Trades")
    df_history = pd.read_sql("SELECT * FROM trades ORDER BY date DESC", engine)
    
    if not df_history.empty:
        # Bouton d'export PDF
        pdf_bytes = create_pdf_report(df_history)
        st.download_button(
            label="📥 Exporter le Journal en PDF",
            data=pdf_bytes,
            file_name="trading_journal.pdf",
            mime="application/pdf",
            use_container_width=True
        )
        st.dataframe(df_history, use_container_width=True)
    else:
        st.info("Aucun trade à exporter.")
