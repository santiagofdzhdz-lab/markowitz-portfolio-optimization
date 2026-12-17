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
st.set_page_config(page_title="¿Cuánto tendrías hoy? · How much would you have today?", page_icon="📈", layout="centered")

# ----------------------------------------------------------------------------
# Idioma / Language
# ----------------------------------------------------------------------------
TEXT = {
    "es": {
        "page_title": "¿Cuánto tendrías hoy? · Simulador Markowitz",
        "lang_label": "🌐 Idioma / Language",
        "full_title": "🔓 Versión completa",
        "full_on": "Acceso completo activado",
        "full_desc": "Gratis: hasta {fa} activos y {fs:,} simulaciones.\n\nCompleta: hasta {pa} activos, {ps:,} simulaciones, desglose de pesos y descarga de resultados.",
        "get_access": "Obtener acceso",
        "code": "¿Ya pagaste? Pon tu código",
        "bad_code": "Código no válido",
        "title": "📈 ¿Cuánto tendrías hoy?",
        "intro": "Descubre cuánto valdría hoy una inversión del pasado y qué mezcla de activos habría dado el mejor balance entre rendimiento y riesgo.",
        "how": "**Cómo usarlo:** 1️⃣ Pon cuánto habrías invertido y hace cuántos años · 2️⃣ Elige de 2 a 3 activos · 3️⃣ Dale a **Simular**.",
        "amount": "Monto invertido (USD)",
        "years": "¿Hace cuántos años?",
        "assets": "Activos (máx. {n})",
        "extra": "Otros tickers de Yahoo Finance (separados por coma)",
        "simulate": "Simular",
        "min2": "Elige al menos 2 activos.",
        "spinner": "Bajando precios y corriendo simulaciones…",
        "no_prices": "No se pudieron bajar precios. Intenta de nuevo en un momento.",
        "missing": "Sin datos suficientes para: {t}. Se excluyeron.",
        "result": "Resultado",
        "period": "Periodo: {a} – {b}",
        "today": "Hoy tendrías",
        "ann_ret": "Rendimiento anual",
        "ann_vol": "Volatilidad anual",
        "ann_ret_help": "Cuánto creció en promedio cada año.",
        "ann_vol_help": "Qué tanto subía y bajaba. Más alto = más riesgo.",
        "frontier": "Frontera eficiente (cada punto es una combinación)",
        "frontier_cap": "Cada punto es una mezcla distinta de tus activos. Más arriba = más rendimiento; más a la derecha = más riesgo. La ★ es la mezcla con mejor balance.",
        "vol": "Volatilidad", "ret": "Retorno",
        "optimal": "★ Óptimo", "optimal_name": "Portafolio óptimo",
        "growth": "Cómo habría crecido tu dinero", "value": "Valor ($)",
        "mix": "Mezcla óptima",
        "asset": "Activo", "weight": "Peso", "amount_col": "Monto ($)",
        "download": "Descargar resultados (CSV)", "csv": "portafolio_optimo.csv",
        "top_asset": "El activo con más peso en la mezcla óptima fue **{a}**.",
        "locked": "🔒 El desglose completo de pesos, más activos y la descarga están en la versión completa (barra lateral).",
        "plan_q": "¿Quieres un plan armado para tus metas (retiro, ahorro, inversión)?",
        "plan_btn": "Quiero mi plan personalizado",
        "disclaimer": "Herramienta educativa. Los resultados son una simulación con datos históricos de Yahoo Finance; rendimientos pasados no garantizan rendimientos futuros. No constituye recomendación de inversión.",
        "date": "%d/%m/%Y",
    },
    "en": {
        "page_title": "How much would you have today? · Markowitz Simulator",
        "lang_label": "🌐 Idioma / Language",
        "full_title": "🔓 Full version",
        "full_on": "Full access unlocked",
        "full_desc": "Free: up to {fa} assets and {fs:,} simulations.\n\nFull: up to {pa} assets, {ps:,} simulations, weight breakdown and results download.",
        "get_access": "Get access",
        "code": "Already paid? Enter your code",
        "bad_code": "Invalid code",
        "title": "📈 How much would you have today?",
        "intro": "See what a past investment would be worth today, and which mix of assets would have given the best balance of return and risk.",
        "how": "**How to use it:** 1️⃣ Enter how much you would have invested and how many years ago · 2️⃣ Pick 2 to 3 assets · 3️⃣ Hit **Simulate**.",
        "amount": "Amount invested (USD)",
        "years": "How many years ago?",
        "assets": "Assets (max. {n})",
        "extra": "Other Yahoo Finance tickers (comma-separated)",
        "simulate": "Simulate",
        "min2": "Pick at least 2 assets.",
        "spinner": "Downloading prices and running simulations…",
        "no_prices": "Couldn't download prices. Please try again in a moment.",
        "missing": "Not enough data for: {t}. They were left out.",
        "result": "Result",
        "period": "Period: {a} – {b}",
        "today": "You'd have today",
        "ann_ret": "Annual return",
        "ann_vol": "Annual volatility",
        "ann_ret_help": "How much it grew on average each year.",
        "ann_vol_help": "How much it swung up and down. Higher = more risk.",
        "frontier": "Efficient frontier (each dot is one combination)",
        "frontier_cap": "Each dot is a different mix of your assets. Higher = more return; further right = more risk. The ★ is the mix with the best balance.",
        "vol": "Volatility", "ret": "Return",
        "optimal": "★ Optimal", "optimal_name": "Optimal portfolio",
        "growth": "How your money would have grown", "value": "Value ($)",
        "mix": "Optimal mix",
        "asset": "Asset", "weight": "Weight", "amount_col": "Amount ($)",
        "download": "Download results (CSV)", "csv": "optimal_portfolio.csv",
        "top_asset": "The asset with the largest weight in the optimal mix was **{a}**.",
        "locked": "🔒 The full weight breakdown, more assets and the download are in the full version (sidebar).",
        "plan_q": "Want a plan built around your goals (retirement, savings, investing)?",
        "plan_btn": "Get my custom plan",
        "disclaimer": "Educational tool. Results are a simulation using historical Yahoo Finance data; past performance does not guarantee future results. Not investment advice.",
        "date": "%m/%d/%Y",
    },
}

