# BLUE PLUS ALGO V4.1.4 – Strategy B – PAPER ONLY
# Entry: EMA 9/26 crossover + same-candle previous-wick break, immediate live tick. No pullback.
# Exit: +30 option points arms +10 locked-profit floor; 1:1 peak-premium trailing.
import os
import time
import json
import math
from datetime import datetime, date
from zoneinfo import ZoneInfo

# Always use India market time, including when hosted on a UTC cloud server.
IST = ZoneInfo("Asia/Kolkata")

def now_ist() -> datetime:
    """Return current India local time as a naive datetime for Streamlit/API compatibility."""
    return datetime.now(IST).replace(tzinfo=None)

# V4.1.4 entry window (India market local time): inclusive boundaries.
ENTRY_START_HOUR, ENTRY_START_MINUTE = 9, 46
ENTRY_END_HOUR, ENTRY_END_MINUTE = 15, 15

def is_entry_time_allowed(value) -> bool:
    """Allow NEW entries from 09:46 through 15:15, inclusive."""
    try:
        h, m = int(value.hour), int(value.minute)
        current_minutes = h * 60 + m
        start_minutes = ENTRY_START_HOUR * 60 + ENTRY_START_MINUTE
        end_minutes = ENTRY_END_HOUR * 60 + ENTRY_END_MINUTE
        return start_minutes <= current_minutes <= end_minutes
    except Exception:
        return False
from typing import Optional

import numpy as np
import pandas as pd
import streamlit as st

# Optional Groww SDK. Install with: pip install growwapi
try:
    from growwapi import GrowwAPI, GrowwFeed
except Exception:
    GrowwAPI = None
    GrowwFeed = None

st.set_page_config(page_title="Groww Algo | Blue Plus Strategy V4.1.4", page_icon="📈", layout="wide")

# ----------------------------- Visual theme -----------------------------
st.markdown("""
<style>
:root { --ink:#eaf2ff; --muted:#a9b8d0; --panel:#111d35; --panel2:#172746; --line:#2b4166; }
.stApp { background: radial-gradient(circle at 8% 0%, #1b3760 0, #0b1426 38%, #09111f 100%); color:var(--ink); }
[data-testid="stHeader"] { background:rgba(8,17,31,.82); }
.block-container { padding-top:2.8rem !important; padding-bottom:2rem; max-width:100% !important; padding-left:1.5rem !important; padding-right:1.5rem !important; overflow:visible !important; }
section[data-testid="stSidebar"] { background:linear-gradient(180deg,#142746,#0c172a); border-right:1px solid #29456d; }
section[data-testid="stSidebar"] * { color:#e8f1ff; }
.hero-wrap { box-sizing:border-box; width:100%; max-width:100%; overflow:visible; padding:26px 30px; border:1px solid #355b91; border-radius:18px; background:linear-gradient(115deg,#123b70 0%,#2355a0 48%,#512c86 100%); box-shadow:0 12px 34px rgba(0,0,0,.28); margin:0 0 18px 0; }
.hero-title { color:#fff; font-size:clamp(24px,2.4vw,34px); line-height:1.25; overflow-wrap:anywhere; font-weight:800; letter-spacing:.2px; margin:0; }
.hero-sub { color:#d9e8ff; font-size:14px; margin-top:8px; line-height:1.55; }
.hero-pills { display:flex; flex-wrap:wrap; gap:8px; margin-top:14px; }
.hero-pill { border:1px solid rgba(255,255,255,.35); background:rgba(255,255,255,.13); color:#fff; padding:5px 11px; border-radius:20px; font-size:12px; font-weight:650; }
[data-testid="stTabs"] button { color:#c9d8ef; font-weight:700; border-radius:10px 10px 0 0; }
[data-testid="stTabs"] button[aria-selected="true"] { color:#fff; background:linear-gradient(90deg,#174f91,#56358b); border-bottom:3px solid #46d6d0; }
[data-testid="stMetric"] { background:linear-gradient(145deg,#172b4b,#101d34); border:1px solid #2b4c78; border-radius:14px; padding:14px 16px; box-shadow:0 5px 18px rgba(0,0,0,.16); }
[data-testid="stMetricLabel"] { color:#a9c5e9 !important; font-weight:650; }
[data-testid="stMetricValue"] { color:#f4f8ff !important; font-weight:800; }
[data-testid="stDataFrame"] { border:1px solid #2d496e; border-radius:12px; overflow:hidden; }
.stButton button, .stDownloadButton button { border:0; border-radius:10px; color:white; font-weight:750; background:linear-gradient(100deg,#1677d2,#6a42bd); box-shadow:0 5px 14px rgba(34,105,190,.25); }
.stButton button:hover, .stDownloadButton button:hover { border:0; color:white; background:linear-gradient(100deg,#2398e9,#8556d8); }
.stAlert { border-radius:12px; }
h1,h2,h3 { color:#f3f7ff !important; }
[data-testid="stAppViewContainer"] > .main { overflow:visible !important; }
[data-testid="stMainBlockContainer"] { padding-top:2.5rem !important; }
p, label, .stMarkdown { color:#d9e5f5; }
hr { border-color:#294364; }

/* High-contrast readability pass: dark terminal, crisp white panels, BLACK input text */
.stApp { background:#070b12 !important; color:#f7f9fc !important; }
.block-container { max-width:100% !important; padding-left:1.35rem !important; padding-right:1.35rem !important; }
section[data-testid="stSidebar"] { background:#090e18 !important; }
section[data-testid="stSidebar"] [data-baseweb="input"],
section[data-testid="stSidebar"] [data-baseweb="select"],
section[data-testid="stSidebar"] [data-baseweb="textarea"],
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input, [data-testid="stTimeInput"] input,
[data-testid="stTextArea"] textarea,
[data-baseweb="select"] > div {
  background:#ffffff !important; color:#111827 !important;
  -webkit-text-fill-color:#111827 !important; border:1px solid #aab6c5 !important;
  border-radius:8px !important; opacity:1 !important;
}
[data-testid="stNumberInput"] button { background:#e8edf4 !important; color:#111827 !important; }
[data-baseweb="select"] input { color:#111827 !important; -webkit-text-fill-color:#111827 !important; }
[data-baseweb="popover"] *, [role="listbox"] *, [role="option"] { color:#111827 !important; }
[data-testid="stWidgetLabel"] *, label, .stMarkdown p, .stCaption, [data-testid="stCaptionContainer"] * { color:#f2f5fa !important; }
[data-testid="stMetric"] { background:#111a29 !important; border:1px solid #3a4b63 !important; }
[data-testid="stMetricLabel"] { color:#d6e0ed !important; }
[data-testid="stMetricValue"] { color:#ffffff !important; }
[data-testid="stDataFrame"] { background:#ffffff !important; border:1px solid #64748b !important; }
[data-testid="stDataFrame"] * { color:#111827 !important; }
[data-testid="stTabs"] button { color:#e7edf6 !important; }
.stAlert { color:#f8fafc !important; background:#14243b !important; border:1px solid #355477 !important; }
.stAlert p, .stAlert div, .stAlert span { color:#f8fafc !important; }

/* V4.1.4 full-screen terminal layout and readability */
[data-testid="stMainBlockContainer"], .block-container {
  width:100% !important; max-width:100% !important;
  padding-top:1.15rem !important; padding-bottom:1.5rem !important;
  padding-left:1.1rem !important; padding-right:1.1rem !important;
}
[data-testid="stHeader"] { height:2.2rem !important; background:#070b12 !important; }
.hero-wrap { margin-top:.25rem !important; padding:22px 26px !important; min-height:112px; }
.hero-title { font-size:clamp(25px,2.6vw,38px) !important; line-height:1.3 !important; white-space:normal !important; }
.hero-sub { font-size:15px !important; line-height:1.6 !important; }
.hero-pills { gap:9px !important; }
.hero-pill { font-size:13px !important; padding:7px 12px !important; }
section[data-testid="stSidebar"] { min-width:285px !important; background:#080e19 !important; border-right:1px solid #304765 !important; }
section[data-testid="stSidebar"] > div { padding-top:1rem !important; }
[data-testid="stFileUploaderDropzone"] {
  background:#101d31 !important; border:2px dashed #39a7df !important;
  border-radius:14px !important; min-height:118px !important;
}
[data-testid="stFileUploaderDropzone"] * { color:#f4f8ff !important; }
[data-testid="stFileUploaderDropzone"] button {
  background:#1767b5 !important; color:#fff !important; border:1px solid #54b8ed !important;
}
[data-testid="stFileUploader"] section { background:#101d31 !important; }
[data-testid="stFileUploader"] small, [data-testid="stFileUploader"] span { color:#e8f2ff !important; }
[data-testid="stTabs"] { border-bottom:1px solid #355477 !important; }
[data-testid="stTabs"] [role="tablist"] { gap:7px !important; flex-wrap:wrap !important; }
[data-testid="stTabs"] button { min-height:46px !important; padding:8px 15px !important; background:#101c30 !important; border:1px solid #304765 !important; }
[data-testid="stTabs"] button[aria-selected="true"] { background:linear-gradient(100deg,#0757b8,#4330a0) !important; border-bottom:3px solid #29d5cf !important; }
[data-testid="stMetric"] { min-height:112px !important; padding:15px 16px !important; background:linear-gradient(145deg,#102b50,#15183d) !important; border:1px solid #3485c8 !important; }
[data-testid="stMetricLabel"] { color:#d8e9ff !important; font-size:14px !important; }
[data-testid="stMetricValue"] { color:#ffffff !important; font-size:clamp(22px,2vw,32px) !important; }
[data-testid="stNumberInput"] input, [data-testid="stTextInput"] input, [data-testid="stDateInput"] input, [data-baseweb="select"] > div {
  min-height:42px !important; font-size:15px !important; font-weight:650 !important;
}
[data-testid="stDataFrame"] { border:1px solid #3d6896 !important; border-radius:12px !important; }
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {
  min-height:43px !important; padding:8px 15px !important; font-size:14px !important;
}
h1,h2,h3,h4 { color:#ffffff !important; line-height:1.3 !important; overflow-wrap:anywhere !important; }
[data-testid="stMarkdownContainer"] p { line-height:1.55 !important; }
@media (max-width:900px) {
  section[data-testid="stSidebar"] { min-width:250px !important; }
  .block-container { padding-left:.65rem !important; padding-right:.65rem !important; }
  .hero-wrap { padding:16px !important; }
  [data-testid="stTabs"] [role="tablist"] { flex-wrap:wrap !important; }
}

/* FINAL READABILITY FIX: enforce high contrast for every Streamlit widget */
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background:#070b12 !important; color:#f8fafc !important;
}
section[data-testid="stSidebar"] { width:350px !important; min-width:350px !important; }
section[data-testid="stSidebar"] > div { width:350px !important; }
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"],
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
  color:#f8fafc !important; opacity:1 !important;
}
/* Text, number, date and time input internals */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input,
[data-testid="stTextArea"] textarea,
section[data-testid="stSidebar"] input,
section[data-testid="stSidebar"] textarea {
  background:#ffffff !important; color:#111111 !important;
  -webkit-text-fill-color:#111111 !important; caret-color:#111111 !important;
  opacity:1 !important; font-weight:700 !important;
}
/* Selectbox visible value and dropdown */
[data-baseweb="select"] > div,
[data-baseweb="select"] [role="combobox"] {
  background:#ffffff !important; color:#111111 !important;
  -webkit-text-fill-color:#111111 !important; opacity:1 !important;
}
[data-baseweb="select"] input,
[data-baseweb="select"] span,
[data-baseweb="select"] div[ aria-hidden="true"] {
  color:#111111 !important; -webkit-text-fill-color:#111111 !important;
}
[data-baseweb="popover"], [role="listbox"], [role="option"] {
  background:#ffffff !important; color:#111111 !important;
}
[data-baseweb="popover"] *, [role="listbox"] *, [role="option"] * {
  color:#111111 !important; -webkit-text-fill-color:#111111 !important;
}
[data-testid="stNumberInput"] button {
  background:#e8edf4 !important; color:#111111 !important; border:1px solid #9aa9bb !important;
}
/* Clear white cards and legible dark text for uploaded-file area */
[data-testid="stFileUploaderDropzone"] {
  background:#14243a !important; border:2px dashed #48c7ef !important;
}
[data-testid="stFileUploaderDropzone"] * { color:#ffffff !important; }
[data-testid="stFileUploader"] [data-testid="stFileUploaderFile"] {
  background:#ffffff !important; color:#111111 !important;
}
/* Keep headings and body text readable on dark panels */
h1,h2,h3,h4,h5,h6,p,li,label,
[data-testid="stMarkdownContainer"] * { text-shadow:none !important; }
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li { color:#f1f5f9 !important; }
/* Prevent top title from clipping and provide a little breathing room */
[data-testid="stMainBlockContainer"] { padding-top:1.8rem !important; }
.hero-wrap { margin-top:.4rem !important; margin-bottom:1.2rem !important; }
.hero-title { display:block !important; white-space:normal !important; overflow:visible !important; }
@media (max-width:1100px) {
  section[data-testid="stSidebar"] { width:300px !important; min-width:300px !important; }
  section[data-testid="stSidebar"] > div { width:300px !important; }
}

</style>
<div class="hero-wrap">
  <div class="hero-title">📈 GROWW BLUE PLUS <span style="color:#72f0db">V4.1.4</span></div>
  <div class="hero-sub">EMA 9/26 Crossover + Same-Candle Previous-Wick Break · ATM CE / PE</div>
  <div class="hero-pills"><span class="hero-pill">🟢 PAPER ONLY</span><span class="hero-pill">🎯 Entry Premium ≤ ₹700</span><span class="hero-pill">🔒 +30 arms +10 locked-profit trail</span><span class="hero-pill">📉 Green EMA 26 backup exit</span><span class="hero-pill">⏰ Entries 09:46–15:15</span></div>
</div>
""", unsafe_allow_html=True)

