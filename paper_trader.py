import os
import ccxt
import numpy as np
import pandas as pd
import yfinance as yf
from dotenv import load_dotenv
from sklearn.ensemble import RandomForestClassifier

load_dotenv()


def calculate_position(
    account_balance: float,
    entry_price: float,
    risk_pct: float = 0.01,
    stop_loss_pct: float = 0.02,
    take_profit_pct: float = 0.04,
):
    risk_amount = account_balance * risk_pct
    stop_loss_price = entry_price * (1 - stop_loss_pct)
    take_profit_price = entry_price * (1 + take_profit_pct)

    loss_per_unit = entry_price - stop_loss_price
    qty = risk_amount / loss_per_unit

    return {
        "qty": round(qty, 6),
        "entry": round(entry_price, 2),
        "stop_loss": round(stop_loss_price, 2),
        "take_profit": round(take_profit_price, 2),
        "risk_amount": round(risk_amount, 2),
    }


def get_ml_signal(symbol: str = "BTC-USD", period: str = "2y", interval: str = "1d"):
    df = yf.download(symbol, period=period, interval=interval, auto_adjust=True, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df["SMA_20"] = df["Close"].rolling(20).mean()
    df["SMA_50"] = df["Close"].rolling(50).mean()
    df["EMA_12"] = df["Close"].ewm(span=12, adjust=False).mean()
    df["EMA_26"] = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD"] = df["EMA_12"] - df["EMA_26"]
    df["MACD_Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()

    delta = df["Close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    df["RSI"] = 100 - (100 / (1 + gain / loss.replace(0, np.nan)))

    df["Return_1d"] = df["Close"].pct_change()
    df["Volatility"] = df["Return_1d"].rolling(10).std()
    df["Target"] = (df["Close"].shift(-1) > df["Close"]).astype(int)
    df.dropna(inplace=True)

    features = ["SMA_20", "SMA_50", "MACD", "MACD_Signal", "RSI", "Return_1d", "Volatility"]
    train = df.iloc[:-1]
    latest = df[features].iloc[[-1]]
    current_price = float(df["Close"].iloc[-1])

    model = RandomForestClassifier(n_estimators=200, max_depth=6, random_state=42, class_weight="balanced")
    model.fit(train[features], train["Target"])

    prob_up = float(model.predict_proba(latest)[0][1])
    if prob_up > 0.55:
        signal = "BUY"
    elif prob_up < 0.45:
        signal = "SELL"
    else:
        signal = "HOLD"

    return signal, prob_up, current_price


def connect_binance_testnet():
    exchange = ccxt.binance({
        "apiKey": os.getenv("BINANCE_TESTNET_API_KEY", ""),
        "secret": os.getenv("BINANCE_TESTNET_SECRET", ""),
        "enableRateLimit": True,
    })
    exchange.set_sandbox_mode(True)
    return exchange


def execute_paper_trade(
    pair: str = "BTC/USDT",
    yf_symbol: str = "BTC-USD",
    account_balance: float = 1000.0,
    live_paper_order: bool = False,
):
    signal, confidence, price = get_ml_signal(yf_symbol)
    print(f"[{pair}] Price: ${price:,.2f} | Signal: {signal} | Confidence (UP): {confidence:.2%}")

    if signal == "BUY":
        plan = calculate_position(
            account_balance=account_balance,
            entry_price=price,
            risk_pct=0.01,
            stop_loss_pct=0.02,
            take_profit_pct=0.04,
        )
        print("Trade Plan:", plan)

        if live_paper_order:
            exchange = connect_binance_testnet()
            entry_order = exchange.create_market_buy_order(pair, plan["qty"])
            print("Entry order placed:", entry_order["id"])

            sl_order = exchange.create_order(
                symbol=pair,
                type="STOP_LOSS_LIMIT",
                side="sell",
                amount=plan["qty"],
                price=plan["stop_loss"],
                params={"stopPrice": plan["stop_loss"]},
            )
            print("Stop-loss placed:", sl_order["id"])
        else:
            print("Dry-run mode ON. Set live_paper_order=True with Testnet keys to send orders.")
    elif signal == "SELL":
        print("Signal is SELL -> Close existing long position if open (or stay in cash).")
    else:
        print("Signal is HOLD -> No trade taken.")


if __name__ == "__main__":
    execute_paper_trade(
        pair="BTC/USDT",
        yf_symbol="BTC-USD",
        account_balance=1000.0,
        live_paper_order=False,
    )
