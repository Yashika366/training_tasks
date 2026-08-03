# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application that places MARKET and LIMIT
orders on the Binance Futures Testnet (USDT-M), with input validation,
structured logging, and clean error handling.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py         # Signed REST client for Binance Futures Testnet
    orders.py         # Order placement orchestration / response normalization
    validators.py      # CLI input validation
    logging_config.py  # Logging setup (console + rotating file)
  cli.py                # CLI entry point (argparse)
  logs/
    trading_bot.log     # Created at runtime
  README.md
  requirements.txt
```

**Layering:**
- `client.py` — only layer that talks HTTP to Binance. Handles request
  signing (HMAC-SHA256), error parsing, and logging of raw requests/responses.
- `orders.py` — takes a validated `OrderRequest`, calls the client, and
  normalizes the response into an `OrderResult` (orderId, status, executedQty, avgPrice).
- `validators.py` — validates and normalizes raw CLI arguments before
  anything touches the network.
- `cli.py` — argument parsing, wiring the layers together, and printing
  output to the user.

## Setup

### 1. Create a Binance Futures Testnet account
1. Go to https://testnet.binancefuture.com
2. Register / log in (you can use a GitHub account to sign in).
3. Once logged in, generate an **API Key** and **API Secret** from the
   testnet dashboard (HMAC key type).
4. The testnet gives you virtual USDT funds automatically for placing orders.

### 2. Install dependencies

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Requires Python 3.8+.

### 3. Set your API credentials as environment variables

Credentials are read from environment variables rather than passed on the
command line or hardcoded, so they never end up in shell history or logs.

```bash
export BINANCE_TESTNET_API_KEY="your_api_key_here"
export BINANCE_TESTNET_API_SECRET="your_api_secret_here"
```

On Windows (PowerShell):
```powershell
$env:BINANCE_TESTNET_API_KEY="your_api_key_here"
$env:BINANCE_TESTNET_API_SECRET="your_api_secret_here"
```

## Usage

### Place a MARKET order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Place a LIMIT order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

### Optional flags
| Flag | Description | Default |
|---|---|---|
| `--time-in-force` | `GTC` / `IOC` / `FOK` (LIMIT orders only) | `GTC` |
| `--base-url` | Override API base URL | `https://testnet.binancefuture.com` |
| `--log-level` | Console log verbosity: `DEBUG`/`INFO`/`WARNING`/`ERROR` | `INFO` |

### Example output
```
=== Order Request Summary ===
  Symbol:        BTCUSDT
  Side:          BUY
  Type:          MARKET
  Quantity:      0.01
==============================

Order placed successfully.
=== Order Response ===
  Order ID:      123456789
  Status:        FILLED
  Executed Qty:  0.01
  Avg Price:     64,812.30
=======================
```

On failure (bad input, rejected order, or network issue), the app prints
a clear failure reason and exits with a non-zero status code, and full
detail is written to `logs/trading_bot.log`.

## Logging

All API requests/responses and errors are logged to `logs/trading_bot.log`
(rotating, 2MB per file, 3 backups kept). The console only shows
concise INFO-level messages (or your chosen `--log-level`); full request/
response payloads (with the API signature redacted) are always written to
the file at DEBUG level for auditability.

## Error Handling

- **Invalid input** (bad symbol format, missing price for LIMIT, non-numeric
  quantity, etc.) is caught in `validators.py` before any network call is made.
- **API errors** (e.g. insufficient testnet balance, invalid symbol,
  rate limits) raise `BinanceAPIError`, which is caught in `orders.py` and
  surfaced as a clean failure message rather than a stack trace.
- **Network errors** (timeouts, DNS/connection failures) raise
  `BinanceNetworkError` and are handled the same way.
- Any other unexpected exception is caught at the top level in `cli.py`,
  logged with a full traceback (`logger.exception`), and reported to the
  user without crashing raw.

## Assumptions

- This app targets **USDT-M Futures** only (the `/fapi/v1/order` endpoint),
  not Spot or Coin-M Futures.
- Only `MARKET` and `LIMIT` order types are required per the task spec;
  `LIMIT` orders default to `GTC` time-in-force unless overridden.
- The Futures Testnet account must already have a position mode / margin
  type compatible with a simple one-way order (default testnet settings work).
- Credentials are supplied via environment variables, not CLI flags or a
  config file, to avoid leaking secrets into shell history or version control.
- `quantity` and `price` precision (tick size / lot size) is assumed valid
  for the chosen symbol as-is; the app does not auto-round to exchange
  filters, since Binance's error response already surfaces filter violations
  clearly (and this keeps the validation layer exchange-agnostic).

## Bonus: Enhanced CLI validation UX

- Symbol, side, and order type are validated and normalized (case-insensitive)
  before any request is sent.
- LIMIT orders without a `--price` fail fast with a specific message
  instead of a confusing API error.
- All flags have `choices=[...]` constraints in `argparse` so invalid
  values are rejected immediately with usage help.

## Running the included smoke test (no real network calls)

`tests/test_validators.py` unit-tests the validation layer in isolation
(no API credentials or network access required):

```bash
python -m unittest tests/test_validators.py -v
```
