# Trading Bot

Small Python CLI I put together for placing **MARKET**, **LIMIT**, **STOP_MARKET**, and **STOP_LIMIT** orders on the Binance Futures Testnet (USDT-M).

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper
│   ├── orders.py          # Order placement and response output
│   ├── validators.py      # CLI input checks
│   └── logging_config.py  # Console + file logging
├── logs/
│   └── bot.log            # Created on first run
├── cli.py                 # CLI entry point
├── server.py              # Local JSON API for the React UI
├── frontend/              # React + Vite browser UI
├── .env.example           # API credential template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign in with GitHub
3. Navigate to **API Management** → click **Generate**
4. Copy your **API Key** and **API Secret**

### 2. Clone and install

```bash
git clone https://github.com/yourusername/trading_bot.git
cd trading_bot

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

If you want the React UI, install Node.js too so `npm install` and `npm run dev` work in the `frontend/` folder.

### 3. Configure credentials

```bash
cp .env.example .env
```

Edit `.env`:
```
BINANCE_API_KEY=your_actual_api_key
BINANCE_API_SECRET=your_actual_api_secret
```

---

## How to Run

### React UI
```bash
python3 server.py
```

In another terminal:
```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL in your browser while the Python server keeps running.

### Interactive mode
```bash
python cli.py --interactive
```

This opens a small prompt flow and lets you pick the order type from a menu.

### MARKET Order (BUY)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### MARKET Order (SELL)
```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.1
```

### LIMIT Order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 110000
```

### STOP_MARKET Order
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --price 80000
```

### STOP_LIMIT Order
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --price 79500 --stop-price 80000
```

---

## Example Output

```
--------------------------------------------------
  ORDER REQUEST SUMMARY
--------------------------------------------------
  Symbol    : BTCUSDT
  Side      : BUY
  Type      : MARKET
  Quantity  : 0.01
--------------------------------------------------

==================================================
  ORDER RESPONSE
==================================================
  Order ID          : 3278194821
  Symbol            : BTCUSDT
  Side              : BUY
  Type              : MARKET
  Requested Qty     : 0.01
  Executed Qty      : 0.01
  Avg Price         : 105340.50
  Status            : FILLED
==================================================

  ✓  Order placed successfully! (orderId=3278194821)
```

---

## Logging

All activity is logged to `logs/bot.log` (rotating, max 5 MB × 3 files).

- **DEBUG** - full request params and raw API responses
- **INFO** - order events
- **ERROR** - validation errors, API errors, network failures

Console shows INFO and above. File captures everything.

---

## CLI Arguments

| Argument     | Required | Description                                |
|--------------|----------|--------------------------------------------|
| `--symbol`   | Yes      | Trading pair (e.g. `BTCUSDT`)              |
| `--side`     | Yes      | `BUY` or `SELL`                            |
| `--type`     | Yes      | `MARKET`, `LIMIT`, `STOP_MARKET`, or `STOP_LIMIT` |
| `--quantity` | Yes      | Order quantity (e.g. `0.01`)               |
| `--price`    | Conditional | Required for `LIMIT`, `STOP_MARKET`, and `STOP_LIMIT` |
| `--stop-price` | Conditional | Required for `STOP_LIMIT`              |
| `--interactive` | No | Opens the prompt-based menu flow |

---

## Error Handling

| Scenario              | Behaviour                                         |
|-----------------------|---------------------------------------------------|
| Invalid side/type     | `ValidationError` — exits with clear message      |
| Missing price on LIMIT| `ValidationError` — exits with clear message      |
| API error (e.g. -1121)| Logs error, prints failure message, exits code 1  |
| Network timeout       | Catches `requests.Timeout`, logs and exits        |
| Missing credentials   | Detects empty `.env` and exits before any call    |

---

## Notes

- USDT-M Futures only (endpoint: `/fapi/v1/order`)
- `timeInForce` defaults to `GTC` for LIMIT orders
- No position or balance pre-check before placing (testnet has auto-funded balances)
- Quantity precision is passed as-is; Binance enforces `stepSize` and returns `-1111` if invalid
- The React UI talks to `server.py` on `http://127.0.0.1:8000`

---

## Requirements

```
requests>=2.31.0
python-dotenv>=1.0.0
```

Python 3.10+ recommended.
