# 📈 Stocker — Next-Generation Trading Platform

Stocker is a full-stack stock trading simulation platform built with **Flask** and **MongoDB**. It supports real-time-simulated trade execution, portfolio tracking, and market insights within a sleek, dark-themed UI.

---

## 🗂️ Project Structure

```
stocker/
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
└── templates/
    ├── base.html           # Shared layout (sidebar, navbar, ticker)
    ├── index.html          # Landing page
    ├── login.html          # Authentication - Sign In
    ├── register.html       # Authentication - Register
    ├── dashboard.html      # Main dashboard with stats & overview
    ├── trade.html          # Trade execution page
    ├── portfolio.html      # Portfolio tracker with donut chart
    ├── history.html        # Full transaction history
    └── market.html         # Market overview - all stocks
```

---

## ⚙️ Tech Stack

| Layer      | Technology                     |
|------------|-------------------------------|
| Backend    | Python / Flask 3.x             |
| Database   | MongoDB (via PyMongo)          |
| Frontend   | Jinja2 + CSS + Vanilla JS      |
| Auth       | Werkzeug bcrypt password hash  |
| Charts     | Chart.js (CDN)                 |
| Fonts      | Syne + JetBrains Mono (Google) |

---

## 🍃 MongoDB Collections

### `users`
```json
{
  "_id":        ObjectId,
  "username":   "string (unique)",
  "email":      "string (unique)",
  "password":   "hashed string",
  "full_name":  "string",
  "balance":    100000.00,
  "created_at": ISODate,
  "role":       "user"
}
```

### `trades`
```json
{
  "_id":       ObjectId,
  "user_id":   "string (ref users._id)",
  "symbol":    "AAPL",
  "action":    "buy | sell",
  "quantity":  10,
  "price":     189.50,
  "total":     1895.00,
  "timestamp": ISODate
}
```

### `portfolio`
```json
{
  "_id":       ObjectId,
  "user_id":   "string (ref users._id)",
  "symbol":    "AAPL",
  "quantity":  10,
  "avg_price": 189.50
}
```

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.9+
- MongoDB running locally (or MongoDB Atlas URI)

### 2. Install MongoDB (local)
```bash
# macOS
brew tap mongodb/brew && brew install mongodb-community
brew services start mongodb-community

# Ubuntu
sudo apt install mongodb
sudo systemctl start mongodb
```

### 3. Set Up the Project
```bash
cd stocker
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configure Environment
```bash
cp .env.example .env
# Edit .env and set your SECRET_KEY and MONGO_URI
```

### 5. Run the App
```bash
python app.py
# Visit: http://localhost:5000
```

---

## 🌐 Deploying to AWS EC2

```bash
# On EC2 (Ubuntu)
sudo apt update && sudo apt install python3-pip python3-venv nginx -y

# Clone your repo and set up
cd /home/ubuntu/stocker
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# Or use systemd service for production
```

### MongoDB Atlas (Cloud)
```bash
# In .env
MONGO_URI=mongodb+srv://<user>:<password>@cluster0.xxxxx.mongodb.net/stocker
```

---

## 🔐 Security Features (Scenario 1)
- **Bcrypt** password hashing via `werkzeug.security`
- **Flask sessions** with a secure secret key
- Role-based user model (extensible to admin)
- Input validation on all forms

## ⚡ Real-Time Trading (Scenario 2)
- Price simulation with ±3% random variation per request
- Atomic balance updates using MongoDB `$inc`
- Upsert-based portfolio management (weighted average buy price)
- Full transaction log in `trades` collection

## 📊 Portfolio Tracking (Scenario 3)
- Live P&L calculation per position
- Weighted average cost basis tracking
- Interactive allocation donut chart (Chart.js)
- Per-position return % with color-coded indicators

---

## 📸 Pages

| Route        | Description                        |
|--------------|------------------------------------|
| `/`          | Landing page                       |
| `/register`  | Create account (starts with $100K) |
| `/login`     | Sign in                            |
| `/dashboard` | Overview, stats, market snapshot   |
| `/trade`     | Buy / sell stocks                  |
| `/portfolio` | Holdings, P&L, allocation chart    |
| `/market`    | All 20 stocks with live prices     |
| `/history`   | Full transaction history           |
| `/api/price/<symbol>` | JSON price API           |

---

## 💡 Notes
- Prices are **simulated** (±3% random variation per request) — for a production app, integrate a real market data API such as Alpha Vantage, Polygon.io, or Yahoo Finance.
- Starting balance is **$100,000 virtual USD** per new user.
- All monetary calculations use Python `float` — for production use `decimal.Decimal` or store cents as integers.
