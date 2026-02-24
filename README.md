# t_personal

Based on your snippet, the main issue is that credentials are hard-coded in code. This repo now includes a safer MT5 utility script that:

- Logs in using environment variables (no secrets in source code)
- Downloads OHLCV candles
- Adds simple indicators (EMA 12/26 + RSI 14)
- Produces a basic directional signal (`1` buy bias, `-1` sell bias, `0` neutral)

## File

- `mt5_scripts.py`

## Install dependencies

```bash
pip install MetaTrader5 pandas
```

## Set credentials (Windows PowerShell)

```powershell
$env:MT5_PATH="C:\Program Files\MetaTrader\terminal64.exe"
$env:MT5_LOGIN="YOUR_LOGIN"
$env:MT5_PASSWORD="YOUR_PASSWORD"
$env:MT5_SERVER="MetaQuotes-Demo"
$env:MT5_SYMBOL="EURUSD"
$env:MT5_TIMEFRAME="M15"   # e.g. M1, M5, M15, H1, D1
$env:MT5_BARS="2000"
```

## Run

```bash
python mt5_scripts.py
```

## Notes

- Your original password appears exposed in plaintext. Rotate it immediately and avoid sharing it in scripts/chats.
- If `MT5_PATH` is not set, the script tries `mt5.initialize()` with the default installed terminal.
