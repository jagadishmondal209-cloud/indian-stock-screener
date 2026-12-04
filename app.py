import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import feedparser
import requests
from textblob import TextBlob
import urllib.parse

st.set_page_config(page_title="AI Stock Market Scanner (India)", page_icon="📊", layout="wide")

st.title("📊 AI মাল্টি-ফ্যাক্টর ইন্ডিয়ান স্টক স্ক্রিনার (Nifty 50)")
st.caption("⚠️ সতর্কবার্তা: এটি একটি ডেটা অ্যানালাইসিস ও রিসার্চ টুল। শেয়ার বাজারে রিটার্নের কোনো গ্যারান্টি নেই।")

# --- ৪টি মেইন বাটন ---
st.subheader("🎯 টার্গেট টাইমফ্রেম নির্বাচন করুন")
b1, b2, b3, b4 = st.columns(4)

mode = None
if b1.button("🚀 1 Hour Up (+1%)", use_container_width=True):
    mode = "1H_UP"
if b2.button("📉 1 Hour Down (-1%)", use_container_width=True):
    mode = "1H_DOWN"
if b3.button("📈 7 Days (+5%)", use_container_width=True):
    mode = "7D_UP"
if b4.button("🔥 1 Month (+20%)", use_container_width=True):
    mode = "1M_UP"

st.divider()

# --- সাইডবার: FII / DII ডেটা ইনপুট ---
st.sidebar.header("🏦 FII & DII ডেটা (আজকের)")
fii_net = st.sidebar.number_input("FII Net Buy/Sell (₹ Cr)", value=500.0, step=100.0)
dii_net = st.sidebar.number_input("DII Net Buy/Sell (₹ Cr)", value=800.0, step=100.0)

# --- গ্লোবাল ও ম্যাক্রো মার্কেট ডেটা ---
@st.cache_data(ttl=600)
def get_macro_data():
    tickers = {
        "Nifty 50": "^NSEI",
        "US Market (S&P 500)": "^GSPC",
        "Crude Oil": "CL=F",
        "USD vs INR": "INR=X"
    }
    macro_info = {}
    for name, symbol in tickers.items():
        try:
            ticker_obj = yf.Ticker(symbol)
            df = ticker_obj.history(period="5d")
            if not df.empty and len(df) >= 2:
                curr = float(df['Close'].iloc[-1])
                prev = float(df['Close'].iloc[-2])
                pct = ((curr - prev) / prev) * 100
                macro_info[name] = {"price": round(curr, 2), "change": round(pct, 2)}
            else:
                macro_info[name] = {"price": 0.0, "change": 0.0}
        except:
            macro_info[name] = {"price": 0.0, "change": 0.0}
    return macro_info

@st.cache_data(ttl=1800)
def get_news_score(query):
    try:
        encoded_query = urllib.parse.quote(query)
        url = f"https://google.com{encoded_query}&hl=en-IN&gl=IN"
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=4)
        feed = feedparser.parse(resp.content)
        sentiments = []
        headlines = []
        for entry in feed.entries[:4]:
            title = entry.title
            headlines.append(title)
            sentiments.append(TextBlob(title).sentiment.polarity)
        avg_sentiment = np.mean(sentiments) if sentiments else 0.0
        return round(float(avg_sentiment), 3), headlines[:3]
    except Exception:
        return 0.0, []

st.subheader("🌍 গ্লোবাল ও ম্যাক্রো মার্কেট অবস্থা")
macro = get_macro_data()
col_m1, col_m2, col_m3, col_m4 = st.columns(4)
col_m1.metric("NIFTY 50", f"{macro['Nifty 50']['price']}", f"{macro['Nifty 50']['change']}%")
col_m2.metric("US S&P 500", f"{macro['US Market (S&P 500)']['price']}", f"{macro['US Market (S&P 500)']['change']}%")
col_m3.metric("Crude Oil ($)", f"${macro['Crude Oil']['price']}", f"{macro['Crude Oil']['change']}%")
col_m4.metric("USD / INR (₹)", f"₹{macro['USD vs INR']['price']}", f"{macro['USD vs INR']['change']}%")

global_sent, _ = get_news_score("Global stock market geopolitics economy")
india_sent, india_news = get_news_score("Indian stock market NSE economy")

with st.expander("📰 সাম্প্রতিক ভারতীয় ও গ্লোবাল মার্কেট নিউজ সেন্টিমেন্ট দেখুন"):
    st.write(f"**Global & Geopolitics Sentiment:** `{global_sent}` | **India Sentiment:** `{india_sent}`")
    if india_news:
        for h in india_news:
            st.write(f"- {h}")

# --- Nifty 50 সম্পূর্ণ স্টক তালিকা ---
NSE_STOCKS = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "BHARTIARTL.NS",
    "SBIN.NS", "INFY.NS", "LICI.NS", "ITC.NS", "HINDUNILVR.NS",
    "LT.NS", "BAJFINANCE.NS", "HCLTECH.NS", "MARUTI.NS", "SUNPHARMA.NS",
    "ADANIENT.NS", "KOTAKBANK.NS", "TITAN.NS", "ONGC.NS", "TATAMOTORS.NS",
    "NTPC.NS", "AXISBANK.NS", "DMART.NS", "ADANIPORTS.NS", "ULTRACEMCO.NS",
    "ASIANPAINT.NS", "COALINDIA.NS", "BAJAJFINSV.NS", "BAJAJ-AUTO.NS", "POWERGRID.NS",
    "NESTLEIND.NS", "WIPRO.NS", "M&M.NS", "IOC.NS", "JIOFIN.NS",
    "HAL.NS", "DLF.NS", "IRFC.NS", "VBL.NS", "TATASTEEL.NS",
    "SIEMENS.NS", "SBILIFE.NS", "GRASIM.NS", "PIDILITIND.NS", "TECHM.NS",
    "HINDALCO.NS", "BEL.NS", "INDIGO.NS", "TRENT.NS", "DRREDDY.NS"
]

