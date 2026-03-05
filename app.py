from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from bson.objectid import ObjectId
from dotenv import load_dotenv
import os
import random
import string

load_dotenv()  # Load variables from .env file

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'stocker-secret-key')

# MongoDB Connection
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(MONGO_URI)
db = client['stocker']

# Collections
users_col = db['users']
trades_col = db['trades']
portfolio_col = db['portfolio']
watchlist_col = db['watchlist']

# Indexes
users_col.create_index('username', unique=True)
users_col.create_index('email', unique=True)

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def logged_in():
    return 'user_id' in session

def current_user():
    if logged_in():
        return users_col.find_one({'_id': ObjectId(session['user_id'])})
    return None

def get_mock_price(symbol):
    """Simulate a real-time stock price with slight random variation."""
    base_prices = {
        'AAPL': 189.50, 'GOOGL': 175.20, 'MSFT': 415.30, 'TSLA': 245.80,
        'AMZN': 198.60, 'NVDA': 875.40, 'META': 520.10, 'NFLX': 632.90,
        'AMD':  168.20, 'INTC':  30.15,  'BABA':  82.40,  'UBER':  75.60,
        'LYFT': 14.80,  'SNAP':  14.20,  'TWTR': 54.20,   'PYPL': 60.40,
        'SQ':   68.90,  'SHOP': 100.20,  'ZM':   62.10,   'SPOT': 362.00
    }
    base = base_prices.get(symbol.upper(), 100.00)
    change_pct = random.uniform(-0.03, 0.03)
    return round(base * (1 + change_pct), 2)

def get_stock_info(symbol):
    names = {
        'AAPL': 'Apple Inc.',        'GOOGL': 'Alphabet Inc.',     'MSFT': 'Microsoft Corp.',
        'TSLA': 'Tesla Inc.',         'AMZN': 'Amazon.com Inc.',    'NVDA': 'NVIDIA Corp.',
        'META': 'Meta Platforms',     'NFLX': 'Netflix Inc.',       'AMD':  'Advanced Micro Devices',
        'INTC': 'Intel Corp.',        'BABA': 'Alibaba Group',      'UBER': 'Uber Technologies',
        'LYFT': 'Lyft Inc.',          'SNAP': 'Snap Inc.',          'PYPL': 'PayPal Holdings',
        'SQ':   'Block Inc.',         'SHOP': 'Shopify Inc.',       'ZM':   'Zoom Video',
        'SPOT': 'Spotify Technology', 'TWTR': 'Twitter/X Corp.'
    }
    price = get_mock_price(symbol)
    change = round(random.uniform(-5.0, 5.0), 2)
    change_pct = round((change / price) * 100, 2)
    return {
        'symbol': symbol.upper(),
        'name': names.get(symbol.upper(), symbol.upper() + ' Corp.'),
        'price': price,
        'change': change,
        'change_pct': change_pct,
        'volume': random.randint(1_000_000, 50_000_000),
        'market_cap': f"${round(price * random.uniform(0.5e9, 3e12) / 1e9, 1)}B"
    }

# ─────────────────────────────────────────────
# Auth Routes
# ─────────────────────────────────────────────

