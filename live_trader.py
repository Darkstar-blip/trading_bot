import os
import ccxt
from dotenv import load_dotenv
from paper_trader import get_ml_signal, calculate_position

load_dotenv()


def connect_binance_live():
    return ccxt.binance({
        "apiKey": os.getenv("BINANCE_API_KEY", ""),
        "secret": os.getenv("BINANCE_SECRET", ""),
        "enableRateLimit": True,
    })


def execute_live_trade(
    pair: str = "BTC/USDT",
    yf_symbol: str = "BTC-USD",
    risk_pct: float = 0.01,
    stop_loss_pct: float = 0.02,
    take_profit_pct: float = 0.04,
):
    exchange = connect_binance_live()
    exchange.load_markets()

    balance = exchange.fetch_balance()
    usdt_free = float(balance["free"].get("USDT", 0.0))
    print(f"Available USDT Balance: ${usdt_free:,.2f}")

    if usdt_free < 15.0:
        print("Insufficient USDT balance to meet minimum order size.")
        return

    signal, confidence, price = get_ml_signal(yf_symbol)
    print(f"[{pair}] Price: ${price:,.2f} | Signal: {signal} | Confidence (UP): {confidence:.2%}")

    if signal == "BUY":
        plan = calculate_position(
            account_balance=usdt_free,
            entry_price=price,
            risk_pct=risk_pct,
            stop_loss_pct=stop_loss_pct,
            take_profit_pct=take_profit_pct,
        )

        qty = float(exchange.amount_to_precision(pair, plan["qty"]))
        sl_trigger = float(exchange.price_to_precision(pair, plan["stop_loss"]))
        sl_limit = float(exchange.price_to_precision(pair, plan["stop_loss"] * 0.998))
        tp_price = float(exchange.price_to_precision(pair, plan["take_profit"]))

        print(f"Placing LIVE BUY -> Qty: {qty} | SL: {sl_trigger} | TP: {tp_price}")

        try:
            entry_order = exchange.create_market_buy_order(pair, qty)
            print("Live entry filled:", entry_order["id"])

            sl_order = exchange.create_order(
                symbol=pair,
                type="STOP_LOSS_LIMIT",
                side="sell",
                amount=qty,
                price=sl_limit,
                params={"stopPrice": sl_trigger},
            )
            print("Live Stop-Loss placed:", sl_order["id"])

            tp_order = exchange.create_limit_sell_order(pair, qty, tp_price)
            print("Live Take-Profit placed:", tp_order["id"])

        except ccxt.BaseError as e:
            print(f"Exchange error: {e}")

    elif signal == "SELL":
        print("Signal is SELL -> Close open position manually or via sell handler.")
    else:
        print("Signal is HOLD -> No order placed.")


if __name__ == "__main__":
    execute_live_trade(pair="BTC/USDT", yf_symbol="BTC-USD")
