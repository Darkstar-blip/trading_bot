import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score


def fetch_data(symbol: str = "BTC-USD", period: str = "1y", interval: str = "1d") -> pd.DataFrame:
    df = yf.download(symbol, period=period, interval=interval, auto_adjust=True, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.dropna(inplace=True)
    return df


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()
    data["SMA_20"] = data["Close"].rolling(20).mean()
    data["SMA_50"] = data["Close"].rolling(50).mean()
    data["EMA_12"] = data["Close"].ewm(span=12, adjust=False).mean()
    data["EMA_26"] = data["Close"].ewm(span=26, adjust=False).mean()
    data["MACD"] = data["EMA_12"] - data["EMA_26"]
    data["MACD_Signal"] = data["MACD"].ewm(span=9, adjust=False).mean()

    delta = data["Close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / (loss.replace(0, np.nan))
    data["RSI"] = 100 - (100 / (1 + rs))

    std20 = data["Close"].rolling(20).std()
    data["BB_Upper"] = data["SMA_20"] + (2 * std20)
    data["BB_Lower"] = data["SMA_20"] - (2 * std20)

    data["Return_1d"] = data["Close"].pct_change()
    data["Volatility"] = data["Return_1d"].rolling(10).std()
    data["Volume_Ratio"] = data["Volume"] / data["Volume"].rolling(20).mean()
    data["Target"] = (data["Close"].shift(-1) > data["Close"]).astype(int)
    data.dropna(inplace=True)
    return data


def train_and_predict(df: pd.DataFrame):
    features = [
        "SMA_20", "SMA_50", "MACD", "MACD_Signal",
        "RSI", "BB_Upper", "BB_Lower", "Return_1d",
        "Volatility", "Volume_Ratio"
    ]
    split_idx = int(len(df) * 0.8)
    train = df.iloc[:split_idx]
    test = df.iloc[split_idx:].copy()

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        random_state=42,
        class_weight="balanced"
    )
    model.fit(train[features], train["Target"])

    test["Prediction"] = model.predict(test[features])
    test["Confidence"] = model.predict_proba(test[features])[:, 1]

    acc = accuracy_score(test["Target"], test["Prediction"])
    print(f"Out-of-sample directional accuracy: {acc:.2%}")

    test["Signal"] = 0
    test.loc[test["Confidence"] > 0.55, "Signal"] = 1
    test.loc[test["Confidence"] < 0.45, "Signal"] = -1

    latest = df[features].iloc[[-1]]
    next_prob = model.predict_proba(latest)[0][1]
    direction = "BULLISH (UP)" if next_prob >= 0.5 else "BEARISH (DOWN)"
    print(f"Latest Signal -> Next Candle: {direction} (Confidence: {next_prob:.2%})")
    return test


def plot_chart(df: pd.DataFrame, symbol: str):
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        vertical_spacing=0.05, row_heights=[0.75, 0.25],
        subplot_titles=(f"{symbol} Price & AI Signals", "RSI (14)")
    )
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["Open"], high=df["High"],
        low=df["Low"], close=df["Close"], name="Price"
    ), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["SMA_20"], name="SMA 20", line=dict(color="orange", width=1)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["BB_Upper"], name="BB Upper", line=dict(color="gray", dash="dot")), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["BB_Lower"], name="BB Lower", line=dict(color="gray", dash="dot")), row=1, col=1)

    buys = df[df["Signal"] == 1]
    sells = df[df["Signal"] == -1]
    fig.add_trace(go.Scatter(
        x=buys.index, y=buys["Low"] * 0.98, mode="markers",
        marker=dict(symbol="triangle-up", size=10, color="lime"), name="BUY Signal"
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=sells.index, y=sells["High"] * 1.02, mode="markers",
        marker=dict(symbol="triangle-down", size=10, color="red"), name="SELL Signal"
    ), row=1, col=1)

    fig.add_trace(go.Scatter(x=df.index, y=df["RSI"], name="RSI", line=dict(color="purple")), row=2, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)

    fig.update_layout(
        template="plotly_dark",
        xaxis_rangeslider_visible=False,
        height=700,
        title=f"{symbol} Trading Bot Dashboard"
    )
    fig.show()


if __name__ == "__main__":
    SYMBOL = "BTC-USD"
    raw_df = fetch_data(symbol=SYMBOL, period="2y", interval="1d")
    featured_df = add_indicators(raw_df)
    results_df = train_and_predict(featured_df)
    plot_chart(results_df, SYMBOL)
