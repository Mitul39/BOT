# 🤖 Binance Futures Testnet Trading Bot

A modular Python CLI application for placing **Market**, **Limit**, and **Stop-Limit** orders on the [Binance Futures Testnet](https://testnet.binancefuture.com) (USDT-M).

Built with a clean separation between the API client layer, order logic, and CLI interface — with structured logging, input validation, and robust error handling throughout.

---

## ✨ Features

| Feature | Description |
|---|---|
| **Market orders** | Instant execution at current market price |
| **Limit orders** | Execute at a specific price (GTC by default) |
| **Stop-Limit orders** | Triggered when price hits stop level *(bonus)* |
| **Direct CLI mode** | Single command via flags (`--symbol`, `--side`, etc.) |
| **Interactive mode** | Guided menu-driven session with prompts *(bonus)* |
| **Rich output** | Colour-coded panels, tables, and status indicators |
| **Structured logging** | Console (INFO) + file (DEBUG) dual-handler logging |
| **Input validation** | Comprehensive checks before every API call |
| **Error handling** | Graceful handling of API errors, network failures, and bad input |
| **Retry logic** | Exponential back-off on transient network errors (3 attempts) |

---

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package metadata
│   ├── client.py            # Binance REST API wrapper (HMAC signing, retries)
│   ├── orders.py            # Order placement logic (market, limit, stop-limit)
│   ├── validators.py        # Input validation functions
│   └── logging_config.py    # Logging setup (console + file)
├── logs/                    # Auto-created log directory
│   └── trading_bot.log      # Detailed log file (DEBUG level)
├── cli.py                   # CLI entry point (Typer + Rich)
├── .env.example             # Template for API credentials
├── .gitignore               # Excludes .env, __pycache__, etc.
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

---

## 🚀 Setup

### Prerequisites

- **Python 3.8+** installed
- A [Binance Futures Testnet](https://testnet.binancefuture.com) account with API credentials

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/trading-bot.git
cd trading-bot/trading_bot
```

### 2. Create and activate a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

```bash
# Copy the example env file
cp .env.example .env    # Linux/macOS
copy .env.example .env  # Windows
```

Edit `.env` and paste your Binance Futures Testnet API key and secret:

```env
BINANCE_TESTNET_API_KEY=your_api_key_here
BINANCE_TESTNET_API_SECRET=your_api_secret_here
```

> **How to get testnet credentials:**
> 1. Go to https://testnet.binancefuture.com
> 2. Log in (you can use a GitHub account)
> 3. Navigate to **API Key** section
> 4. Generate a new API key pair

---

## 📖 Usage

### Direct Command Mode

Place a single order using CLI flags:

```bash
# Market BUY order
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL order
python cli.py order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

# Stop-Limit BUY order (bonus)
python cli.py order --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.001 --price 100000 --stop-price 99500

# With verbose (DEBUG) console output
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --verbose
```

### Interactive Mode (Bonus)

Launch a guided, menu-driven session:

```bash
python cli.py interactive
```

You'll be prompted step-by-step for each field, with validation and confirmation before submission.

### Help

```bash
python cli.py --help
python cli.py order --help
python cli.py interactive --help
```

---

## 📋 Example Output

### Market Order

```
╭──── 📋 Order Request ────────────────╮
│  Symbol        BTCUSDT               │
│  Side          BUY                    │
│  Type          MARKET                 │
│  Quantity      0.001                  │
╰──────────────────────────────────────╯

╭──── ✅ Order Placed Successfully ────╮
│  Order ID      123456789             │
│  Status        FILLED                │
│  Orig Qty      0.001                 │
│  Executed Qty  0.001                 │
│  Avg Price     94250.50              │
╰──────────────────────────────────────╯
```

---

## 📝 Logging

All API interactions are logged to **`logs/trading_bot.log`** at DEBUG level, including:

- Full request parameters (method, URL, params)
- Full response body and HTTP status
- Errors and retry attempts
- Order summaries

Console output shows INFO-level messages by default. Use `--verbose` for DEBUG.

**Sample log entry:**

```
2026-05-01 22:30:15 | INFO     | bot.orders           | Submitting MARKET BUY order for 0.001000 BTCUSDT
2026-05-01 22:30:15 | DEBUG    | bot.client           | API Request  [POST /fapi/v1/order] attempt=1 params={...}
2026-05-01 22:30:16 | DEBUG    | bot.client           | API Response [POST /fapi/v1/order] status=200 body={...}
2026-05-01 22:30:16 | INFO     | bot.orders           | MARKET order placed — orderId=123456789 status=FILLED
```

---

## 🔧 Assumptions

1. **Testnet only** — All API calls target `https://testnet.binancefuture.com`. Never use this bot with real funds without modification.
2. **USDT-M Futures** — The bot uses the `/fapi/v1/` endpoints (USDT-margined futures).
3. **No position management** — The bot places individual orders but does not track open positions or portfolio state.
4. **GTC default** — Limit and Stop-Limit orders default to Good-Till-Cancelled time-in-force.
5. **Symbol validation** — The bot validates format (alphanumeric, non-empty) but does not verify the symbol exists on the exchange before placing the order. The API will return an error for invalid symbols.
6. **Stop-Limit mapping** — Binance Futures now requires conditional orders (STOP, TAKE_PROFIT) to be placed via the **Algo Order API** (`/fapi/v1/algoOrder`) with `algoType=CONDITIONAL`. The CLI uses `STOP_LIMIT` for clarity.
7. **Quantity precision** — The bot sends quantities as-is. For production use, quantities should be rounded to the symbol's step size from exchange info.

---

## 🧪 Supported Order Types

| CLI Type | Binance API Type | Endpoint | Required Fields |
|---|---|---|---|
| `MARKET` | `MARKET` | `/fapi/v1/order` | symbol, side, quantity |
| `LIMIT` | `LIMIT` | `/fapi/v1/order` | symbol, side, quantity, price |
| `STOP_LIMIT` | `STOP` (Algo) | `/fapi/v1/algoOrder` | symbol, side, quantity, price, stop-price |

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP client for REST API calls |
| `typer[all]` | CLI argument parsing |
| `rich` | Terminal formatting (panels, tables, colours) |
| `python-dotenv` | Load `.env` file for API credentials |

---

## 📄 License

This project was built as a demonstration / assessment task. Feel free to use and modify.