@app.route('/')
def index():
    if logged_in():
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username  = request.form.get('username', '').strip()
        email     = request.form.get('email', '').strip()
        password  = request.form.get('password', '')
        full_name = request.form.get('full_name', '').strip()

        if not all([username, email, password, full_name]):
            flash('All fields are required.', 'error')
            return render_template('register.html')

        if users_col.find_one({'$or': [{'username': username}, {'email': email}]}):
            flash('Username or email already exists.', 'error')
            return render_template('register.html')

        user = {
            'username':   username,
            'email':      email,
            'password':   generate_password_hash(password),
            'full_name':  full_name,
            'balance':    100_000.00,  # Starting balance $100k
            'created_at': datetime.utcnow(),
            'role':       'user'
        }
        result = users_col.insert_one(user)
        session['user_id']  = str(result.inserted_id)
        session['username'] = username
        flash('Account created successfully! Welcome to Stocker.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = users_col.find_one({'username': username})
        if user and check_password_hash(user['password'], password):
            session['user_id']  = str(user['_id'])
            session['username'] = username
            flash('Welcome back, ' + user['full_name'] + '!', 'success')
            return redirect(url_for('dashboard'))

        flash('Invalid username or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# ─────────────────────────────────────────────
# Dashboard
# ─────────────────────────────────────────────

@app.route('/dashboard')
def dashboard():
    if not logged_in():
        return redirect(url_for('login'))

    user = current_user()
    user_id = session['user_id']

    # Portfolio summary
    holdings = list(portfolio_col.find({'user_id': user_id}))
    total_invested = sum(h['quantity'] * h['avg_price'] for h in holdings)
    total_current  = 0
    enriched = []
    for h in holdings:
        info = get_stock_info(h['symbol'])
        current_val = h['quantity'] * info['price']
        total_current += current_val
        pnl = current_val - (h['quantity'] * h['avg_price'])
        enriched.append({**h, **info, 'current_value': current_val, 'pnl': round(pnl, 2)})

    portfolio_pnl = round(total_current - total_invested, 2)

    # Recent trades
    recent_trades = list(trades_col.find({'user_id': user_id}).sort('timestamp', -1).limit(5))

    # Market overview
    market = [get_stock_info(s) for s in ['AAPL','GOOGL','MSFT','TSLA','NVDA','AMZN']]

    return render_template('dashboard.html',
        user=user,
        holdings=enriched,
        recent_trades=recent_trades,
        market=market,
        total_invested=round(total_invested, 2),
        total_current=round(total_current, 2),
        portfolio_pnl=portfolio_pnl,
        portfolio_pnl_pct=round((portfolio_pnl / total_invested * 100) if total_invested else 0, 2)
    )

# ─────────────────────────────────────────────
# Trade Routes
# ─────────────────────────────────────────────

@app.route('/trade', methods=['GET', 'POST'])
def trade():
    if not logged_in():
        return redirect(url_for('login'))

    user = current_user()
    user_id = session['user_id']
    result_msg = None

    if request.method == 'POST':
        symbol   = request.form.get('symbol', '').upper().strip()
        action   = request.form.get('action')       # buy / sell
        quantity = int(request.form.get('quantity', 0))

        if not symbol or quantity <= 0:
            flash('Invalid trade parameters.', 'error')
        else:
            info  = get_stock_info(symbol)
            price = info['price']
            total = round(price * quantity, 2)

            if action == 'buy':
                if user['balance'] < total:
                    flash(f'Insufficient balance. Need ${total:,.2f}, have ${user["balance"]:,.2f}', 'error')
                else:
                    # Deduct balance
                    users_col.update_one({'_id': ObjectId(user_id)}, {'$inc': {'balance': -total}})

                    # Update portfolio (upsert)
                    holding = portfolio_col.find_one({'user_id': user_id, 'symbol': symbol})
                    if holding:
                        new_qty = holding['quantity'] + quantity
                        new_avg = round((holding['avg_price'] * holding['quantity'] + price * quantity) / new_qty, 4)
                        portfolio_col.update_one({'_id': holding['_id']}, {'$set': {'quantity': new_qty, 'avg_price': new_avg}})
                    else:
                        portfolio_col.insert_one({'user_id': user_id, 'symbol': symbol, 'quantity': quantity, 'avg_price': price})

                    # Log trade
                    trades_col.insert_one({
                        'user_id': user_id, 'symbol': symbol, 'action': 'buy',
                        'quantity': quantity, 'price': price, 'total': total,
                        'timestamp': datetime.utcnow()
                    })
                    flash(f'✅ Bought {quantity} shares of {symbol} at ${price:,.2f} (Total: ${total:,.2f})', 'success')
                    return redirect(url_for('trade'))

            elif action == 'sell':
                holding = portfolio_col.find_one({'user_id': user_id, 'symbol': symbol})
                if not holding or holding['quantity'] < quantity:
                    flash(f'Not enough shares to sell. You own {holding["quantity"] if holding else 0} shares.', 'error')
                else:
                    users_col.update_one({'_id': ObjectId(user_id)}, {'$inc': {'balance': total}})
                    new_qty = holding['quantity'] - quantity
                    if new_qty == 0:
                        portfolio_col.delete_one({'_id': holding['_id']})
                    else:
                        portfolio_col.update_one({'_id': holding['_id']}, {'$set': {'quantity': new_qty}})

                    trades_col.insert_one({
                        'user_id': user_id, 'symbol': symbol, 'action': 'sell',
                        'quantity': quantity, 'price': price, 'total': total,
                        'timestamp': datetime.utcnow()
                    })
                    flash(f'✅ Sold {quantity} shares of {symbol} at ${price:,.2f} (Total: ${total:,.2f})', 'success')
                    return redirect(url_for('trade'))

    user = current_user()  # refresh balance
    popular = [get_stock_info(s) for s in ['AAPL','GOOGL','MSFT','TSLA','NVDA','META','AMZN','NFLX']]
    holdings = list(portfolio_col.find({'user_id': user_id}))
    return render_template('trade.html', user=user, popular=popular, holdings=holdings)

# ─────────────────────────────────────────────
# Portfolio
# ─────────────────────────────────────────────

@app.route('/portfolio')
def portfolio():
    if not logged_in():
        return redirect(url_for('login'))

    user = current_user()
    user_id = session['user_id']
    holdings = list(portfolio_col.find({'user_id': user_id}))

    enriched = []
    total_invested = 0
    total_current  = 0
    for h in holdings:
        info = get_stock_info(h['symbol'])
        current_val = h['quantity'] * info['price']
        invested    = h['quantity'] * h['avg_price']
        pnl         = current_val - invested
        pnl_pct     = (pnl / invested * 100) if invested else 0
        total_invested += invested
        total_current  += current_val
        enriched.append({
            **h, **info,
            'invested': round(invested, 2),
            'current_value': round(current_val, 2),
            'pnl': round(pnl, 2),
            'pnl_pct': round(pnl_pct, 2)
        })

    return render_template('portfolio.html',
        user=user, holdings=enriched,
        total_invested=round(total_invested, 2),
        total_current=round(total_current, 2),
        total_pnl=round(total_current - total_invested, 2),
        total_pnl_pct=round(((total_current - total_invested) / total_invested * 100) if total_invested else 0, 2)
    )

# ─────────────────────────────────────────────
# Trade History
# ─────────────────────────────────────────────

@app.route('/history')
def history():
    if not logged_in():
        return redirect(url_for('login'))
    user = current_user()
    user_id = session['user_id']
    trades = list(trades_col.find({'user_id': user_id}).sort('timestamp', -1))
    return render_template('history.html', user=user, trades=trades)

# ─────────────────────────────────────────────
# Market / Stock Search
# ─────────────────────────────────────────────

@app.route('/market')
def market():
    if not logged_in():
        return redirect(url_for('login'))
    user = current_user()
    symbols = ['AAPL','GOOGL','MSFT','TSLA','NVDA','META','AMZN','NFLX','AMD','INTC',
               'BABA','UBER','LYFT','SNAP','PYPL','SQ','SHOP','ZM','SPOT']
    stocks = [get_stock_info(s) for s in symbols]
    return render_template('market.html', user=user, stocks=stocks)

# ─────────────────────────────────────────────
# API Endpoints
# ─────────────────────────────────────────────

@app.route('/api/price/<symbol>')
def api_price(symbol):
    if not logged_in():
        return jsonify({'error': 'Unauthorized'}), 401
    info = get_stock_info(symbol)
    return jsonify(info)

@app.route('/api/portfolio/chart')
def api_portfolio_chart():
    if not logged_in():
        return jsonify({'error': 'Unauthorized'}), 401
    user_id = session['user_id']
    holdings = list(portfolio_col.find({'user_id': user_id}))
    data = []
    for h in holdings:
        info = get_stock_info(h['symbol'])
        data.append({'symbol': h['symbol'], 'value': round(h['quantity'] * info['price'], 2)})
    return jsonify(data)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)