# ----------------------------- Safety defaults -----------------------------
if "paper_trades" not in st.session_state:
    st.session_state.paper_trades = []
if "paper_position" not in st.session_state:
    st.session_state.paper_position = None
with st.sidebar:
    st.header("Mode")
    mode = st.radio("Trading mode", ["Paper trading", "Backtest"], index=0)
    st.divider()
    st.header("Strategy")
    underlying = st.selectbox("Underlying", ["SENSEX", "NIFTY", "BANKNIFTY"])
    ema_fast = st.number_input("Fast EMA", 2, 50, 9)
    ema_slow = st.number_input("Green EMA (Exit)", 5, 100, 26)
    target_points = st.number_input("Option premium target (points)", 5.0, 200.0, 30.0, 5.0)
    max_entry_premium = st.number_input("Maximum ATM option entry premium (₹)", 1.0, 100000.0, 700.0, 25.0)
    st.caption("Entry: EMA 9/26 crossover + immediately previous candle wick break. At +30 option points, lock +10; then trail the highest premium 1:1, one point at a time. Stop never moves down. Green EMA 26 exit remains active.")
    st.divider()
    st.header("Risk controls")
    quantity = st.number_input("Quantity (option units — NOT lots)", 1, 100000, 1)
    st.caption("P&L = premium points × option units. Example: 1 means one option unit, not one lot. Convert lots to units using the selected contract lot size.")
    max_daily_loss = st.number_input("Paper daily loss limit (₹)", 100.0, 1000000.0, 2000.0, 100.0)
    max_trades_day = st.number_input("Maximum trades per day", 1, 100, 5)
    charges = st.number_input("Estimated charges per completed trade (₹)", 0.0, 10000.0, 0.0, 5.0)

st.info("Paper trading only. No broker orders are placed. Historical fetch uses the cash index plus ATM CE and ATM PE only. No futures data is requested. Index timestamps are preserved; option candles are left-joined and may be blank when Groww has no candle.")

# ----------------------------- Data schema -----------------------------
contracts = ["ce_atm", "pe_atm"]
option_fields = ["open", "high", "low", "close", "volume", "oi", "bid", "ask"]
required = ["timestamp", "index_open", "index_high", "index_low", "index_close"]
for contract in contracts:
    required += [f"{contract}_symbol", f"{contract}_strike", f"{contract}_expiry"]
    required += [f"{contract}_{field}" for field in option_fields]

def _load_groww_instrument_master(api_client) -> pd.DataFrame:
    """
    Load Groww's instrument master directly from its documented CSV URL.
    Avoids SDK cache/file writes on read-only hosted Streamlit filesystems.
    """
    csv_url = getattr(api_client, "INSTRUMENT_CSV_URL", None)
    if not csv_url:
        csv_url = getattr(type(api_client), "INSTRUMENT_CSV_URL", None)
    if not csv_url:
        raise RuntimeError(
            "Groww SDK did not expose INSTRUMENT_CSV_URL. "
            "Update it with: python -m pip install --upgrade growwapi"
        )
    try:
        frame = pd.read_csv(csv_url)
    except Exception as exc:
        raise RuntimeError(
            "Could not download Groww instrument master CSV directly. "
            f"Check hosted-app internet access. Details: {type(exc).__name__}: {exc}"
        ) from exc
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        raise RuntimeError("Groww instrument master CSV downloaded but was empty.")
    return frame


def get_available_expiries(api_client, symbol: str):
    """Return current/future option expiries from Groww's latest instrument master."""
    instruments = _load_groww_instrument_master(api_client)
    if not isinstance(instruments, pd.DataFrame) or instruments.empty:
        raise RuntimeError("Groww instrument master is empty.")
    inst = instruments.copy()
    inst.columns = [str(c).strip().lower() for c in inst.columns]
    needed = {"exchange", "segment", "underlying_symbol", "expiry_date", "instrument_type"}
    missing = needed - set(inst.columns)
    if missing:
        raise RuntimeError("Instrument master is missing columns: " + ", ".join(sorted(missing)))
    exchange = "BSE" if symbol == "SENSEX" else "NSE"
    rows = inst[
        (inst["exchange"].astype(str).str.upper() == exchange)
        & (inst["segment"].astype(str).str.upper() == "FNO")
        & (inst["underlying_symbol"].astype(str).str.upper() == symbol)
        & (inst["instrument_type"].astype(str).str.upper().isin(["CE", "PE"]))
    ].copy()
    expiries = pd.to_datetime(rows["expiry_date"].astype(str).str[:10], errors="coerce").dropna()
    today = pd.Timestamp(now_ist().date())
    return sorted({x.strftime("%Y-%m-%d") for x in expiries if x.normalize() >= today})


def get_historical_expiries(api_client, symbol: str, year: int):
    """Return past and current-year F&O expiries from Groww's historical Expiries API."""
    exchange = api_client.EXCHANGE_BSE if symbol == "SENSEX" else api_client.EXCHANGE_NSE
    response = api_client.get_expiries(
        exchange=exchange,
        underlying_symbol=symbol,
        year=int(year),
    )
    payload = _payload_dict(response)
    values = payload.get("expiries", []) if isinstance(payload, dict) else []
    if not values and isinstance(response, dict):
        values = response.get("expiries", [])
    normalized = []
    for value in values or []:
        stamp = pd.to_datetime(str(value)[:10], errors="coerce")
        if not pd.isna(stamp):
            normalized.append(stamp.strftime("%Y-%m-%d"))
    return sorted(set(normalized))


