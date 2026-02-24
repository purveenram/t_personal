"""Utility scripts for connecting to MetaTrader 5 and downloading market data.

This module intentionally reads credentials from environment variables instead of
hard-coding secrets in source code.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import MetaTrader5 as mt5
import pandas as pd


@dataclass
class MT5Config:
    terminal_path: Optional[str]
    login: int
    password: str
    server: str

    @classmethod
    def from_env(cls) -> "MT5Config":
        """Build MT5 configuration from environment variables.

        Required:
        - MT5_LOGIN
        - MT5_PASSWORD
        - MT5_SERVER

        Optional:
        - MT5_PATH
        """
        missing = [
            name
            for name in ("MT5_LOGIN", "MT5_PASSWORD", "MT5_SERVER")
            if not os.getenv(name)
        ]
        if missing:
            joined = ", ".join(missing)
            raise ValueError(f"Missing required environment variables: {joined}")

        return cls(
            terminal_path=os.getenv("MT5_PATH"),
            login=int(os.environ["MT5_LOGIN"]),
            password=os.environ["MT5_PASSWORD"],
            server=os.environ["MT5_SERVER"],
        )


def initialize_mt5(config: MT5Config) -> None:
    """Initialize and login to MT5 terminal."""
    if config.terminal_path:
        path = Path(config.terminal_path)
        if not path.exists():
            raise FileNotFoundError(f"MT5 terminal path not found: {path}")
        initialized = mt5.initialize(str(path))
    else:
        initialized = mt5.initialize()

    if not initialized:
        raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")

    logged_in = mt5.login(
        login=config.login,
        password=config.password,
        server=config.server,
    )
    if not logged_in:
        mt5.shutdown()
        raise RuntimeError(f"MT5 login failed: {mt5.last_error()}")


def fetch_rates(
    symbol: str,
    timeframe: int = mt5.TIMEFRAME_M15,
    bars: int = 2_000,
) -> pd.DataFrame:
    """Fetch OHLCV bars for a symbol."""
    rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, bars)
    if rates is None or len(rates) == 0:
        raise RuntimeError(f"No rates received for {symbol}. MT5 error: {mt5.last_error()}")

    df = pd.DataFrame(rates)
    df["time"] = pd.to_datetime(df["time"], unit="s")
    return df


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add a simple indicator set (EMA crossover + RSI)."""
    out = df.copy()
    out["ema_fast"] = out["close"].ewm(span=12, adjust=False).mean()
    out["ema_slow"] = out["close"].ewm(span=26, adjust=False).mean()

    delta = out["close"].diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.rolling(14).mean()
    avg_loss = loss.rolling(14).mean()
    rs = avg_gain / avg_loss
    out["rsi_14"] = 100 - (100 / (1 + rs))

    out["signal"] = 0
    out.loc[(out["ema_fast"] > out["ema_slow"]) & (out["rsi_14"] > 55), "signal"] = 1
    out.loc[(out["ema_fast"] < out["ema_slow"]) & (out["rsi_14"] < 45), "signal"] = -1
    return out


def run(symbol: str = "EURUSD", timeframe: int = mt5.TIMEFRAME_M15, bars: int = 2_000) -> pd.DataFrame:
    config = MT5Config.from_env()
    initialize_mt5(config)
    try:
        df = fetch_rates(symbol=symbol, timeframe=timeframe, bars=bars)
        df = add_indicators(df)
        return df
    finally:
        mt5.shutdown()


def main() -> None:
    """Example runner."""
    symbol = os.getenv("MT5_SYMBOL", "EURUSD")
    bars = int(os.getenv("MT5_BARS", "2000"))
    timeframe_name = os.getenv("MT5_TIMEFRAME", "M15")
    timeframe = getattr(mt5, f"TIMEFRAME_{timeframe_name}", mt5.TIMEFRAME_M15)

    df = run(symbol=symbol, timeframe=timeframe, bars=bars)

    print(f"Fetched {len(df)} bars for {symbol} at {datetime.utcnow().isoformat()}Z")
    print(df[["time", "open", "high", "low", "close", "ema_fast", "ema_slow", "rsi_14", "signal"]].tail(10))


if __name__ == "__main__":
    main()
