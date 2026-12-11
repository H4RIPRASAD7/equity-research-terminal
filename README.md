# Equity Research Terminal

A dynamic equity research dashboard in Python — type any listed ticker and
get the analyst workflow in one page:

1. **Live price chart** — Apple Stocks-style, gradient fill, period selector
2. **Key stats** — market cap, P/E, EV/EBITDA, beta, 52-week range
3. **DCF valuation** — projects free cash flow, discounts at an adjustable
   WACC, Gordon-growth terminal value, implied price vs current price.
   Drag WACC / terminal growth / FCF growth and watch the valuation move —
   sensitivity is the point
4. **Peer comps** — P/E, EV/EBITDA, P/S and ROE against any peer set

Company name, currency and labels auto-fill from the ticker
(`.NS`/`.BO` INR, `.L` GBP, otherwise USD).

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Live app: https://equity-research-terminal.streamlit.app/

## Method & limitations

- Simplified single-stage DCF: latest reported FCF grown at a flat rate for
  5 years, no net-debt bridge — a sensitivity tool, not a price target
- Data from Yahoo Finance via yfinance; fields can be missing for some
  tickers (handled with fallbacks)
- Descriptive research tool — not investment advice

## Stack

Python · Streamlit · Plotly · pandas · yfinance