def calculate_indicators(frame: pd.DataFrame) -> pd.DataFrame:
    d = frame.copy()
    d["ema_fast"] = d["index_close"].ewm(span=int(ema_fast), adjust=False).mean()
    d["ema_slow"] = d["index_close"].ewm(span=int(ema_slow), adjust=False).mean()
    # Screenshot-based Blue Plus reconstruction: Orange/Green EMA crossover.
    crossed_up = (d["ema_fast"] > d["ema_slow"]) & (d["ema_fast"].shift(1) <= d["ema_slow"].shift(1))
    crossed_down = (d["ema_fast"] < d["ema_slow"]) & (d["ema_fast"].shift(1) >= d["ema_slow"].shift(1))
    d["bull_cross"] = crossed_up
    d["bear_cross"] = crossed_down
    d["blue_plus_signal"] = crossed_up | crossed_down
    # Direction must come from the EMA crossover, never from whichever wick happens to break first.
    d["call_signal"] = crossed_up
    d["put_signal"] = crossed_down
    # Green EMA 26 touch/cross exits: do not wait for candle close.
    d["call_exit"] = d["index_low"] <= d["ema_slow"]
    d["put_exit"] = d["index_high"] >= d["ema_slow"]
    return d

def pick_contract(row, side: str) -> Optional[str]:
    """Select ATM only, exactly as requested."""
    c = "ce_atm" if side == "CE" else "pe_atm"
    symbol = row.get(f"{c}_symbol")
    opn = row.get(f"{c}_open")
    close_px = row.get(f"{c}_close")
    if pd.notna(symbol) and str(symbol).strip() and str(symbol).lower() != "nan" and pd.notna(opn) and float(opn) > 0 and pd.notna(close_px) and float(close_px) > 0:
        return c
    return None


def signal_for_row(row):
    if bool(row.get("bull_cross", row.get("call_signal", False))):
        return "CE"
    if bool(row.get("bear_cross", row.get("put_signal", False))):
        return "PE"
    return None


def run_backtest(data: pd.DataFrame) -> pd.DataFrame:
    """
    V4: Entry is on the SAME EMA crossover candle, only if that candle's
    directional wick breaks the immediately previous 1-minute candle's wick.
    OHLC limitation: exact intraminute sequence is unknown, so option CLOSE on
    the crossover candle is used as a transparent historical entry proxy.
    """
    results, pos = [], None
    trades_today, daily_realized = {}, {}

    def close_position(p, stamp, px, reason):
        gross = (float(px) - p["entry"]) * int(quantity)
        net = gross - float(charges)
        results.append({
            "Entry time": p["entry_time"], "Exit time": stamp,
            "Symbol": p["symbol"], "Option": p["contract"].upper(),
            "Entry": p["entry"], "Exit": float(px), "Target": p["target"],
            "Quantity": int(quantity), "Gross P&L": gross,
            "Charges": float(charges), "Net P&L": net, "Reason": reason,
            "Entry method": "Crossover-candle option CLOSE (1m OHLC proxy)"
        })
        return net

    for i in range(1, len(data)):
        row, ref = data.iloc[i], data.iloc[i-1]
        stamp = row["timestamp"]
        day = stamp.date()
        trades_today.setdefault(day, 0)
        daily_realized.setdefault(day, 0.0)

        if pos is not None:
            c = pos["contract"]
            if day != pos["day"]:
                prior = data.iloc[:i]
                prior = prior[
                    prior["timestamp"].dt.date.eq(pos["day"])
                    & prior[f"{c}_close"].notna()
                ]
                if not prior.empty:
                    prev_c = prior.iloc[-1]
                    net = close_position(pos, prev_c["timestamp"], float(prev_c[f"{c}_close"]), "End of session")
                    daily_realized[pos["day"]] = daily_realized.get(pos["day"], 0.0) + net
                pos = None
            else:
                vals = [row.get(f"{c}_{f}") for f in ("open", "high", "low", "close")]
                if all(pd.notna(v) and np.isfinite(float(v)) for v in vals):
                    opn, high, low, close_now = map(float, vals)
                    # At +30, lock +10; thereafter SL follows peak premium 1:1 (peak - 20).
                    if high >= pos["entry"] + float(target_points):
                        pos["trail_armed"] = True
                        pos["peak"] = max(float(pos.get("peak", pos["entry"])), high)
                        pos["trail_sl"] = max(float(pos.get("trail_sl", pos["entry"] + 10.0)), pos["peak"] - 20.0)
                    exit_px, reason = None, None
                    if pos.get("trail_armed") and low <= pos["trail_sl"]:
                        exit_px = max(opn, pos["trail_sl"]) if opn < pos["trail_sl"] else opn
                        reason = f"Trailing SL locked at +{pos['trail_sl'] - pos['entry']:.2f}"
                    elif pos["side"] == "CE" and bool(row.get("call_exit", False)):
                        exit_px, reason = close_now, "Index touched/crossed below Green EMA 26"
                    elif pos["side"] == "PE" and bool(row.get("put_exit", False)):
                        exit_px, reason = close_now, "Index touched/crossed above Green EMA 26"
                    if exit_px is not None:
                        net = close_position(pos, stamp, exit_px, reason)
                        daily_realized[pos["day"]] = daily_realized.get(pos["day"], 0.0) + net
                        pos = None

        consecutive_1m = (
            pd.notna(ref["timestamp"]) and pd.notna(stamp)
            and (stamp - ref["timestamp"]) == pd.Timedelta(minutes=1)
        )
        if pos is None and consecutive_1m and is_entry_time_allowed(stamp):
            risk_ok = (
                trades_today[day] < int(max_trades_day)
                and daily_realized[day] > -float(max_daily_loss)
            )
            if risk_ok and bool(row.get("blue_plus_signal", False)):
                side = signal_for_row(row)
                wick_broken = (
                    side == "CE" and float(row["index_high"]) > float(ref["index_high"])
                ) or (
                    side == "PE" and float(row["index_low"]) < float(ref["index_low"])
                )
                if side and wick_broken:
                    c = pick_contract(row, side)
                    if c:
                        entry = float(row[f"{c}_close"])
                        symbol = str(row[f"{c}_symbol"])
                        if (np.isfinite(entry) and 0 < entry <= float(max_entry_premium)
                                and symbol and symbol.lower() != "nan"):
                            pos = {
                                "side": side, "contract": c, "symbol": symbol,
                                "entry": entry, "target": entry + float(target_points),
                                "peak": entry, "trail_sl": entry + 10.0, "trail_armed": False,
                                "entry_time": stamp, "day": day
                            }
                            trades_today[day] += 1

    if pos is not None:
        c = pos["contract"]
        valid_last = data[data[f"{c}_close"].notna()]
        if not valid_last.empty:
            last = valid_last.iloc[-1]
            close_position(pos, last["timestamp"], float(last[f"{c}_close"]), "End of data")
    return pd.DataFrame(results)


def strategy_configurations():
    return [{
        "name": "Blue Plus V4.1.4 – Index Timeline + ATM CE/PE Same-Candle Wick Breakout",
        "description": (
            f"EMA {int(ema_fast)}/{int(ema_slow)} crossover candle only. "
            f"Compare ONLY the immediately previous 1-minute candle: bullish cross + "
            f"current crossover candle HIGH > previous HIGH → ATM CE; bearish cross + "
            f"current crossover candle LOW < previous LOW → ATM PE. "
            f"Historical entry uses crossover-candle option CLOSE as an OHLC proxy; "
            f"live paper uses the tick at which both conditions are met. "
            f"New entries only 09:46–15:15 (inclusive). +{float(target_points):g} points arms +10 locked-profit trailing SL; 1:1 trail thereafter; Green EMA {int(ema_slow)} exit retained."
        )
    }]


def summarize_trades(trades: pd.DataFrame) -> dict:
    """Summarize closed paper trades; drawdown is measured on closed-trade equity."""
    if trades.empty:
        return {
            "Trades": 0, "Win rate": 0.0, "Net P&L": 0.0,
            "Max drawdown": 0.0, "Profit factor": 0.0,
        }
    pnl = pd.to_numeric(trades["Net P&L"], errors="coerce").fillna(0.0)
    equity = pd.concat([pd.Series([0.0]), pnl.cumsum().reset_index(drop=True)], ignore_index=True)
    running_peak = equity.cummax()
    drawdown = equity - running_peak
    gross_profit = float(pnl[pnl > 0].sum())
    gross_loss = float(-pnl[pnl < 0].sum())
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else (float("inf") if gross_profit > 0 else 0.0)
    return {
        "Trades": int(len(trades)),
        "Win rate": float((pnl > 0).sum() / len(pnl) * 100),
        "Net P&L": float(pnl.sum()),
        "Max drawdown": float(abs(drawdown.min())),
        "Profit factor": profit_factor,
    }


def display_backtest_results(data: pd.DataFrame, heading="Paper replay / backtest results"):
    st.subheader(heading)
    st.caption(
        f"Blue Plus EMA crossover + SAME crossover-candle wick break of immediately previous 1-minute candle. "
        f"Historical entry uses crossover-candle option close proxy; +{float(target_points):g} activates +10 locked-profit trailing; Green EMA {int(ema_slow)} backup exit. "
        f"New entries allowed 09:46–15:15 only; daily realized loss cap ₹{max_daily_loss:,.0f}; maximum {int(max_trades_day)} entries/day; charges ₹{charges:,.2f}."
    )
    config = strategy_configurations()[0]
    trades = run_backtest(data)
    summary = summarize_trades(trades)
    st.markdown(f"#### {config['name']}")
    st.caption(config["description"])
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Trades", summary["Trades"])
    m2.metric("Win rate", f"{summary['Win rate']:.1f}%")
    m3.metric("Net P&L", f"₹{summary['Net P&L']:,.2f}")
    m4.metric("Max drawdown", f"₹{summary['Max drawdown']:,.2f}")
    pf = summary["Profit factor"]
    m5.metric("Profit factor", "∞" if math.isinf(pf) else f"{pf:.2f}")
    if trades.empty:
        st.info("No trades matched the Strategy V4 signal and remaining risk controls.")
    else:
        st.dataframe(trades.round(2), use_container_width=True, hide_index=True)
        st.download_button(
            "Download Blue Plus paper trade report",
            trades.to_csv(index=False).encode("utf-8"),
            file_name="blue_plus_paper_trades.csv", mime="text/csv", key=f"download_blue_plus_paper_trades_{heading.lower().replace(chr(32), chr(95))}",
        )
    last = data.iloc[-1]
    st.markdown("#### Latest completed-candle signal")
    st.metric("Signal", signal_for_row(last) or "NO SIGNAL")
    st.markdown("#### Index price and EMA lines")
    st.line_chart(data.set_index("timestamp")[["index_close", "ema_fast", "ema_slow"]].tail(300))


