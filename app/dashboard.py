import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from fpdf import FPDF
from app.db import engine
from app.metrics import compute_metrics
from app.market_data import fetch_ohlc
from app.structure import structure_validation, detect_order_blocks, detect_fvg, compute_risk_management
from sqlalchemy.dialects.postgresql import insert
from app.schema import trades
from sqlalchemy import text as sql_text
import hashlib

def create_pdf_report(df):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(190, 10, "Rapport de Trading PRO - Quant Desk Secure", ln=True, align="C")
    pdf.ln(10)
    pdf.set_font("Arial", "B", 10)
    pdf.set_fill_color(200, 220, 255)
    cols = ["Date", "Asset", "Dir", "Score", "Profit"]
    for col in cols: pdf.cell(38, 10, col, border=1, fill=True)
    pdf.ln()
    pdf.set_font("Arial", "", 9)
    for _, row in df.iterrows():
        pdf.cell(38, 10, str(row['date'])[:16], border=1)
        pdf.cell(38, 10, str(row['asset']), border=1)
        pdf.cell(38, 10, str(row['direction']), border=1)
        pdf.cell(38, 10, str(row['score']), border=1)
        pdf.cell(38, 10, f"{row['profit']:.2f}", border=1)
        pdf.ln()
    return bytes(pdf.output())

# --- APP CONFIG ---
st.set_page_config(page_title="QUANT DESK PRO", layout="wide", initial_sidebar_state="collapsed")

# --- CSS PRO ---
st.markdown("""
    <style>
    .main { background: #0e1117; color: #e0e6ed; }
    .stMetric { background: rgba(255,255,255,0.02); border: 1px solid #30363d; border-radius: 12px; }
    @media (max-width: 768px) { [data-testid="stMetricValue"] { font-size: 1.1rem !important; } }
    </style>
""", unsafe_allow_html=True)

# --- COMPONENTS ---
def normalize_asset(symbol):
    clean = symbol.replace("-", "").replace("/", "").replace("=X", "").upper()
    if clean.startswith("BTC"): return "BTC/USD"
    if clean.startswith("ETH"): return "ETH/USD"
    if clean.startswith("EURUSD"): return "EUR/USD"
    if clean.startswith("GC"): return "GOLD"
    return clean

def plot_pro_chart(df, obs, fvgs, risk=None):
    fig = go.Figure(data=[go.Candlestick(x=df['date'], open=df['open'], high=df['high'], low=df['low'], close=df['close'], name='Price')])
    
    # Order Blocks (Vert/Rouge)
    for ob in obs:
        color = "rgba(0, 255, 136, 0.15)" if ob['type'] == "bullish" else "rgba(255, 75, 75, 0.15)"
        fig.add_shape(type="rect", x0=df['date'].iloc[0], x1=df['date'].iloc[-1], y0=ob['bottom'], y1=ob['top'], fillcolor=color, line=dict(width=0), layer="below")
        
    # Fair Value Gaps (Jaune)
    for fvg in fvgs:
        fig.add_shape(type="rect", x0=df['date'].iloc[0], x1=df['date'].iloc[-1], y0=fvg['bottom'], y1=fvg['top'], fillcolor="rgba(255, 200, 0, 0.1)", line=dict(width=0), layer="below")

    if risk:
        fig.add_hline(y=risk['sl_price'], line_dash="dash", line_color="red")
        fig.add_hline(y=risk['tp_price'], line_dash="dash", line_color="green")

    fig.update_layout(template="plotly_dark", xaxis_rangeslider_visible=False, height=500, margin=dict(l=0,r=0,t=10,b=0))
    return fig

def draw_gauge(score):
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = score,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': "SMC PROBABILITY", 'font': {'size': 18}},
        gauge = {
            'axis': {'range': [0, 10], 'tickwidth': 1, 'tickcolor': "white"},
            'bar': {'color': "#3b82f6"},
            'bgcolor': "rgba(0,0,0,0)",
            'borderwidth': 2,
            'bordercolor': "#30363d",
            'steps': [
                {'range': [0, 4], 'color': 'rgba(255, 75, 75, 0.3)'},
                {'range': [4, 7], 'color': 'rgba(255, 200, 0, 0.3)'},
                {'range': [7, 10], 'color': 'rgba(0, 255, 136, 0.3)'}],
        }
    ))
    fig.update_layout(height=250, margin=dict(l=20,r=20,t=50,b=20), paper_bgcolor='rgba(0,0,0,0)')
    return fig

# --- APP ---
st.title("⚡ QUANT DESK PRO")
tabs = st.tabs(["🚀 Command", "🔍 Scanner", "📊 Stats", "📜 Log"])

# Assets Favoris par Catégorie
ASSET_GROUPS = {
    "Crypto": ["BTC-USD", "ETH-USD", "SOL-USD"],
    "Forex": ["EURUSD=X", "GBPUSD=X", "USDJPY=X"],
    "Indices/Stocks": ["NQ=F", "GC=F", "NVDA", "AAPL"]
}