# Nombres de activos en cada idioma (el ticker es la llave)
ASSET_NAMES = {
    "SPY": ("S&P 500 (SPY)", "S&P 500 (SPY)"),
    "QQQ": ("Nasdaq 100 (QQQ)", "Nasdaq 100 (QQQ)"),
    "GLD": ("Oro (GLD)", "Gold (GLD)"),
    "IEF": ("Bonos Tesoro EE.UU. (IEF)", "US Treasury bonds (IEF)"),
    "BTC-USD": ("Bitcoin (BTC-USD)", "Bitcoin (BTC-USD)"),
    "AAPL": ("Apple (AAPL)", "Apple (AAPL)"),
    "MSFT": ("Microsoft (MSFT)", "Microsoft (MSFT)"),
    "AMZN": ("Amazon (AMZN)", "Amazon (AMZN)"),
    "GOOGL": ("Google (GOOGL)", "Google (GOOGL)"),
    "NVDA": ("Nvidia (NVDA)", "Nvidia (NVDA)"),
    "EEM": ("Mercados emergentes (EEM)", "Emerging markets (EEM)"),
    "VNQ": ("Bienes raíces (VNQ)", "Real estate (VNQ)"),
}
DEFAULT_TICKERS = ["SPY", "GLD", "IEF"]


def detect_lang() -> str:
    q = st.query_params.get("lang", "")
    if q in TEXT:
        return q
    try:
        loc = (st.context.locale or "").lower()
    except Exception:
        loc = ""
    return "es" if loc.startswith("es") else ("en" if loc else "es")


if "lang" not in st.session_state:
    st.session_state.lang = detect_lang()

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
L = st.session_state.lang
T = TEXT[L]

if "pro" not in st.session_state:
    st.session_state.pro = False

with st.sidebar:
    choice = st.radio(
        "🌐 Idioma / Language", ["es", "en"], horizontal=True,
        index=0 if st.session_state.lang == "es" else 1,
        format_func=lambda x: "Español" if x == "es" else "English",
    )
    if choice != st.session_state.lang:
        st.session_state.lang = choice
        st.query_params["lang"] = choice
        st.rerun()
    st.divider()
    st.subheader(T["full_title"])
    if st.session_state.pro:
        st.success(T["full_on"])
    else:
        st.caption(T["full_desc"].format(fa=FREE_MAX_ASSETS, fs=FREE_SIMS, pa=PRO_MAX_ASSETS, ps=PRO_SIMS))
        if CHECKOUT_URL:
            st.link_button(T["get_access"], CHECKOUT_URL, width="stretch")
        code = st.text_input(T["code"], type="password")
        if code:
            if code.strip().upper() in ACCESS_CODES:
                st.session_state.pro = True
                st.rerun()
            else:
                st.error(T["bad_code"])

pro = st.session_state.pro
max_assets = PRO_MAX_ASSETS if pro else FREE_MAX_ASSETS
sims = PRO_SIMS if pro else FREE_SIMS

