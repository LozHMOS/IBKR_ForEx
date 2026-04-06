import streamlit as st
import nest_asyncio
nest_asyncio.apply()
import pandas as pd
from datetime import datetime
import threading
import queue
import time
from ib_insync import *

st.set_page_config(page_title="IBKR 24/5 Forex Scanner", layout="wide")
st.title("IBKR 24/5 Forex Momentum Scanner – Yeppoon Edition")
st.markdown("**Continuous scan every 15 minutes** – $500 starter + $500/month. 1% risk rule. TWS must be running.")

st.sidebar.header("Account Cash")
cash_balance = st.sidebar.number_input("Current IBKR cash (AUD/USD equivalent)", value=500.0, step=10.0)
monthly_deposit = st.sidebar.number_input("Monthly deposit into IBKR", value=500.0, step=50.0)
if st.sidebar.button("Record Monthly Deposit"):
    st.sidebar.success(f"Recorded +${monthly_deposit}")

RISK_MODE = st.sidebar.selectbox("Risk mode", ["Conservative (0.5% risk)", "Balanced (1% risk)"], index=1)
risk_per_trade = 0.005 if "Conservative" in RISK_MODE else 0.01

pairs = ["EURUSD", "GBPUSD", "AUDUSD", "USDJPY", "USDCAD", "NZDUSD"]

def connect_tws():
    try:
        ib = IB()
        ib.connect("127.0.0.1", 7496, clientId=999)
        return ib
    except Exception as e:
        st.error(f"TWS connection failed: {e}")
        return None

if st.button("🚀 Start Continuous 24/5 Scanner"):
    ib = connect_tws()
    if not ib:
        st.stop()

    placeholder = st.empty()
    while True:
        with placeholder.container():
            st.write(f"**Last scan:** {datetime.now().strftime('%H:%M:%S AEST')} – scanning {len(pairs)} pairs...")
            results = []
            for symbol in pairs:
                try:
                    contract = Forex(symbol)
                    ib.qualifyContracts(contract)
                    bars = ib.reqHistoricalData(contract, "", "1 D", "3 M", "1 hour", "MIDPOINT", False)
                    df = util.df(bars)
                    if len(df) < 50:
                        continue

                    close = df["close"]
                    delta = close.diff()
                    gain = delta.where(delta > 0, 0).rolling(14).mean()
                    loss = -delta.where(delta < 0, 0).rolling(14).mean()
                    rs = gain / loss
                    rsi = 100 - (100 / (1 + rs)).iloc[-1]

                    momentum = (close.iloc[-1] / close.iloc[-8]) - 1

                    signal = "BUY" if (rsi < 28 and momentum > 0) else "SELL" if rsi > 72 else "HOLD"

                    stop_distance = 0.0030
                    pip_value = 10 if "JPY" in symbol else 10
                    max_lots = round((cash_balance * risk_per_trade) / (stop_distance * pip_value * 100), 2)

                    if signal == "BUY":
                        results.append({
                            "Pair": symbol,
                            "Price": round(close.iloc[-1], 5),
                            "RSI": round(rsi, 1),
                            "Momentum %": round(momentum * 100, 1),
                            "Micro-Lots": max(0.01, max_lots)
                        })
                except:
                    continue

            if results:
                df = pd.DataFrame(results)
                st.success(f"**SIGNAL ALERT** – {len(results)} BUY opportunities found!")
                st.dataframe(df, use_container_width=True)
                st.audio("https://www.soundjay.com/buttons/beep-07.mp3", format="audio/mp3")  # alert sound
                st.write("**Action:** Open TWS → New Order → Forex → enter pair and micro-lot size shown above.")
            else:
                st.info("No strong BUY signals right now – scanning continues…")

            time.sleep(900)  # 15 minutes