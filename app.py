"""Equity Research Terminal — Streamlit app.

Live price chart (Apple Stocks style), DCF valuation with adjustable
WACC / terminal growth, and peer comps. Any listed ticker.

Run: streamlit run app.py
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import time
import yfinance as yf

try:
    from curl_cffi import requests as _cr
    SESSION = _cr.Session(impersonate="chrome")
except Exception:
    SESSION = None


def ticker_obj(t):
    return yf.Ticker(t, session=SESSION) if SESSION else yf.Ticker(t)

GREEN, RED, AMBER, GREY = "#30d158", "#ff453a", "#ffd60a", "#98989f"

st.set_page_config(page_title="Equity Research Terminal", layout="wide",
                   page_icon="📊")
st.markdown("""
<style>
  .block-container {padding-top: 1.6rem; max-width: 100%;
                    padding-left: 3rem; padding-right: 3rem;}
  h1 {font-size: 2.4rem !important; letter-spacing: -0.02em;}
  [data-testid="stMetric"] {
      background: #1c1c1e; border: 1px solid #2c2c2e;
      border-radius: 16px; padding: 18px 20px;}
  [data-testid="stMetricLabel"] {color: #98989f;}
  [data-testid="stMetricValue"] {font-size: 1.9rem; font-weight: 700;}
  hr {border-color: #2c2c2e;}
</style>
""", unsafe_allow_html=True)

st.title("📊 Equity Research Terminal")
st.caption("Live price · DCF valuation · peer comps — for any listed company.")

c1, c2 = st.columns([3, 1])
ticker = c1.text_input("Ticker", "RELIANCE.NS",
                       help="e.g. RELIANCE.NS, TCS.NS, AAPL, LLOY.L")
period = c2.selectbox("Chart period",
                      ["1mo", "3mo", "6mo", "1y", "2y", "5y"], index=3)
tk = ticker.strip().upper()
suffix = tk.rsplit(".", 1)[-1] if "." in tk else ""
currency = {"NS": "INR", "BO": "INR", "L": "GBP"}.get(suffix, "USD")


@st.cache_data(ttl=900)
def load(t, p):
    stock = ticker_obj(t)
    hist = stock.history(period=p)
    info = stock.info
    fcf = stock.cashflow.loc["Free Cash Flow"].dropna().sort_index()
    try:
        fi = stock.fast_info
        info["_mktcap"] = fi.market_cap
        info["_shares"] = fi.shares
        info["_yhigh"], info["_ylow"] = fi.year_high, fi.year_low
    except Exception:
        pass
    try:
        inc, bal = stock.income_stmt, stock.balance_sheet
        info["_net_income"] = float(inc.loc["Net Income"].dropna().iloc[0])
        info["_ebitda"] = float(inc.loc["Normalized EBITDA"].dropna().iloc[0])
        info["_net_debt"] = float(bal.loc["Net Debt"].dropna().iloc[0])
    except Exception:
        pass
    return hist, info, fcf


try:
    hist, info, fcf = load(tk, period)
    if hist.empty:
        raise ValueError("no price data")
except Exception as e:
    st.error(f"Could not load {tk}: {e}")
    st.stop()

name = info.get("longName") or info.get("shortName") or tk
price = float(hist.Close.iloc[-1])
chg = price / float(hist.Close.iloc[0]) - 1
col = GREEN if chg >= 0 else RED
st.markdown(
    f"<div style='font-size:1.6rem;font-weight:700'>{name}</div>"
    f"<div style='font-size:3.2rem;font-weight:800;line-height:1.05'>"
    f"{price:,.2f} <span style='font-size:1.4rem;color:{GREY}'>"
    f"{currency}</span></div>"
    f"<div style='font-size:1.25rem;font-weight:700;color:{col}'>"
    f"{chg:+.2%} <span style='color:{GREY};font-weight:400'>"
    f"past {period} · {tk}</span></div>", unsafe_allow_html=True)
st.write("")

fig = go.Figure()
rgb = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5))
fig.add_scatter(x=hist.index, y=hist.Close, fill="tozeroy",
                fillcolor=f"rgba{rgb + (0.18,)}", line=dict(width=0),
                hoverinfo="skip", showlegend=False)
fig.add_scatter(x=hist.index, y=hist.Close, mode="lines",
                line=dict(color=col, width=3, shape="spline",
                          smoothing=0.5),
                hovertemplate="%{x|%d %b %Y}: %{y:,.2f}<extra></extra>",
                showlegend=False)
fig.add_scatter(x=[hist.index[-1]], y=[price], mode="markers",
                marker=dict(size=11, color=col,
                            line=dict(color="#ffffff", width=2)),
                hoverinfo="skip", showlegend=False)
fig.update_layout(template="plotly_dark", paper_bgcolor="#000000",
                  plot_bgcolor="#000000", height=460,
                  xaxis=dict(gridcolor="#1c1c1e", tickfont=dict(size=13)),
                  yaxis=dict(gridcolor="#2c2c2e", tickfont=dict(size=13),
                             range=[hist.Close.min() * 0.97,
                                    hist.Close.max() * 1.02]),
                  margin=dict(l=10, r=10, t=20, b=10),
                  hovermode="x unified")
st.plotly_chart(fig, use_container_width=True)

mktcap = info.get("_mktcap") or info.get("marketCap") or 0
pe = info.get("trailingPE") or (
    mktcap / info["_net_income"] if info.get("_net_income") else None)
ev_ebitda = info.get("enterpriseToEbitda") or (
    (mktcap + info.get("_net_debt", 0)) / info["_ebitda"]
    if info.get("_ebitda") else None)
m = st.columns(5)
m[0].metric("Market cap", f"{mktcap/1e9:,.0f} bn" if mktcap else "n/a")
m[1].metric("P/E (trailing)", f"{pe:.1f}x" if pe else "n/a")
m[2].metric("EV/EBITDA", f"{ev_ebitda:.1f}x" if ev_ebitda else "n/a")
m[3].metric("Beta", f"{info['beta']:.2f}" if info.get("beta") else "n/a")
yl, yh = info.get("_ylow"), info.get("_yhigh")
m[4].metric("52w range", f"{yl:,.0f} – {yh:,.0f}" if yl and yh else "n/a")

st.divider()
st.subheader("DCF valuation")
st.caption("Projects the latest free cash flow, discounts at WACC, "
           "adds Gordon-growth terminal value. Drag the assumptions.")
d1, d2, d3 = st.columns(3)
wacc = d1.slider("WACC %", 5.0, 18.0, 10.0, 0.25) / 100
tg = d2.slider("Terminal growth %", 0.0, 6.0, 3.0, 0.25) / 100
fcf_g = d3.slider("FCF growth (5y) %", -5.0, 25.0, 8.0, 0.5) / 100

base_fcf = float(fcf.iloc[-1])
shares = info.get("_shares") or info.get("sharesOutstanding") or (
    mktcap / price if mktcap and price else 0)
pv, proj = 0.0, []
for i in range(1, 6):
    cf = base_fcf * (1 + fcf_g) ** i
    pv += cf / (1 + wacc) ** i
    proj.append(cf / 1e9)
terminal = base_fcf * (1 + fcf_g) ** 5 * (1 + tg) / max(wacc - tg, 0.005)
pv += terminal / (1 + wacc) ** 5
implied = pv / shares if shares else float("nan")
upside = implied / price - 1 if shares else float("nan")

v = st.columns(4)
v[0].metric("Latest FCF", f"{base_fcf/1e9:,.0f} bn {currency}")
v[1].metric("Enterprise value (DCF)", f"{pv/1e9:,.0f} bn {currency}")
v[2].metric("Implied price", f"{implied:,.2f} {currency}")
v[3].metric("Implied upside", f"{upside:+.1%}",
            "vs current price", delta_color="off")
st.caption("Simplified DCF: single-stage FCF growth, no net-debt bridge. "
           "Sensitivity to WACC/terminal growth is the point — "
           "not a price target.")

st.divider()
st.subheader("Peer comps")
peers_in = st.text_input(
    "Peer tickers (comma separated)",
    "TCS.NS, INFY.NS, HDFCBANK.NS" if suffix in ("NS", "BO")
    else "AAPL, MSFT, GOOGL")


@st.cache_data(ttl=21600)
def comps(tickers):
    rows = []
    for t in tickers:
        s = ticker_obj(t)
        try:
            fi = s.fast_info
            price_t, mktcap_t = fi.last_price, fi.market_cap
        except Exception:
            price_t = mktcap_t = None
        pe = ev_ebitda = ps = roe = None
        for attempt in range(3):
            try:
                inc, bal = s.income_stmt, s.balance_sheet
                def val(df, *names):
                    for n in names:
                        if n in df.index:
                            v = df.loc[n].dropna()
                            if len(v):
                                return float(v.iloc[0])
                    return None
                net = val(inc, "Net Income", "Net Income Common Stockholders")
                rev_t = val(inc, "Operating Revenue", "Total Revenue")
                ebitda = val(inc, "Normalized EBITDA", "EBITDA", "EBIT")
                net_debt = val(bal, "Net Debt")
                if net_debt is None:
                    td = val(bal, "Total Debt") or 0
                    cash_t = val(bal, "Cash And Cash Equivalents",
                                 "Cash Cash Equivalents And Short "
                                 "Term Investments") or 0
                    net_debt = td - cash_t
                equity = val(bal, "Stockholders Equity",
                             "Common Stock Equity")
                if mktcap_t and net:
                    pe = round(mktcap_t / net, 1)
                if mktcap_t and ebitda:
                    ev_ebitda = round((mktcap_t + net_debt) / ebitda, 1)
                if mktcap_t and rev_t:
                    ps = round(mktcap_t / rev_t, 2)
                if net and equity:
                    roe = round(net / equity * 100, 1)
                # sanity bounds: some companies report statements in a
                # different currency (e.g. INFY in USD) — null implausible
                # multiples rather than show wrong numbers; ROE is
                # unit-free and always valid
                if pe is not None and not 1 < pe < 300:
                    pe = None
                if ev_ebitda is not None and not 0 < ev_ebitda < 100:
                    ev_ebitda = None
                if ps is not None and not 0.05 < ps < 100:
                    ps = None
                break
            except Exception:
                pass
            time.sleep(2 * (attempt + 1))
        rows.append({
            "Ticker": t,
            "Price": round(price_t, 2) if price_t else None,
            "Mkt cap (bn)": round(mktcap_t / 1e9) if mktcap_t else None,
            "P/E": pe, "EV/EBITDA": ev_ebitda, "P/S": ps, "ROE %": roe,
        })
        time.sleep(0.5)
    return pd.DataFrame(rows)


peers = [p.strip().upper() for p in peers_in.split(",") if p.strip()]
try:
    table = comps(tuple([tk] + [p for p in peers if p != tk]))
    st.dataframe(table, use_container_width=True, hide_index=True)
except Exception as e:
    st.warning(f"Comps unavailable: {e}")
st.caption("Source: Yahoo Finance. Descriptive research tool — "
           "not investment advice.")