def validate_csv(raw: pd.DataFrame) -> pd.DataFrame:
    raw = raw.copy()
    raw.columns = [str(c).strip().lower() for c in raw.columns]
    optional_columns = [f"{c}_{s}" for c in contracts for s in ("bid", "ask")]
    missing = [c for c in required if c not in raw.columns and c not in optional_columns]
    if missing:
        raise ValueError("Missing CSV columns: " + ", ".join(missing))
    for col in optional_columns:
        if col not in raw.columns:
            raw[col] = np.nan

    raw["timestamp"] = pd.to_datetime(raw["timestamp"], errors="coerce")
    index_numeric = ["index_open", "index_high", "index_low", "index_close"]
    for col in index_numeric:
        raw[col] = pd.to_numeric(raw[col], errors="coerce")
    option_fields_numeric = ("open", "high", "low", "close", "volume", "oi")
    for c in contracts:
        for f in option_fields_numeric:
            raw[f"{c}_{f}"] = pd.to_numeric(raw[f"{c}_{f}"], errors="coerce")

    # Index is the master timeline. Do not drop an index candle because an
    # option contract did not publish a candle for that minute.
    raw = raw.dropna(subset=["timestamp"] + index_numeric)
    raw = raw.sort_values("timestamp").drop_duplicates("timestamp", keep="last").reset_index(drop=True)
    if len(raw) < 30:
        raise ValueError("Upload at least 30 valid index candles.")

    same_day = raw["timestamp"].dt.date.eq(raw["timestamp"].shift(1).dt.date)
    gaps = same_day & raw["timestamp"].diff().ne(pd.Timedelta(minutes=1))
    if gaps.any():
        examples = raw.loc[gaps, "timestamp"].dt.strftime("%Y-%m-%d %H:%M").head(5).tolist()
        raise ValueError(
            f"Index data is incomplete: {int(gaps.sum())} missing-minute gap(s). "
            "Fetch the full 1-minute cash-index candles. First gap-after timestamps: "
            + ", ".join(examples)
        )

    for prefix in ["index"] + contracts:
        cols = [f"{prefix}_{f}" for f in ("open", "high", "low", "close")]
        valid = raw[cols].notna().all(axis=1)
        if prefix != "index":
            partial = raw[cols].notna().any(axis=1) & ~valid
            raw.loc[partial, cols] = np.nan
            valid = raw[cols].notna().all(axis=1)
        if valid.any():
            opn, hi, lo, close = (raw.loc[valid, c] for c in cols)
            if ((hi < lo) | (hi < opn) | (hi < close) | (lo > opn) | (lo > close)).any():
                raise ValueError(f"{prefix}: invalid OHLC candle.")

    usable = False
    for c in contracts:
        if raw[[f"{c}_{f}" for f in ("open", "high", "low", "close")]].notna().all(axis=1).any():
            usable = True
        for f in ("volume", "oi"):
            raw[f"{c}_{f}"] = raw[f"{c}_{f}"].fillna(0)
        for f in ("bid", "ask"):
            raw[f"{c}_{f}"] = pd.to_numeric(raw[f"{c}_{f}"], errors="coerce")
        if (raw[f"{c}_volume"] < 0).any() or (raw[f"{c}_oi"] < 0).any():
            raise ValueError(f"{c}: volume and OI cannot be negative.")
        if (raw[f"{c}_bid"].dropna() < 0).any() or (raw[f"{c}_ask"].dropna() < 0).any():
            raise ValueError(f"{c}: bid/ask cannot be negative.")
        both = raw[f"{c}_bid"].notna() & raw[f"{c}_ask"].notna()
        if (raw.loc[both, f"{c}_ask"] < raw.loc[both, f"{c}_bid"]).any():
            raise ValueError(f"{c}: ask cannot be below bid.")
        if raw[f"{c}_symbol"].astype(str).str.strip().eq("").any():
            raise ValueError(f"{c}: trading symbol cannot be blank.")
    if not usable:
        raise ValueError("No usable ATM option candles found. Check the selected option expiry.")
    return raw

# ----------------------------- Groww historical-data helpers -----------------------------
def _payload_dict(response):
    if isinstance(response, dict) and isinstance(response.get("payload"), dict):
        return response["payload"]
    return response if isinstance(response, dict) else {}


def _candles_frame(response):
    payload = _payload_dict(response)
    candles = payload.get("candles", []) if isinstance(payload, dict) else []
    rows = []
    for candle in candles:
        if not isinstance(candle, (list, tuple)) or len(candle) < 6:
            continue
        # Groww historical candle timestamps are Unix epoch seconds.
        raw_stamp = candle[0]
        if isinstance(raw_stamp, (int, float, np.integer, np.floating)):
            # Groww epoch values are UTC; convert to India market time before
            # applying the 09:46–15:15 session window. Keep timestamps naive
            # after conversion so they align with user-uploaded local CSV data.
            stamp = pd.to_datetime(raw_stamp, unit="s", utc=True, errors="coerce")
            if pd.notna(stamp):
                stamp = stamp.tz_convert(IST).tz_localize(None)
        else:
            stamp = pd.to_datetime(raw_stamp, errors="coerce")
            if pd.notna(stamp) and getattr(stamp, "tzinfo", None) is not None:
                stamp = stamp.tz_convert(IST).tz_localize(None)
        if pd.isna(stamp):
            continue
        rows.append({
            "timestamp": stamp,
            "open": pd.to_numeric(candle[1], errors="coerce"),
            "high": pd.to_numeric(candle[2], errors="coerce"),
            "low": pd.to_numeric(candle[3], errors="coerce"),
            "close": pd.to_numeric(candle[4], errors="coerce"),
            "volume": pd.to_numeric(candle[5], errors="coerce"),
            "oi": pd.to_numeric(candle[6], errors="coerce") if len(candle) > 6 and candle[6] is not None else 0,
        })
    return pd.DataFrame(rows).dropna(subset=["timestamp", "open", "high", "low", "close"])


def fetch_groww_paper_csv(api_client, symbol, expiry_date, start_dt, end_dt, interval_label):
    exchange = api_client.EXCHANGE_BSE if symbol == "SENSEX" else api_client.EXCHANGE_NSE
    exchange_code = "BSE" if symbol == "SENSEX" else "NSE"
    interval_names = {
        "1 minute": "CANDLE_INTERVAL_MIN_1",
        "5 minutes": "CANDLE_INTERVAL_MIN_5",
        "15 minutes": "CANDLE_INTERVAL_MIN_15",
        "30 minutes": "CANDLE_INTERVAL_MIN_30",
    }
    interval_constant = interval_names[interval_label]
    candle_interval = getattr(api_client, interval_constant, None)
    if candle_interval is None:
        raise RuntimeError(f"Your installed Groww SDK does not expose {interval_constant}. Upgrade growwapi and retry.")

    index_response = api_client.get_historical_candles(
        exchange=exchange, segment=api_client.SEGMENT_CASH,
        groww_symbol=f"{exchange_code}-{symbol}",
        start_time=start_dt.strftime("%Y-%m-%d %H:%M:%S"),
        end_time=end_dt.strftime("%Y-%m-%d %H:%M:%S"),
        candle_interval=candle_interval,
    )
    index_df = _candles_frame(index_response)
    if index_df.empty:
        raise RuntimeError("Groww returned no cash-index candles.")
    index_df = index_df.sort_values("timestamp").drop_duplicates("timestamp", keep="last").reset_index(drop=True)

    raw_response = api_client.get_contracts(exchange=exchange, underlying_symbol=symbol, expiry_date=expiry_date)
    payload = _payload_dict(raw_response)
    if isinstance(payload, dict):
        symbols = payload.get("contracts")
        if symbols is None and isinstance(payload.get("data"), dict):
            symbols = payload["data"].get("contracts")
    else:
        symbols = None
    if symbols is None:
        symbols = getattr(raw_response, "contracts", None)
    if symbols is None and isinstance(raw_response, (list, tuple)):
        symbols = raw_response

    normalized = []
    for item in symbols or []:
        if isinstance(item, str):
            normalized.append(item)
        elif isinstance(item, dict):
            value = item.get("groww_symbol") or item.get("symbol") or item.get("trading_symbol")
            if value:
                normalized.append(str(value))
        else:
            value = getattr(item, "groww_symbol", None) or getattr(item, "symbol", None) or getattr(item, "trading_symbol", None)
            if value:
                normalized.append(str(value))

    import re as _re
    parsed = []
    for sym in normalized:
        match = _re.search(r"-(\d+(?:\.\d+)?)-(CE|PE)$", sym, flags=_re.IGNORECASE)
        if match:
            parsed.append((float(match.group(1)), match.group(2).upper(), sym))
    ce = [x for x in parsed if x[1] == "CE"]
    pe = [x for x in parsed if x[1] == "PE"]
    if not ce or not pe:
        raise RuntimeError(f"Insufficient option contracts for {symbol}: {len(ce)} CE and {len(pe)} PE.")

    spot = float(index_df.iloc[-1]["close"])
    ce_atm = min(ce, key=lambda x: abs(x[0] - spot))
    pe_atm = min(pe, key=lambda x: abs(x[0] - spot))
    chosen = {"ce_atm": ce_atm, "pe_atm": pe_atm}
    atm = {"CE": ce_atm[0], "PE": pe_atm[0]}

    # Keep every cash-index timestamp. Option candle gaps stay blank.
    merged = index_df.rename(columns={k: f"index_{k}" for k in ("open", "high", "low", "close", "volume")})
    for key, (strike, side, groww_symbol) in chosen.items():
        response = api_client.get_historical_candles(
            exchange=exchange, segment=api_client.SEGMENT_FNO, groww_symbol=groww_symbol,
            start_time=start_dt.strftime("%Y-%m-%d %H:%M:%S"),
            end_time=end_dt.strftime("%Y-%m-%d %H:%M:%S"),
            candle_interval=candle_interval,
        )
        opt = _candles_frame(response)
        if opt.empty:
            opt = pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume", "oi"])
        opt = opt.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
        opt = opt.rename(columns={
            "open": f"{key}_open", "high": f"{key}_high", "low": f"{key}_low",
            "close": f"{key}_close", "volume": f"{key}_volume", "oi": f"{key}_oi",
        })
        merged = merged.merge(opt, on="timestamp", how="left", validate="one_to_one")
        merged[f"{key}_symbol"] = groww_symbol
        merged[f"{key}_strike"] = strike
        merged[f"{key}_expiry"] = expiry_date
        merged[f"{key}_bid"] = np.nan
        merged[f"{key}_ask"] = np.nan

    return merged.sort_values("timestamp").reset_index(drop=True)[required], chosen, atm


