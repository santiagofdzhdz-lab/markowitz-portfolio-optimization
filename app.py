"""App web: Simulador de portafolio Markowitz.

Correr local:   streamlit run app.py
Deploy:         Streamlit Community Cloud (ver DEPLOY.md)
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from optimizer import portfolio_path, run_monte_carlo

# ----------------------------------------------------------------------------
# Configuración
# ----------------------------------------------------------------------------
st.set_page_config(page_title="¿Cuánto tendrías hoy? · Simulador Markowitz", page_icon="📈", layout="centered")

PRESETS = {
    "S&P 500 (SPY)": "SPY",
    "Nasdaq 100 (QQQ)": "QQQ",
    "Oro (GLD)": "GLD",
    "Bonos Tesoro EE.UU. (IEF)": "IEF",
    "Bitcoin (BTC-USD)": "BTC-USD",
    "Apple (AAPL)": "AAPL",
    "Microsoft (MSFT)": "MSFT",
    "Amazon (AMZN)": "AMZN",
    "Google (GOOGL)": "GOOGL",
    "Nvidia (NVDA)": "NVDA",
    "Mercados emergentes (EEM)": "EEM",
    "Bienes raíces (VNQ)": "VNQ",
}

FREE_MAX_ASSETS = 3
FREE_SIMS = 2_000
PRO_MAX_ASSETS = 12
PRO_SIMS = 20_000


def secret(key: str, default=None):
    try:
        return st.secrets[key]
    except Exception:
        return default


CHECKOUT_URL = secret("CHECKOUT_URL", "")
CONTACT_URL = secret("CONTACT_URL", "")
ACCESS_CODES = {c.strip().upper() for c in str(secret("ACCESS_CODES", "")).split(",") if c.strip()}


@st.cache_data(ttl=60 * 60 * 12, show_spinner=False)
def load_prices(tickers: tuple[str, ...], start: dt.date, end: dt.date) -> pd.DataFrame:
    import yfinance as yf

    raw = yf.download(list(tickers), start=start, end=end + dt.timedelta(days=1), auto_adjust=True, progress=False)
    if raw.empty:
        return pd.DataFrame()
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]].rename(columns={"Close": tickers[0]})
    return close


# ----------------------------------------------------------------------------
# Acceso pro
# ----------------------------------------------------------------------------
if "pro" not in st.session_state:
    st.session_state.pro = False

with st.sidebar:
    st.subheader("🔓 Versión completa")
    if st.session_state.pro:
        st.success("Acceso completo activado")
    else:
        st.caption(
            f"Gratis: hasta {FREE_MAX_ASSETS} activos y {FREE_SIMS:,} simulaciones.\n\n"
            f"Completa: hasta {PRO_MAX_ASSETS} activos, {PRO_SIMS:,} simulaciones, "
            "desglose de pesos y descarga de resultados."
        )
        if CHECKOUT_URL:
            st.link_button("Obtener acceso", CHECKOUT_URL, width="stretch")
        code = st.text_input("¿Ya pagaste? Pon tu código", type="password")
        if code:
            if code.strip().upper() in ACCESS_CODES:
                st.session_state.pro = True
                st.rerun()
            else:
                st.error("Código no válido")

pro = st.session_state.pro
max_assets = PRO_MAX_ASSETS if pro else FREE_MAX_ASSETS
sims = PRO_SIMS if pro else FREE_SIMS

# ----------------------------------------------------------------------------
# Encabezado e inputs
# ----------------------------------------------------------------------------
st.title("📈 ¿Cuánto tendrías hoy?")
st.write(
    "Elige activos y un periodo. Simulamos miles de combinaciones (teoría de Markowitz) "
    "y te mostramos cuál habría tenido el mejor balance entre rendimiento y riesgo."
)

col1, col2 = st.columns(2)
with col1:
    amount = st.number_input("Monto invertido (USD)", min_value=100, max_value=10_000_000, value=10_000, step=500)
with col2:
    years = st.slider("¿Hace cuántos años?", min_value=1, max_value=15, value=5)

choices = st.multiselect(
    f"Activos (máx. {max_assets})",
    options=list(PRESETS.keys()),
    default=["S&P 500 (SPY)", "Oro (GLD)", "Bonos Tesoro EE.UU. (IEF)"],
    max_selections=max_assets,
)
if pro:
    extra = st.text_input("Otros tickers de Yahoo Finance (separados por coma)", placeholder="TSLA, MELI, WALMEX.MX")
    extra_tickers = [t.strip().upper() for t in extra.split(",") if t.strip()]
else:
    extra_tickers = []

tickers = tuple(dict.fromkeys([PRESETS[c] for c in choices] + extra_tickers))[:max_assets]

run = st.button("Simular", type="primary", width="stretch", disabled=len(tickers) < 2)
if len(tickers) < 2:
    st.caption("Elige al menos 2 activos.")

# ----------------------------------------------------------------------------
# Resultados
# ----------------------------------------------------------------------------
if run:
    end = dt.date.today()
    start = end - dt.timedelta(days=int(365.25 * years))

    with st.spinner("Bajando precios y corriendo simulaciones…"):
        prices = load_prices(tickers, start, end)
        if prices.empty:
            st.error("No se pudieron bajar precios. Intenta de nuevo en un momento.")
            st.stop()
        try:
            res = run_monte_carlo(prices, initial_investment=float(amount), sims=sims)
        except ValueError as e:
            st.error(str(e))
            st.stop()

    b = res.best
    missing = sorted(set(tickers) - set(res.tickers))
    if missing:
        st.warning(f"Sin datos suficientes para: {', '.join(missing)}. Se excluyeron.")

    st.subheader("Resultado")
    st.caption(f"Periodo: {res.start_date:%d/%m/%Y} – {res.end_date:%d/%m/%Y}")

    m1, m2, m3 = st.columns(3)
    m1.metric("Hoy tendrías", f"${res.final_value[b]:,.0f}", f"{res.roi[b]:+.1f}%")
    m2.metric("Rendimiento anual", f"{res.returns[b]*100:.1f}%")
    m3.metric("Volatilidad anual", f"{res.volatility[b]*100:.1f}%")

    # Frontera eficiente
    df = res.summary_frame()
    fig = px.scatter(df, x="Volatilidad", y="Retorno", color="Sharpe", color_continuous_scale="Viridis", opacity=0.6)
    fig.add_trace(
        go.Scatter(
            x=[res.volatility[b]], y=[res.returns[b]], mode="markers+text", text=["★ Óptimo"],
            textposition="top center", name="Portafolio óptimo",
            marker=dict(size=22, color="red", symbol="star", line=dict(width=1, color="black")),
        )
    )
    fig.update_layout(
        title="Frontera eficiente (cada punto es una combinación)",
        xaxis_tickformat=".0%", yaxis_tickformat=".0%", height=420, margin=dict(l=10, r=10, t=50, b=10),
    )
    st.plotly_chart(fig, width="stretch")

    # Crecimiento del portafolio óptimo
    path = portfolio_path(prices[res.tickers], res.weights[b], float(amount))
    fig2 = px.area(path, labels={"value": "Valor ($)", "index": ""}, title="Cómo habría crecido tu dinero")
    fig2.update_layout(showlegend=False, height=320, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig2, width="stretch")

    st.subheader("Mezcla óptima")
    wdf = res.best_weights_frame()
    if pro:
        st.dataframe(
            wdf.style.format({"Peso": "{:.1%}", "Monto ($)": "${:,.0f}"}),
            hide_index=True, width="stretch",
        )
        st.download_button(
            "Descargar resultados (CSV)", wdf.to_csv(index=False).encode(), file_name="portafolio_optimo.csv",
            width="stretch",
        )
    else:
        top = wdf.iloc[0]
        st.write(f"El activo con más peso en la mezcla óptima fue **{top['Activo']}**.")
        st.info("🔒 El desglose completo de pesos, más activos y la descarga están en la versión completa (barra lateral).")

    if CONTACT_URL:
        st.divider()
        st.write("¿Quieres un plan armado para tus metas (retiro, ahorro, inversión)?")
        st.link_button("Quiero mi plan personalizado", CONTACT_URL, width="stretch")

st.divider()
st.caption(
    "Herramienta educativa. Los resultados son una simulación con datos históricos de Yahoo Finance; "
    "rendimientos pasados no garantizan rendimientos futuros. No constituye recomendación de inversión."
)
