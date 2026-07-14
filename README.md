# Trading Bot — Binance USDT-M Futures Testnet

Python CLI for placing **MARKET** and **LIMIT** orders on Binance USDT-M Futures Testnet using [`python-binance`](https://github.com/sammchardy/python-binance).

## Features

- Futures Testnet–only client (never hits production by default)
- MARKET BUY / SELL and LIMIT BUY / SELL (GTC)
- Input validation before any API call
- Structured file logging to `logs/trading.log`
- Readable CLI errors for invalid input, credentials, network, and API failures

## Requirements

- Python **3.11+**
- Binance Futures Testnet API key and secret

## Project structure

```text
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Futures Testnet client wrapper
│   ├── orders.py          # Order placement + response formatting
│   ├── validators.py      # Input validation
│   └── logging_config.py  # Logging setup
├── logs/
│   └── trading.log        # Created at runtime
├── .env.example
├── cli.py
├── README.md
├── requirements.txt
└── .gitignore
```

## Setup

### 1. Clone and enter the project

```bash
git clone <your-repo-url> trading_bot
cd trading_bot
```

### 2. Create a virtual environment

```bash
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure credentials

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Edit `.env`:

```env
BINANCE_API_KEY=your_api_key
BINANCE_SECRET_KEY=your_secret_key
```

Generate Testnet keys from [Binance Futures Testnet](https://testnet.binancefuture.com) (API Management).

Optional base URL override:

```env
BINANCE_FUTURES_BASE_URL=https://testnet.binancefuture.com
```

## Running examples

Run commands from the project root so the `bot` package resolves correctly.

### Market buy

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Market sell

```bash
python cli.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### Limit buy

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 95000
```

### Limit sell

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000
```

### Expected output (success)

```text
Order Summary
-------------
Symbol   : BTCUSDT
Side     : BUY
Type     : MARKET
Quantity : 0.001
Price    : (market)

Submitting order to Binance Futures Testnet...

Order Submitted Successfully
----------------------------
Order ID           : 123456789
Status             : FILLED
Executed Quantity  : 0.001
Average Price      : 65000.1
```

## Logging

All requests, responses, and errors are written to:

```text
logs/trading.log
```

Each line includes a timestamp, level, logger name, and message.

## Error handling

| Situation | Behavior |
|-----------|----------|
| Invalid symbol / side / type / quantity / price | Exit code `2`, readable validation message |
| Missing or rejected API credentials | Exit code `3` |
| Network / DNS / timeout failures | Exit code `4` |
| Other Binance API errors | Exit code `5`, includes API code when available |

## CLI arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `--symbol` | Yes | Pair ending in `USDT` (e.g. `BTCUSDT`) |
| `--side` | Yes | `BUY` or `SELL` |
| `--type` | Yes | `MARKET` or `LIMIT` |
| `--quantity` | Yes | Must be `> 0` |
| `--price` | LIMIT only | Must be `> 0` for LIMIT; omit for MARKET |

## Assumptions

1. **Environment**: Targets Binance **USDT-M Futures Testnet** only. Default base URL is `https://testnet.binancefuture.com` as specified for this project.
2. **Host migration**: Binance has historically moved demo/testnet Futures hosts (for example toward `https://demo-fapi.binance.com`). If the classic host fails DNS or TLS, set `BINANCE_FUTURES_BASE_URL` to the working demo host and use keys issued for that environment.
3. **Credentials**: Keys in `.env` must belong to the same environment as `BINANCE_FUTURES_BASE_URL`. Production mainnet keys will not work. The CLI accepts `BINANCE_SECRET_KEY` and also keeps backward compatibility with `BINANCE_API_SECRET`.
4. **Filters**: This bot validates types and positivity locally but does **not** enforce exchange LOT_SIZE / PRICE_FILTER step sizes. Orders that violate Binance filters return an API error (logged and printed).
5. **Position mode**: Assumes one-way position mode on the Testnet account (default for many new accounts). Hedge-mode dual-side orders are not implemented.
6. **LIMIT time in force**: LIMIT orders are sent as **GTC**.
7. **Quantity units**: `--quantity` is in the **base asset** (e.g. BTC for `BTCUSDT`), not quote (USDT).
8. **Python path**: Invoke `python cli.py` from the repository root (or install the package) so imports of `bot.*` succeed.

## Safety note

This project is intended for **Testnet / demo** use. Do not point it at production Futures or fund a mainnet account with these scripts unless you fully understand the risk.

## License

MIT