# ----------------------------- V4.1.4 automatic market classifier -----------------------------
def _market_regime(candles):
    """Return TREND or CONSOLIDATION from completed index candles only.
    A 3-of-4 score combines ADX, ATR compression, EMA slope and candle overlap.
    This is a configurable heuristic, not a guarantee of market regime.
    """
    if len(candles) < 30:
        return "UNKNOWN", {"score": 0, "adx": None, "atr_ratio": None, "ema_slope_pct": None, "overlap": None}
    d = pd.DataFrame(candles[-40:]).copy()
    h, l, c = (pd.to_numeric(d[k], errors="coerce") for k in ("high", "low", "close"))
    pc = c.shift(1)
    tr = pd.concat([(h-l), (h-pc).abs(), (l-pc).abs()], axis=1).max(axis=1)
    up, down = h.diff(), -l.diff()
    plus_dm = up.where((up > down) & (up > 0), 0.0)
    minus_dm = down.where((down > up) & (down > 0), 0.0)
    atr14 = tr.rolling(14).mean()
    pdi = 100 * plus_dm.rolling(14).mean() / atr14.replace(0, np.nan)
    mdi = 100 * minus_dm.rolling(14).mean() / atr14.replace(0, np.nan)
    dx = 100 * (pdi-mdi).abs() / (pdi+mdi).replace(0, np.nan)
    adx = float(dx.rolling(14).mean().iloc[-1]) if len(dx) >= 28 and pd.notna(dx.rolling(14).mean().iloc[-1]) else 100.0
    atr_now = float(atr14.iloc[-1]) if pd.notna(atr14.iloc[-1]) else float('inf')
    atr_base = float(atr14.tail(20).median()) if atr14.tail(20).notna().any() else float('inf')
    atr_ratio = atr_now / atr_base if atr_base > 0 and np.isfinite(atr_base) else 1.0
    ema26 = c.ewm(span=int(ema_slow), adjust=False).mean()
    denom = max(abs(float(c.iloc[-1])), 1.0)
    slope_pct = abs(float(ema26.iloc[-1] - ema26.iloc[-6])) / denom * 100 if len(ema26) >= 6 else 999.0
    prev_hi, prev_lo = h.shift(1), l.shift(1)
    overlap = float(((h.tail(12).combine(prev_hi.tail(12), min) - l.tail(12).combine(prev_lo.tail(12), max)).clip(lower=0).sum()) / max(float((h.tail(12)-l.tail(12)).sum()), 1e-9))
    checks = [adx < 18.0, atr_ratio < 0.90, slope_pct < 0.035, overlap > 0.45]
    score = int(sum(checks))
    regime = "CONSOLIDATION" if score >= 3 else "TREND"
    return regime, {"score": score, "adx": adx, "atr_ratio": atr_ratio, "ema_slope_pct": slope_pct, "overlap": overlap}


def _paper_close_position(live_state, pos, px, now, reason):
    gross = (float(px) - float(pos["entry"])) * int(quantity)
    net = gross - float(charges)
    live_state.setdefault("trades", []).append({
        "Entry time": pos["entry_time"], "Exit time": now,
        "Side": pos["side"], "Symbol": pos["symbol"], "Entry": pos["entry"],
        "Exit": float(px), "Target": pos["target"], "Quantity": int(quantity),
        "Gross P&L": gross, "Charges": float(charges), "Net P&L": net, "Reason": reason,
        "Entry method": pos.get("entry_method", "Normal Blue Plus")
    })
    live_state["realized_today"] = float(live_state.get("realized_today", 0.0)) + net
    live_state["position"] = None


# ----------------------------- Groww live-feed helpers -----------------------------
def _nested_lookup(payload, exchange, segment, token, price_key):
    """Safely read a token price from GrowwFeed's nested response."""
    try:
        return float(payload[exchange][segment][str(token)][price_key])
    except Exception:
        return None


def _extract_index_value(payload, exchange, token):
    try:
        return float(payload[exchange]["CASH"][str(token)]["value"])
    except Exception:
        return None


def _live_ema(candles, span):
    if len(candles) < int(span):
        return None
    values = pd.Series([x["close"] for x in candles], dtype="float64")
    return float(values.ewm(span=int(span), adjust=False).mean().iloc[-1])


def _start_groww_live_paper(api_client, symbol, expiry_text):
    if GrowwFeed is None:
        raise RuntimeError("GrowwFeed import is unavailable. Run: python -m pip install --upgrade growwapi")
    instruments = _load_groww_instrument_master(api_client)
    if not isinstance(instruments, pd.DataFrame) or instruments.empty:
        raise RuntimeError("Groww instrument master was empty.")
    inst = instruments.copy()
    inst.columns = [str(c).strip().lower() for c in inst.columns]
    inst["exchange"] = inst["exchange"].astype(str).str.upper()
    inst["segment"] = inst["segment"].astype(str).str.upper()
    inst["underlying_symbol"] = inst.get("underlying_symbol", "").astype(str).str.upper()
    inst["expiry_date"] = inst.get("expiry_date", "").astype(str).str[:10]
    inst["instrument_type"] = inst.get("instrument_type", "").astype(str).str.upper()
    inst["strike_price"] = pd.to_numeric(inst.get("strike_price"), errors="coerce")
    inst["exchange_token"] = inst["exchange_token"].astype(str)

    exchange = "BSE" if symbol == "SENSEX" else "NSE"
    # Groww's documented BSE index feed token for SENSEX is "1".
    index_token = "1" if symbol == "SENSEX" else symbol
    if symbol != "SENSEX":
        idx_rows = inst[
            (inst["exchange"] == exchange) & (inst["segment"] == "CASH")
            & (inst["trading_symbol"].astype(str).str.upper() == symbol)
        ]
        if not idx_rows.empty:
            index_token = str(idx_rows.iloc[0]["exchange_token"])

    option_rows = inst[
        (inst["exchange"] == exchange) & (inst["segment"] == "FNO")
        & (inst["underlying_symbol"] == symbol)
        & (inst["expiry_date"] == expiry_text)
        & (inst["instrument_type"].isin(["CE", "PE"]))
    ].copy()
    if option_rows.empty:
        raise RuntimeError(f"No {symbol} option contracts found for expiry {expiry_text}. Check the expiry date.")

    # ATM CE and ATM PE only. This strategy does not use ITM or futures.
    quote = api_client.get_quote(
        exchange=api_client.EXCHANGE_BSE if exchange == "BSE" else api_client.EXCHANGE_NSE,
        segment=api_client.SEGMENT_CASH,
        trading_symbol=symbol,
    )
    spot = float(quote.get("last_price") or quote.get("ltp") or quote.get("close"))
    selected = {}
    for side in ("CE", "PE"):
        side_rows = option_rows[option_rows["instrument_type"] == side].copy()
        side_rows = side_rows.dropna(subset=["strike_price"])
        if side_rows.empty:
            raise RuntimeError(f"No {side} instruments were found for {symbol} {expiry_text}.")
        atm_strike = float(side_rows.iloc[(side_rows["strike_price"] - spot).abs().argmin()]["strike_price"])
        atm_row = side_rows[side_rows["strike_price"] == atm_strike].iloc[0]
        selected[f"{side}_ATM"] = {
            "exchange_token": str(atm_row["exchange_token"]),
            "trading_symbol": str(atm_row["trading_symbol"]),
            "strike": atm_strike,
        }

    feed = GrowwFeed(api_client)
    feed.subscribe_index_value([{
        "exchange": exchange, "segment": "CASH", "exchange_token": str(index_token)
    }])
    option_subs = []
    for item in selected.values():
        option_subs.append({
            "exchange": exchange, "segment": "FNO",
            "exchange_token": item["exchange_token"]
        })
    feed.subscribe_ltp(option_subs)

    # Warm EMA using recent completed one-minute index candles.
    from datetime import timedelta
    now = now_ist()
    start = now - timedelta(days=3)
    interval = getattr(api_client, "CANDLE_INTERVAL_MIN_1", None)
    history = []
    if interval is not None:
        try:
            hist_resp = api_client.get_historical_candles(
                exchange=api_client.EXCHANGE_BSE if exchange == "BSE" else api_client.EXCHANGE_NSE,
                segment=api_client.SEGMENT_CASH,
                groww_symbol=f"{exchange}-{symbol}",
                start_time=start.strftime("%Y-%m-%d %H:%M:%S"),
                end_time=now.strftime("%Y-%m-%d %H:%M:%S"),
                candle_interval=interval,
            )
            hist_df = _candles_frame(hist_resp)
            current_minute = pd.Timestamp(now).floor("min")
            hist_df = hist_df[pd.to_datetime(hist_df["timestamp"]).dt.floor("min") < current_minute]
            history = [
                {"minute": pd.Timestamp(r.timestamp).floor("min"),
                 "open": float(r.open), "high": float(r.high),
                 "low": float(r.low), "close": float(r.close)}
                for r in hist_df.tail(300).itertuples()
            ]
        except Exception:
            history = []
    if len(history) < int(ema_slow):
        raise RuntimeError(
            f"Need at least {int(ema_slow)} completed one-minute index candles to initialize EMA 26; "
            "Groww historical warm-up did not return enough candles. No paper trading was started."
        )

    hist_closes = pd.Series([x["close"] for x in history], dtype="float64")
    warm_ema_fast = float(hist_closes.ewm(span=int(ema_fast), adjust=False).mean().iloc[-1])
    warm_ema_slow = float(hist_closes.ewm(span=int(ema_slow), adjust=False).mean().iloc[-1])
    return {
        "feed": feed, "exchange": exchange, "index_token": str(index_token),
        "selected": selected, "history": history, "current_candle": None,
        "position": None, "trades": [], "pending_side": None,
        "pending_breakout": None, "pending_signal": None, "signal_log": [],
        "market_regime": "UNKNOWN", "regime_metrics": {}, "last_processed_minute": None,
        "last_ema_fast": warm_ema_fast, "last_ema_slow": warm_ema_slow,
        "triggered_minute": None,
        "last_tick_time": None, "started_at": now_ist(),
        "spot_at_start": spot, "last_index": None, "last_options": {},
        "last_error": None, "active": True, "subscriptions": option_subs,
        "index_subscription": [{"exchange": exchange, "segment": "CASH", "exchange_token": str(index_token)}],
        "trades_today": 0, "realized_today": 0.0,
    }