# ----------------------------------------------------------------------------
# Encabezado e inputs
# ----------------------------------------------------------------------------
st.title(T["title"])
st.write(T["intro"])
st.info(T["how"])

col1, col2 = st.columns(2)
with col1:
    amount = st.number_input(T["amount"], min_value=100, max_value=10_000_000, value=10_000, step=500)
with col2:
    years = st.slider(T["years"], min_value=1, max_value=15, value=5)

name_idx = 0 if L == "es" else 1
choices = st.multiselect(
    T["assets"].format(n=max_assets),
    options=list(ASSET_NAMES.keys()),
    default=DEFAULT_TICKERS,
    format_func=lambda t: ASSET_NAMES[t][name_idx],
    max_selections=max_assets,
    key="assets",
)
if pro:
    extra = st.text_input(T["extra"], placeholder="TSLA, MELI, WALMEX.MX")
    extra_tickers = [t.strip().upper() for t in extra.split(",") if t.strip()]
else:
    extra_tickers = []

tickers = tuple(dict.fromkeys(list(choices) + extra_tickers))[:max_assets]

run = st.button(T["simulate"], type="primary", width="stretch", disabled=len(tickers) < 2)
if len(tickers) < 2:
    st.caption(T["min2"])

# ----------------------------------------------------------------------------
# Resultados
# ----------------------------------------------------------------------------
if run:
    end = dt.date.today()
    start = end - dt.timedelta(days=int(365.25 * years))

    with st.spinner(T["spinner"]):
        prices = load_prices(tickers, start, end)
        if prices.empty:
            st.error(T["no_prices"])
            st.stop()
        try:
            res = run_monte_carlo(prices, initial_investment=float(amount), sims=sims)
        except ValueError as e:
            st.error(str(e))
            st.stop()

    b = res.best
    missing = sorted(set(tickers) - set(res.tickers))
    if missing:
        st.warning(T["missing"].format(t=", ".join(missing)))

    st.subheader(T["result"])
    st.caption(T["period"].format(a=res.start_date.strftime(T["date"]), b=res.end_date.strftime(T["date"])))

    m1, m2, m3 = st.columns(3)
    m1.metric(T["today"], f"${res.final_value[b]:,.0f}", f"{res.roi[b]:+.1f}%")
    m2.metric(T["ann_ret"], f"{res.returns[b]*100:.1f}%", help=T["ann_ret_help"])
    m3.metric(T["ann_vol"], f"{res.volatility[b]*100:.1f}%", help=T["ann_vol_help"])

    # Frontera eficiente
    df = res.summary_frame().rename(columns={"Volatilidad": T["vol"], "Retorno": T["ret"]})
    fig = px.scatter(df, x=T["vol"], y=T["ret"], color="Sharpe", color_continuous_scale="Viridis", opacity=0.6)
    fig.add_trace(
        go.Scatter(
            x=[res.volatility[b]], y=[res.returns[b]], mode="markers+text", text=[T["optimal"]],
            textposition="top center", name=T["optimal_name"],
            marker=dict(size=22, color="red", symbol="star", line=dict(width=1, color="black")),
        )
    )
    fig.update_layout(
        title=T["frontier"],
        xaxis_tickformat=".0%", yaxis_tickformat=".0%", height=420, margin=dict(l=10, r=10, t=50, b=10),
    )
    st.plotly_chart(fig, width="stretch")
    st.caption(T["frontier_cap"])

    # Crecimiento del portafolio óptimo
    path = portfolio_path(prices[res.tickers], res.weights[b], float(amount))
    fig2 = px.area(path, labels={"value": T["value"], "index": ""}, title=T["growth"])
    fig2.update_layout(showlegend=False, height=320, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig2, width="stretch")

    st.subheader(T["mix"])
    wdf = res.best_weights_frame().rename(columns={"Activo": T["asset"], "Peso": T["weight"], "Monto ($)": T["amount_col"]})
    if pro:
        st.dataframe(
            wdf.style.format({T["weight"]: "{:.1%}", T["amount_col"]: "${:,.0f}"}),
            hide_index=True, width="stretch",
        )
        st.download_button(
            T["download"], wdf.to_csv(index=False).encode(), file_name=T["csv"],
            width="stretch",
        )
    else:
        top = wdf.iloc[0]
        st.write(T["top_asset"].format(a=top[T["asset"]]))
        st.info(T["locked"])

    if CONTACT_URL:
        st.divider()
        st.write(T["plan_q"])
        st.link_button(T["plan_btn"], CONTACT_URL, width="stretch")

st.divider()
st.caption(T["disclaimer"])
