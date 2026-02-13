# -*- coding: utf-8 -*-
import streamlit as st
import requests
import pandas as pd
import ta
import time

st.set_page_config(layout="wide")
st.title("📊 پنل تحلیل حرفه‌ای چندارزی - نسخه نهایی")

BASE_URL = "https://api-futures.kucoin.com"

# =========================
# لیست ارزها (Dropdown)
# =========================

symbol_map = {
    "SOL": "SOLUSDTM",
    "XRP": "XRPUSDTM",
    "BTC": "XBTUSDTM",
    "ETH": "ETHUSDTM",
    "TRB": "TRBUSDTM",
    "MAYRO": "MAYROUSDTM",
    "NOT": "NOTUSDTM",
    "DOGS": "DOGSUSDTM",
    "TON": "TONUSDTM",
    "TRX": "TRXUSDTM"
}

selected_symbol_name = st.selectbox(
    "ارز مورد نظر را انتخاب کنید",
    list(symbol_map.keys())
)

symbol = symbol_map[selected_symbol_name]

mode = st.radio("حالت تحلیل:", ["دستی", "خودکار (هر ۳۰ ثانیه)"])

# =========================
# دریافت کندل (نسخه پایدار)
# =========================

def get_klines(symbol):
    try:
        url = f"{BASE_URL}/api/v1/kline/query?symbol={symbol}&granularity=5"
        response = requests.get(url, timeout=10)
        data = response.json()

        if "data" not in data or not data["data"]:
            st.error("❌ داده‌ای دریافت نشد یا نماد نامعتبر است.")
            return None

        df = pd.DataFrame(data["data"])

        if df.shape[1] != 7:
            st.error("❌ ساختار داده نامعتبر است.")
            return None

        df.columns = ["timestamp","open","high","low","close","volume","turnover"]

        df["close"] = df["close"].astype(float)
        df["open"] = df["open"].astype(float)
        df["high"] = df["high"].astype(float)
        df["low"] = df["low"].astype(float)

        return df

    except Exception as e:
        st.error(f"⚠ خطا در دریافت داده: {e}")
        return None

# =========================
# تحلیل پیشرفته
# =========================

def advanced_analysis(df):

    df["ema20"] = ta.trend.EMAIndicator(df["close"], 20).ema_indicator()
    df["ema50"] = ta.trend.EMAIndicator(df["close"], 50).ema_indicator()
    df["rsi"] = ta.momentum.RSIIndicator(df["close"], 14).rsi()

    macd = ta.trend.MACD(df["close"])
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()

    df["adx"] = ta.trend.ADXIndicator(df["high"], df["low"], df["close"]).adx()

    last = df.iloc[-1]
    prev = df.iloc[-2]

    score = 0
    patterns = []
    confirmation = False

    # EMA
    if last["ema20"] > last["ema50"]:
        score += 1
    else:
        score -= 1

    # RSI
    if last["rsi"] > 60:
        score += 1
    elif last["rsi"] < 40:
        score -= 1

    # MACD
    if last["macd"] > last["macd_signal"]:
        score += 1
    else:
        score -= 1

    # ADX
    if last["adx"] > 25:
        patterns.append("روند قوی")

    # Engulfing
    if last["close"] > last["open"] and prev["close"] < prev["open"]:
        patterns.append("Bullish Engulfing")
        confirmation = True

    if last["close"] < last["open"] and prev["close"] > prev["open"]:
        patterns.append("Bearish Engulfing")
        confirmation = True

    if score >= 2:
        signal = "BUY"
    elif score <= -2:
        signal = "SELL"
    else:
        signal = "NO TRADE"

    return signal, patterns, confirmation

# =========================
# احساسات بازار
# =========================

def market_sentiment(symbol):
    try:
        url = f"{BASE_URL}/api/v1/contracts/{symbol}"
        res = requests.get(url, timeout=10).json()

        if "data" not in res:
            return None, None

        long_ratio = float(res["data"].get("longShortRatio", 0))
        long_percent = round(long_ratio * 100 / (1 + long_ratio), 2)
        short_percent = round(100 - long_percent, 2)

        return long_percent, short_percent

    except:
        return None, None

# =========================
# چارت زنده TradingView
# =========================

def tradingview_widget(symbol):

    clean_symbol = symbol.replace("USDTM", "USDT")

    tv_code = f"""
    <div id="tv_chart"></div>
    <script src="https://s3.tradingview.com/tv.js"></script>
    <script>
    new TradingView.widget({{
      "width": "100%",
      "height": 500,
      "symbol": "KUCOIN:{clean_symbol}",
      "interval": "5",
      "timezone": "Etc/UTC",
      "theme": "dark",
      "style": "1",
      "locale": "en",
      "container_id": "tv_chart"
    }});
    </script>
    """

    st.components.v1.html(tv_code, height=500)

# =========================
# اجرای تحلیل
# =========================

def run_analysis():

    st.subheader(f"🔹 تحلیل {selected_symbol_name}")

    df = get_klines(symbol)
    if df is None:
        return

    signal, patterns, confirmation = advanced_analysis(df)
    long_percent, short_percent = market_sentiment(symbol)

    col1, col2 = st.columns(2)

    with col1:
        st.write("📌 نتیجه تحلیل:", signal)

        if confirmation:
            st.success("✅ کندل تأییدی مشاهده شد")

        if long_percent is not None:
            st.write(f"📊 درصد لانگ: {long_percent}%")
            st.write(f"📊 درصد شورت: {short_percent}%")

        if patterns:
            st.write("📐 الگوهای شناسایی‌شده:")
            for p in patterns:
                st.write("-", p)

    with col2:
        tradingview_widget(symbol)

# =========================
# کنترل اجرا
# =========================

if mode == "دستی":
    if st.button("تحلیل کن"):
        run_analysis()
else:
    run_analysis()
    time.sleep(30)
    st.rerun()