def run_screener(selected_mode):
    results = []
    progress = st.progress(0)
    status_text = st.empty()
    
    macro_score = 0
    if macro['Nifty 50']['change'] > 0: macro_score += 10
    if macro['US Market (S&P 500)']['change'] > 0: macro_score += 10
    if macro['Crude Oil']['change'] < 0: macro_score += 5
    if macro['USD vs INR']['change'] < 0: macro_score += 5
    if (fii_net + dii_net) > 0: macro_score += 15
    if global_sent > 0: macro_score += 5
    if india_sent > 0: macro_score += 10

    for idx, ticker in enumerate(NSE_STOCKS):
        clean_name = ticker.replace(".NS", "")
        status_text.text(f"বিশ্লেষণ চলছে: {clean_name} ({idx+1}/{len(NSE_STOCKS)})...")
        
        try:
            stock_obj = yf.Ticker(ticker)
            if selected_mode in ["1H_UP", "1H_DOWN"]:
                df = stock_obj.history(period="5d", interval="15m")
            else:
                df = stock_obj.history(period="3mo", interval="1d")

            if df.empty or len(df) < 15:
                continue

            close = df['Close']
            volume = df['Volume']

            curr_price = float(close.iloc[-1])
            prev_price = float(close.iloc[-2])
            recent_change = ((curr_price - prev_price) / prev_price) * 100
            
            avg_vol = float(volume.iloc[-10:-1].mean())
            curr_vol = float(volume.iloc[-1])
            vol_spike = curr_vol > (avg_vol * 1.1)

            delta = close.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = float(100 - (100 / (1 + rs.iloc[-1])))

            try:
                info = stock_obj.info
                pe_ratio = info.get("trailingPE", 0) or 0
                rev_growth = (info.get("revenueGrowth", 0) or 0) * 100
            except:
                pe_ratio = 0
                rev_growth = 0

            comp_sent, _ = get_news_score(f"{clean_name} share news India")

            score = macro_score
            if vol_spike: score += 15
            if comp_sent > 0: score += 10
            if 0 < pe_ratio < 45: score += 10
            if rev_growth > 5: score += 10

            match = False
            reason = []

            if selected_mode == "1H_UP":
                if recent_change > 0.1 and rsi > 52:
                    match = True
                    reason.append("শক্তিশালী ইন্ট্রাডে মোমেন্টাম")
            elif selected_mode == "1H_DOWN":
                score = (100 - macro_score)
                if recent_change < -0.1 and rsi < 48:
                    match = True
                    reason.append("ইন্ট্রাডে সেলিং প্রেশার")
            elif selected_mode == "7D_UP":
                sma_10 = float(close.rolling(10).mean().iloc[-1])
                if curr_price > sma_10 and 52 <= rsi <= 75:
                    match = True
                    reason.append("১০-দিনের SMA ব্রেকআউট + পজিটিভ ট্রেন্ড")
            elif selected_mode == "1M_UP":
                sma_20 = float(close.rolling(20).mean().iloc[-1])
                if curr_price > sma_20 and score >= 50:
                    match = True
                    reason.append("শক্তিশালী ফান্ডামেন্টাল + ২০-দিনের আপট্রেন্ড")

            if match:
                results.append({
                    "স্টক (NSE)": clean_name,
                    "বর্তমান দাম (₹)": round(curr_price, 2),
                    "পরিবর্তন (%)": f"{round(recent_change, 2)}%",
                    "RSI": round(rsi, 1),
                    "P/E Ratio": round(pe_ratio, 1) if pe_ratio else "N/A",
                    "নিউজ": "পজিটিভ 🟢" if comp_sent > 0 else ("নেগেটিভ 🔴" if comp_sent < 0 else "নিউট্রাল ⚪"),
                    "AI স্কোর": f"{min(score, 98)}/100",
                    "কারণ": ", ".join(reason)
                })
        except Exception:
            pass
        
        progress.progress((idx + 1) / len(NSE_STOCKS))

    status_text.empty()
    return results

if mode:
    mode_titles = {
        "1H_UP": "🚀 ১ ঘণ্টায় সম্ভাব্য +১% আপট্রেন্ড স্টক",
        "1H_DOWN": "📉 ১ ঘণ্টায় সম্ভাব্য -১% ডাউনট্রেন্ড স্টক",
        "7D_UP": "📈 ৭ দিনে সম্ভাব্য +৫% সুইং স্টক",
        "1M_UP": "🔥 ১ মাসে সম্ভাব্য +২০% গ্রোথ স্টক"
    }
    st.subheader(mode_titles[mode])
    
    with st.spinner("৫০টি স্টকের ডেটা বিশ্লেষণ করা হচ্ছে (প্রায় ৩০-৪০ সেকেন্ড লাগবে)..."):
        matched_stocks = run_screener(mode)
    
    if matched_stocks:
        st.success(f"বিশ্লেষণ শেষে {len(matched_stocks)}টি সম্ভাব্য স্টক পাওয়া গেছে!")
        st.dataframe(pd.DataFrame(matched_stocks), use_container_width=True)
    else:
        st.warning("এই মুহূর্তে ক্রাইটেরিয়া অনুযায়ী কোনো স্টক পাওয়া যায়নি।")