def _groww_live_tick(live_state):
    """V4.1.4 paper-only live engine: immediate same-crossover-candle wick-break entry only; no pullback."""
    feed = live_state["feed"]
    index_payload = feed.get_index_value()
    option_payload = feed.get_ltp()
    index_price = _extract_index_value(index_payload, live_state["exchange"], live_state["index_token"])
    if index_price is None or not np.isfinite(index_price) or index_price <= 0:
        raise RuntimeError("No fresh SENSEX index tick received from Groww Feed.")
    option_prices = {}
    for key, item in live_state["selected"].items():
        px = _nested_lookup(option_payload, live_state["exchange"], "FNO", item["exchange_token"], "ltp")
        if px is not None and np.isfinite(px) and px > 0:
            option_prices[key] = px
    if not option_prices:
        raise RuntimeError("No option LTP received. Check Groww F&O feed permission and market hours.")

    now = now_ist()
    minute = pd.Timestamp(now).floor("min")
    candle = live_state.get("current_candle")
    completed = None
    if candle is None:
        live_state["current_candle"] = {"minute": minute, "open": index_price, "high": index_price, "low": index_price, "close": index_price}
    elif minute == candle["minute"]:
        candle["high"] = max(candle["high"], index_price)
        candle["low"] = min(candle["low"], index_price)
        candle["close"] = index_price
    else:
        completed = candle.copy()
        live_state["history"].append(completed)
        live_state["history"] = live_state["history"][-500:]
        live_state["current_candle"] = {"minute": minute, "open": index_price, "high": index_price, "low": index_price, "close": index_price}

    hist = live_state.get("history", [])
    if completed is not None and len(hist) >= int(ema_slow) + 1:
        closes = pd.Series([x["close"] for x in hist], dtype="float64")
        fasts = closes.ewm(span=int(ema_fast), adjust=False).mean()
        slows = closes.ewm(span=int(ema_slow), adjust=False).mean()
        live_state["last_ema_fast"] = float(fasts.iloc[-1])
        live_state["last_ema_slow"] = float(slows.iloc[-1])
        regime, metrics = _market_regime(hist)
        live_state["market_regime"], live_state["regime_metrics"] = regime, metrics

        # Existing open position: EMA26 index touch is a hard stop in BOTH entry modes.
        pos = live_state.get("position")
        if pos is not None:
            ema26 = float(live_state.get("last_ema_slow"))
            touched = (pos["side"] == "CE" and float(completed["low"]) <= ema26) or (pos["side"] == "PE" and float(completed["high"]) >= ema26)
            if touched:
                key = pos["contract_key"]
                px = option_prices.get(key, pos.get("last_option_ltp", pos["entry"]))
                _paper_close_position(live_state, pos, px, now, "SENSEX Index EMA 26 touch – Stop Loss")



    # Detect intraminute EMA crossover and enter on the SAME candle's prior-wick break.
    # No consolidation filter, pending signal, pullback, or second-chance entry is used.
    hist = live_state.get("history", [])
    current = live_state.get("current_candle")
    if current is not None and hist and live_state.get("position") is None:
        ref = hist[-1]  # immediately preceding completed 1-minute candle
        prev_fast, prev_slow = live_state.get("last_ema_fast"), live_state.get("last_ema_slow")
        if prev_fast is not None and prev_slow is not None:
            af, ass = 2.0/(int(ema_fast)+1.0), 2.0/(int(ema_slow)+1.0)
            pf = af*index_price + (1-af)*float(prev_fast)
            ps = ass*index_price + (1-ass)*float(prev_slow)
            if current.get("cross_side") is None:
                if float(prev_fast) <= float(prev_slow) and pf > ps:
                    current["cross_side"] = "CE"
                elif float(prev_fast) >= float(prev_slow) and pf < ps:
                    current["cross_side"] = "PE"
                if current.get("cross_side"):
                    live_state.setdefault("signal_log", []).append({
                        "Time": current["minute"], "Signal": current["cross_side"],
                        "Decision": "EMA 9/26 crossover detected on developing candle; watching only this candle for prior-wick break"
                    })

            side = current.get("cross_side")
            same_minute = live_state.get("triggered_minute") != current["minute"]
            within_session = is_entry_time_allowed(now)
            risk_ok = live_state.get("trades_today", 0) < int(max_trades_day) and live_state.get("realized_today", 0.0) > -float(max_daily_loss)
            wick_broken = (side == "CE" and index_price > float(ref["high"])) or (side == "PE" and index_price < float(ref["low"]))
            should_enter = bool(side and same_minute and wick_broken)
            key = f"{side}_ATM" if side else None
            entry_price = option_prices.get(key) if should_enter and key else None
            premium_ok = entry_price is not None and np.isfinite(float(entry_price)) and 0 < float(entry_price) <= float(max_entry_premium)
            if should_enter and within_session and risk_ok and premium_ok:
                item = live_state["selected"].get(key)
                if item:
                    live_state["position"] = {
                        "side": side, "contract_key": key, "symbol": item["trading_symbol"],
                        "entry": float(entry_price), "target": float(entry_price)+float(target_points),
                        "peak": float(entry_price), "trail_sl": float(entry_price)+10.0,
                        "trail_armed": False, "entry_time": now, "entry_index": index_price,
                        "entry_method": "Immediate same-crossover-candle previous-wick breakout",
                        "last_option_ltp": float(entry_price)
                    }
                    live_state["trades_today"] += 1
                    live_state["triggered_minute"] = current["minute"]
                    live_state["pending_signal"] = None
                    live_state.setdefault("signal_log", []).append({
                        "Time": now, "Signal": side,
                        "Decision": f"PAPER ENTRY – immediate prior-wick break on crossover candle – {key} @ {entry_price:.2f}"
                    })
            elif should_enter and (not within_session or not risk_ok or not premium_ok):
                reason = "Outside entry window" if not within_session else ("Daily risk/trade limit" if not risk_ok else "Option LTP missing or premium cap exceeded")
                live_state.setdefault("signal_log", []).append({"Time": now, "Signal": side, "Decision": f"Entry blocked: {reason}"})

    # Manage position on every fresh tick: option premium trailing + index EMA26 touch.
    pos = live_state.get("position")
    if pos:
        key = pos["contract_key"]
        px = option_prices.get(key)
        if px is not None:
            pos["last_option_ltp"] = float(px)
            if px >= pos["entry"] + float(target_points):
                pos["trail_armed"] = True
            if pos.get("trail_armed"):
                pos["peak"] = max(float(pos.get("peak", pos["entry"])), float(px))
                pos["trail_sl"] = max(float(pos["entry"])+10.0, float(pos["peak"])-20.0)
                if px <= pos["trail_sl"]:
                    _paper_close_position(live_state, pos, px, now, f"Option trailing SL – locked +{pos['trail_sl']-pos['entry']:.2f}")
        if live_state.get("position") is not None:
            pos = live_state["position"]
            ema26 = live_state.get("last_ema_slow")
            touched = ema26 is not None and ((pos["side"] == "CE" and index_price <= float(ema26)) or (pos["side"] == "PE" and index_price >= float(ema26)))
            if touched:
                px = option_prices.get(pos["contract_key"], pos.get("last_option_ltp", pos["entry"]))
                _paper_close_position(live_state, pos, px, now, "SENSEX Index EMA 26 touch – Stop Loss")

    live_state["signal_log"] = live_state.get("signal_log", [])[-100:]
    live_state["last_tick_time"] = now
    live_state["last_index"] = index_price
    live_state["last_options"] = option_prices
    live_state["last_error"] = None
    return index_price, option_prices


# ----------------------------- Dashboard -----------------------------
tabs = st.tabs(["Dashboard", "Paper replay / Backtest", "Groww API setup", "Risk & safety", "AUTO LIVE PAPER"])
with tabs[0]:
    st.subheader("Trading dashboard")
    c1, c2, c3 = st.columns(3)
    c1.metric("Selected underlying", underlying)
    c2.metric("Mode", mode)
    c3.metric("Execution", "Paper only – live orders disabled")
    st.write("Use **Paper replay / Backtest** to upload synchronized historical candles. That tab currently replays the V4.1.4 baseline entry logic; V4.1.4 consolidation second-chance logic is implemented in AUTO LIVE PAPER only. The Groww API tab is read-only for account verification, option-chain snapshots and historical data retrieval.")
    st.warning("AUTO LIVE PAPER uses the Groww Feed for simulated live ticks; the historical replay tab is a V4.1.4 baseline and does not backtest the V4.1.4 consolidation second-chance logic. No broker orders are sent.")