with tabs[0]:
    c1, c2 = st.columns([1, 2.5])
    with c1:
        with st.expander("⚙️ Setup", expanded=True):
            cat = st.selectbox("Market Category", list(ASSET_GROUPS.keys()))
            symbol = st.selectbox("Symbol", ASSET_GROUPS[cat])
            side = st.radio("Side", ["Long", "Short"], horizontal=True)
            risk_pct = st.slider("Risk %", 0.1, 5.0, 1.0)
            balance = st.number_input("Balance €", 1.0, 1000000.0, 100.0)
            run = st.button("RUN DEEP ANALYSIS", use_container_width=True)

    if run or 'last_a' in st.session_state:
        if run:
            with st.spinner("SMC Engines Activating..."):
                df_h, df_l = fetch_ohlc(symbol, "H1", 100), fetch_ohlc(symbol, "M5", 100)
                if not df_l.empty:
                    v, ctx = structure_validation(df_l, df_h, {"direction": side.lower()})
                    st.session_state['last_a'] = {"s": symbol, "df": df_l, "ctx": ctx, "side": side, "b": balance, "r": risk_pct}

        if 'last_a' in st.session_state:
            a = st.session_state['last_a']
            obs, fvgs = detect_order_blocks(a['df']), detect_fvg(a['df'])
            risk_info = None
            price = a['df']['close'].iloc[-1]
            target_ob = next((o for o in obs if o['type'] == ("bullish" if a['side'] == "Long" else "bearish")), None)
            if target_ob: risk_info = compute_risk_management(price, target_ob, a['b'], a['r'])
            
            with c2:
                st.plotly_chart(plot_pro_chart(a['df'], obs, fvgs, risk_info), use_container_width=True)
                g_col, s_col = st.columns([1, 1])
                g_col.plotly_chart(draw_gauge(a['ctx']['probability_score']), use_container_width=True)
                with s_col:
                    st.write("")
                    st.metric("Position Size", risk_info['position_size'] if risk_info else "Waiting Zone")
                    st.metric("Trend HTF", a['ctx']['htf_trend'].upper())
                    if risk_info and st.button("✅ CONFIRM & JOURNAL"):
                        t_id = hashlib.sha256(f"{pd.Timestamp.now()}_{a['s']}".encode()).hexdigest()
                        rec = {"trade_id": t_id, "date": str(pd.Timestamp.now()), "asset": normalize_asset(a['s']), "session": "PRO_DESK", "direction": a['side'], "score": a['ctx']['probability_score'], "rr": 3.0, "result_r": 0.0, "profit": 0.0}
                        with engine.begin() as conn: conn.execute(insert(trades).values(rec).on_conflict_do_nothing())
                        st.toast("Logged!")

with tabs[1]:
    if st.button("AUTO-SCAN FAVORITES"):
        all_assets = [item for sub in ASSET_GROUPS.values() for item in sub]
        results = []
        for sym in all_assets:
            dh, dl = fetch_ohlc(sym, "H1", 50), fetch_ohlc(sym, "M5", 50)
            if not dl.empty:
                _, c = structure_validation(dl, dh, {"direction": "long"})
                results.append({"Asset": normalize_asset(sym), "Score": c['probability_score'], "HTF": c['htf_trend'], "SMC Zones": c['active_zones']})
        st.dataframe(pd.DataFrame(results).sort_values("Score", ascending=False), use_container_width=True)

with tabs[2]:
    try:
        w, pf, exp = compute_metrics()
        pc1, pc2, pc3 = st.columns(3)
        pc1.metric("Winrate", f"{w:.2%}")
        pc2.metric("PF", f"{pf:.2f}")
        pc3.metric("Expectancy", f"{exp:.2f}€")
        
        st.divider()
        df_p = pd.read_sql("SELECT profit, date FROM trades ORDER BY date", engine)
        if not df_p.empty:
            df_p["date"] = pd.to_datetime(df_p["date"])
            st.subheader("📊 Equity Curve")
            d_col1, d_col2 = st.columns(2)
            start_date = d_col1.date_input("From", value=df_p["date"].min())
            end_date = d_col2.date_input("To", value=df_p["date"].max())
            mask = (df_p["date"] >= pd.Timestamp(start_date)) & (df_p["date"] <= pd.Timestamp(end_date))
            filtered_df = df_p.loc[mask].copy()
            filtered_df["equity"] = filtered_df["profit"].cumsum()
            st.area_chart(filtered_df, x="date", y="equity")
    except Exception as e: st.info(f"Stats: {e}")

with tabs[3]:
    st.subheader("📜 Trading Logs")
    df_h = pd.read_sql("SELECT * FROM trades ORDER BY date DESC", engine)
    if not df_h.empty:
        with st.expander("📝 Close/Update Trade"):
            t_to_up = st.selectbox("Select Trade", df_h["trade_id"])
            n_prof = st.number_input("Profit (€)", value=0.0)
            if st.button("SAVE RESULT", use_container_width=True):
                with engine.begin() as conn:
                    conn.execute(sql_text("UPDATE trades SET profit = :p WHERE trade_id = :id"), {"p": n_prof, "id": t_to_up})
                st.success("Updated!")
                st.rerun()

        pdf_bytes = create_pdf_report(df_h)
        st.download_button(label="📥 DOWNLOAD PDF", data=pdf_bytes, file_name="trading_audit.pdf", mime="application/pdf", use_container_width=True)
        st.dataframe(df_h, use_container_width=True)
    else:
        st.info("No logs.")