with tabs[1]:
    st.subheader("Run a paper replay or historical backtest")
    st.write("Upload complete synchronized 1-minute historical candles. V4.1.4 enters on the SAME EMA crossover candle only when its live/high-low range breaks the immediately previous 1-minute candle wick; no pullback; paper only, no real orders.")
    st.info("CSV must contain complete synchronized 1-minute index candles and option candles. ATM CE/PE are required for this V4 entry. Missing minutes are skipped for signal entry; a later CSV row is NEVER treated as the immediately previous 1-minute candle.")
    st.download_button("Download CSV column template", data=(",".join(required) + "\n").encode("utf-8"), file_name="groww_paper_csv_template.csv", mime="text/csv")
    st.caption("V4.1.4: EMA crossover and previous-candle wick break must happen on the SAME 1-minute candle. CALL: current crossover candle high > immediately previous candle high. PUT: current crossover candle low < immediately previous candle low. Historical entry uses same-candle option CLOSE as an OHLC proxy; live paper enters on the live tick that breaks the wick. No pullback or second-chance entry. At +30 option points, lock +10 and trail peak premium 1:1. Green EMA 26 backup exit. Paper only.")
    sample_header = ",".join(required)
    with st.expander("Required CSV columns"):
        st.code(sample_header, language="text")
    uploaded = st.file_uploader("Choose market-data CSV", type=["csv"], key="csv_upload")
    if uploaded:
        try:
            raw = validate_csv(pd.read_csv(uploaded))
            gaps = raw["timestamp"].diff().dropna()
            gap_rows = int((gaps != pd.Timedelta(minutes=1)).sum())
            if gap_rows:
                st.warning(
                    f"Data quality warning: {gap_rows} timestamp gaps are not exactly 1 minute. "
                    "V4 will NOT use a later row as the immediately previous 1-minute candle; "
                    "signals at gap boundaries are skipped. For a reliable full-day backtest, upload every 1-minute candle."
                )
            data = calculate_indicators(raw)
            last = data.iloc[-1]
            a, b, c = st.columns(3)
            a.metric("EMA fast", f'{last["ema_fast"]:.2f}')
            b.metric("EMA slow", f'{last["ema_slow"]:.2f}')
            c.metric("Blue Plus Signal", "CALL" if bool(last["call_signal"]) else ("PUT" if bool(last["put_signal"]) else "NO SIGNAL"))
            display_backtest_results(data)
            with st.expander("Validated input preview"):
                st.dataframe(raw.tail(20), use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(str(exc))

with tabs[2]:
    st.subheader("Groww API integration")
    st.write("Connect your existing Groww access token for read-only account verification and live option-chain data. This build does not place, modify, or cancel orders.")
    st.warning("Never share your access token in chat or screenshots. Enter it only in this password field. Groww access tokens expire daily at 6:00 AM, so generate a fresh token when required.")

    if GrowwAPI is None:
        st.error("Groww SDK is not installed in this Python environment. In the activated .venv terminal run: python -m pip install --upgrade growwapi")
    else:
        token_input = st.text_input("Groww API access token", type="password", key="groww_access_token_input")
        if st.button("Connect and verify Groww API", type="primary"):
            if not token_input.strip():
                st.error("Enter the access token first.")
            else:
                try:
                    client = GrowwAPI(token_input.strip())
                    # Verify the token with a read-only profile request.
                    profile = client.get_user_profile()
                    st.session_state["groww_api_client"] = client
                    st.session_state["groww_api_connected"] = True
                    st.session_state["groww_profile"] = profile
                    st.success("Groww API authentication successful.")
                except Exception as exc:
                    st.session_state["groww_api_connected"] = False
                    st.session_state.pop("groww_api_client", None)
                    st.error(f"Groww API connection failed: {exc}")

        if st.session_state.get("groww_api_connected"):
            st.success("Connected to Groww API (read-only features in this build).")
            with st.expander("Verified account profile"):
                st.json(st.session_state.get("groww_profile", {}))

            st.markdown("#### Live option-chain snapshot")
            oc1, oc2 = st.columns(2)
            with oc1:
                oc_underlying = st.selectbox("Underlying", ["NIFTY", "BANKNIFTY", "SENSEX"], key="api_oc_underlying")
            with oc2:
                try:
                    oc_expiries = get_available_expiries(st.session_state["groww_api_client"], oc_underlying)
                    oc_expiry = st.selectbox("Available expiry (auto from Groww)", oc_expiries, index=0 if oc_expiries else None, key="api_oc_expiry_select") if oc_expiries else ""
                    if not oc_expiries:
                        st.warning("No current/future expiry found in Groww instrument master.")
                except Exception as expiry_exc:
                    oc_expiry = ""
                    st.warning(f"Could not refresh expiry list: {expiry_exc}")
            if st.button("Fetch live option chain", disabled=not bool(oc_expiry)):
                try:
                    from datetime import datetime as _dt
                    _dt.strptime(oc_expiry.strip(), "%Y-%m-%d")
                    api_client = st.session_state["groww_api_client"]
                    exchange = api_client.EXCHANGE_BSE if oc_underlying == "SENSEX" else api_client.EXCHANGE_NSE
                    chain = api_client.get_option_chain(
                        exchange=exchange,
                        underlying=oc_underlying,
                        expiry_date=oc_expiry.strip(),
                    )
                    strikes = chain.get("strikes", {}) if isinstance(chain, dict) else {}
                    rows = []
                    for strike, sides in strikes.items():
                        for option_side in ("CE", "PE"):
                            item = sides.get(option_side, {}) if isinstance(sides, dict) else {}
                            if item:
                                greeks = item.get("greeks", {}) or {}
                                rows.append({
                                    "Strike": strike,
                                    "Option": option_side,
                                    "Trading symbol": item.get("trading_symbol"),
                                    "LTP": item.get("ltp"),
                                    "Volume": item.get("volume"),
                                    "Open interest": item.get("open_interest"),
                                    "IV": greeks.get("iv"),
                                    "Delta": greeks.get("delta"),
                                })
                    if rows:
                        st.metric("Underlying LTP", f"₹{float(chain.get('underlying_ltp', 0)):,.2f}")
                        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                    else:
                        st.warning("No option-chain rows were returned. Check the underlying, expiry date and F&O permissions.")
                except ValueError:
                    st.error("Enter expiry in YYYY-MM-DD format.")
                except Exception as exc:
                    st.error(f"Option-chain request failed: {exc}")

            st.markdown("#### Automatic historical data → Paper CSV")
            st.caption("Fetches cash-index candles as the master timeline plus ATM CE and ATM PE option candles. No futures contract is requested. Missing option candles remain blank and do not remove index timestamps.")
            fetch_underlying = st.selectbox(
                "Underlying for CSV", ["NIFTY", "BANKNIFTY", "SENSEX"],
                index=["NIFTY", "BANKNIFTY", "SENSEX"].index(underlying),
                key="auto_csv_underlying",
            )
            expiry_source = st.radio(
                "Expiry dates",
                ["Historical dates from Groww", "Current instrument list", "Enter date manually"],
                horizontal=True,
                key="auto_csv_expiry_source",
            )
            if expiry_source == "Historical dates from Groww":
                expiry_year = st.selectbox(
                    "Expiry year", list(range(now_ist().date().year, 2019, -1)),
                    index=0, key="auto_csv_expiry_year",
                )
                try:
                    csv_expiries = get_historical_expiries(
                        st.session_state["groww_api_client"], fetch_underlying, expiry_year
                    )
                    fetch_expiry = st.selectbox(
                        "Historical expiry (Groww API)", csv_expiries,
                        index=max(0, len(csv_expiries) - 1) if csv_expiries else None,
                        key="auto_csv_historical_expiry_select",
                    ) if csv_expiries else ""
                    if not csv_expiries:
                        st.warning(f"Groww returned no expiries for {fetch_underlying} in {expiry_year}.")
                except Exception as expiry_exc:
                    fetch_expiry = ""
                    st.error(f"Could not load historical expiries from Groww: {expiry_exc}")
            elif expiry_source == "Current instrument list":
                try:
                    csv_expiries = get_available_expiries(st.session_state["groww_api_client"], fetch_underlying)
                except Exception as expiry_exc:
                    csv_expiries = []
                    st.warning(f"Could not refresh current expiry list: {expiry_exc}")
                fetch_expiry = st.selectbox(
                    "Current/future expiry", csv_expiries,
                    index=0 if csv_expiries else None,
                    key="auto_csv_expiry_select",
                ) if csv_expiries else ""
                if not csv_expiries:
                    st.warning("No current/future expiry found in the current instrument list.")
            else:
                fetch_expiry = st.text_input(
                    "Historical option expiry (YYYY-MM-DD)",
                    placeholder="Enter expired contract date",
                    key="auto_csv_expiry_manual",
                )
            with st.form("groww_auto_csv_form"):
                date_cols = st.columns(2)
                with date_cols[0]:
                    fetch_start = st.date_input("Start date", value=date.fromordinal(now_ist().date().toordinal() - 1))
                with date_cols[1]:
                    fetch_end = st.date_input("End date", value=date.fromordinal(now_ist().date().toordinal() - 1))
                fetch_interval = st.selectbox("Candle interval", ["1 minute", "5 minutes", "15 minutes", "30 minutes"], index=0)
                fetch_submit = st.form_submit_button("Fetch Groww data and build CSV", type="primary", disabled=not bool(fetch_expiry))
            if fetch_submit:
                try:
                    from datetime import datetime as _datetime, time as _time
                    _datetime.strptime(fetch_expiry.strip(), "%Y-%m-%d")
                    if fetch_start > fetch_end:
                        raise ValueError("Start date cannot be after end date.")
                    max_days = {"1 minute": 30, "5 minutes": 30, "15 minutes": 90, "30 minutes": 90}[fetch_interval]
                    if (fetch_end - fetch_start).days + 1 > max_days:
                        raise ValueError(f"For {fetch_interval}, keep the requested range within {max_days} days per Groww backtesting API limits.")
                    start_dt = _datetime.combine(fetch_start, _time(9, 15))
                    end_dt = _datetime.combine(fetch_end, _time(15, 30))
                    with st.spinner("Fetching cash index and ATM CE/PE options only (no futures)..."):
                        auto_df, chosen, atm = fetch_groww_paper_csv(
                            st.session_state["groww_api_client"], fetch_underlying,
                            fetch_expiry.strip(), start_dt, end_dt, fetch_interval
                        )
                    csv_bytes = auto_df.to_csv(index=False).encode("utf-8")
                    st.session_state["groww_auto_csv_bytes"] = csv_bytes
                    st.session_state["groww_auto_csv_name"] = f"{fetch_underlying.lower()}_{fetch_start}_{fetch_end}_paper.csv"
                    st.success(f"Fetched {len(auto_df)} cash-index timeline rows. ATM reference strikes: {atm}.")
                    missing_ce = int(auto_df["ce_atm_close"].isna().sum())
                    missing_pe = int(auto_df["pe_atm_close"].isna().sum())
                    st.caption(
                        f"Option candles missing (not removed from index timeline): "
                        f"ATM CE {missing_ce}; ATM PE {missing_pe}. "
                        "Check the index timestamps before running a backtest."
                    )
                    st.write({key: value[2] for key, value in chosen.items()})
                    st.dataframe(auto_df.head(10), use_container_width=True, hide_index=True)
                except ValueError as exc:
                    st.error(str(exc))
                except Exception as exc:
                    st.error(
                        f"Automatic Groww data fetch failed "
                        f"({type(exc).__name__}): {exc!r}"
                    )
                    with st.expander("Technical error details"):
                        import traceback
                        st.code(traceback.format_exc(), language="text")
            if st.session_state.get("groww_auto_csv_bytes"):
                st.download_button(
                    "Download generated paper CSV",
                    data=st.session_state["groww_auto_csv_bytes"],
                    file_name=st.session_state.get("groww_auto_csv_name", "groww_paper_data.csv"),
                    mime="text/csv",
                )
                if st.button("Run paper backtest on generated CSV"):
                    try:
                        generated_raw = validate_csv(pd.read_csv(pd.io.common.BytesIO(st.session_state["groww_auto_csv_bytes"])))
                        generated_data = calculate_indicators(generated_raw)
                        st.metric("Synchronized candles", len(generated_data))
                        display_backtest_results(
                            generated_data,
                            heading="Generated CSV – paper strategy comparison",
                        )
                    except Exception as exc:
                        st.error(f"Paper backtest failed: {exc}")

    st.divider()
    st.caption("This integration verifies the access token and fetches read-only option-chain snapshots. The snapshot is not automatically converted into paper trades. Continuous candle feed and live order execution are not implemented.")

with tabs[3]:
    st.subheader("Risk and safety")
    st.markdown("""
- Default mode is **Paper trading**.
- Live order placement is deliberately disabled; AUTO LIVE PAPER only simulates entries and exits.
- The Groww access token is entered in a password field and held in Streamlit session memory; this build does not write it to a local file.
- A backtest is not proof of future performance; slippage, taxes, liquidity, latency and broker execution can materially change results.
- Verify lot sizes, expiry, strike selection and exchange permissions against the broker's current instrument master before any live deployment.
- Strategy entry is directional Blue Plus EMA crossover followed by previous-candle wick break in the same direction: bullish → prior HIGH → CE; bearish → prior LOW → PE.
- At +30 option points, lock +10 and trail the option premium peak 1:1 (each +1 point raises SL by +1); Green EMA touch remains as backup exit.
- Use a daily loss cap, trade-count cap and independent kill switch in any future execution service.
""")
    st.metric("Configured daily loss cap", f"₹{max_daily_loss:,.0f}")
    st.metric("Configured maximum trades/day", int(max_trades_day))


with tabs[4]:
    st.subheader("AUTO LIVE PAPER – Groww Feed")
    st.warning("Paper simulation only. This tab never calls place_order, modify_order or cancel_order.")
    if GrowwFeed is None or GrowwAPI is None:
        st.error("Groww SDK / GrowwFeed is not available. In the active .venv run: python -m pip install --upgrade growwapi")
    elif not st.session_state.get("groww_api_connected"):
        st.info("First connect and verify your Groww access token in the Groww API setup tab.")
    else:
        try:
            live_expiries = get_available_expiries(st.session_state["groww_api_client"], underlying)
        except Exception as expiry_exc:
            live_expiries = []
            st.warning(f"Could not refresh Groww expiry list: {expiry_exc}")
        live_expiry = st.selectbox(
            f"{underlying} available option expiry (auto from Groww)",
            live_expiries, index=0 if live_expiries else None, key="auto_live_expiry_select"
        ) if live_expiries else ""
        if not live_expiries:
            st.error("No current/future expiry found. Refresh Groww API connection or check the instrument master.")
        st.caption(f"V4.1.4 AUTO LIVE PAPER: immediate same-crossover-candle previous-wick breakout entry. Pullback and consolidation second-chance entries are removed. EMA 26 index touch is a hard stop; +30 option points arms +10 lock and 1:1 trailing. Entries 09:46–15:15. Paper only. Entry premium cap: ₹{float(max_entry_premium):.0f}. No futures or ITM contracts are subscribed. Entry is on the same crossover candle tick when the immediately previous 1-minute wick breaks. +30 points arms trailing SL at +10; SL follows peak option premium 1:1. Green EMA 26 exit retained. No broker orders.")
        live_cols = st.columns(2)
        with live_cols[0]:
            start_live = st.button("START AUTO PAPER", type="primary", disabled=(not bool(live_expiry) or bool(st.session_state.get("groww_live_paper", {}).get("active"))))
        with live_cols[1]:
            stop_live = st.button("STOP AUTO PAPER", disabled=not bool(st.session_state.get("groww_live_paper", {}).get("active")))
        if start_live:
            try:
                from datetime import datetime as _dt
                _dt.strptime(live_expiry.strip(), "%Y-%m-%d")
                with st.spinner("Loading instrument master, warming EMA and subscribing to Groww Feed..."):
                    st.session_state["groww_live_paper"] = _start_groww_live_paper(
                        st.session_state["groww_api_client"], underlying, live_expiry.strip()
                    )
                st.success("Groww Live Feed subscribed. Auto Paper is starting.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not start Auto Paper: {type(exc).__name__}: {exc}")
        if stop_live and st.session_state.get("groww_live_paper"):
            state = st.session_state["groww_live_paper"]
            try:
                state["feed"].unsubscribe_index_value(state.get("index_subscription", []))
                state["feed"].unsubscribe_ltp(state.get("subscriptions", []))
            except Exception:
                pass
            state["active"] = False
            st.session_state["groww_live_paper"] = state
            st.success("Auto Paper stopped. No broker orders were placed.")

        live_state = st.session_state.get("groww_live_paper")
        if live_state and live_state.get("active"):
            try:
                idx, opts = _groww_live_tick(live_state)
                st.session_state["groww_live_paper"] = live_state
                p1, p2, p3 = st.columns(3)
                p1.metric(f"{underlying} Live", f"{idx:,.2f}")
                p2.metric("EMA 9", f"{live_state.get('last_ema_fast', 0):,.2f}")
                p3.metric("Green EMA 26", f"{live_state.get('last_ema_slow', 0):,.2f}")
                st.write("**Subscribed ATM CE/PE contracts only**")
                st.dataframe(pd.DataFrame([
                    {"Side": k, "Symbol": v["trading_symbol"], "Strike": v["strike"],
                     "LTP": opts.get(k)}
                    for k, v in live_state["selected"].items()
                ]), hide_index=True, use_container_width=True)
                pos = live_state.get("position")
                if pos:
                    st.success(
                        f"PAPER {pos['side']} OPEN · {pos['symbol']} · Entry {pos['entry']:.2f} · "
                        f"Trail: {'ARMED' if pos.get('trail_armed') else 'WAITING +30'} · "
                        f"Peak {pos.get('peak', pos['entry']):.2f} · "
                        f"Trailing SL {pos.get('trail_sl', pos['entry'] + 10):.2f} · Index EMA 26 hard stop"
                    )
                else:
                    st.info(
                        f"Market regime: {live_state.get('market_regime', 'UNKNOWN')} · No open paper position · Current-candle EMA cross: "
                        f"{(live_state.get('current_candle') or {}).get('cross_side') or 'None'}"
                    )
                st.metric("Today's Realized Paper P&L", f"₹{live_state.get('realized_today', 0.0):,.2f}")
                st.caption(f"V4.1.4 entry: same-crossover-candle wick break; no pullback.")
                if live_state.get("trades"):
                    st.dataframe(pd.DataFrame(live_state["trades"]).round(2), hide_index=True, use_container_width=True)
                if live_state.get("signal_log"):
                    with st.expander("Blue Plus Signal Audit – why each signal traded or was skipped", expanded=True):
                        st.dataframe(pd.DataFrame(live_state["signal_log"]), hide_index=True, use_container_width=True)
                st.caption(f"Last feed poll: {live_state.get('last_tick_time')} · Started: {live_state.get('started_at')}")
            except Exception as exc:
                live_state["last_error"] = f"{type(exc).__name__}: {exc}"
                st.session_state["groww_live_paper"] = live_state
                st.error(f"Live Feed error: {live_state['last_error']}")
                st.warning("Paper engine paused after a feed error. Check token, subscription, market hours and instrument expiry, then restart.")
                live_state["active"] = False
                try:
                    live_state["feed"].unsubscribe_index_value(live_state.get("index_subscription", []))
                    live_state["feed"].unsubscribe_ltp(live_state.get("subscriptions", []))
                except Exception:
                    pass
                st.session_state["groww_live_paper"] = live_state
            if live_state.get("active"):
                # Polling reruns this Streamlit page; GrowwFeed maintains the subscription in session memory.
                time.sleep(2)
                st.rerun()
        elif live_state:
            st.info("AUTO PAPER is stopped.")

st.divider()
st.caption("Build status: V4.1.4 IST-fixed build uses Asia/Kolkata time for server clock and Groww epoch candles; adds the 09:46–15:15 entry window (inclusive), while preserving +30-point trailing activation, +10 locked profit and 1:1 peak-premium trailing. Green EMA 26 exit retained. Paper only; no broker order placement.")
