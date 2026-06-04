#!/usr/bin/env python3
"""
US Stock Market Daily Data Fetcher
===================================
Fetches daily prices, historical OHLCV data, computes technical indicators,
and outputs a consolidated JSON of market raw data.
"""
import json
import math
import os
import sys
import time
from datetime import datetime, timezone, timedelta
import pandas as pd
import yfinance as yf

BJ_TZ = timezone(timedelta(hours=8))
OUTPUT_DIR = '/Users/candled/Documents/012 hafoo 哈富证券对账单/hermes us-stock analysis'
OUTPUT_FILE = os.path.join(OUTPUT_DIR, 'daily_market_raw_data.json')

# Ticker Lists
INDICES = {
    'SPY': 'S&P 500 ETF',
    'QQQ': 'Nasdaq 100 ETF',
    'IWM': 'Russell 2000 ETF',
    'DIA': 'Dow Jones ETF',
    'SMH': 'Semiconductor ETF',
    '^VIX': 'Volatility Index',
    '^SOX': 'PHLX Semiconductor Index',
    '^GSPC': 'S&P 500 Index',
    '^IXIC': 'Nasdaq Composite Index'
}

YIELDS = {
    '^TNX': '10-Yr Treasury Yield',
    '^TYX': '30-Yr Treasury Yield',
    '^FVX': '5-Yr Treasury Yield',
    '^IRX': '13-Week Treasury Yield'
}

COMMODITIES = {
    'DX-Y.NYB': 'US Dollar Index',
    'GC=F': 'Gold Futures',
    'CL=F': 'Crude Oil Futures',
    'BZ=F': 'Brent Crude Futures',
    'BTC-USD': 'Bitcoin',
    'ETH-USD': 'Ethereum'
}

SECTORS = {
    'XLK': 'Information Technology',
    'XLC': 'Communication Services',
    'XLY': 'Consumer Discretionary',
    'XLF': 'Financials',
    'XLI': 'Industrials',
    'XLV': 'Health Care',
    'XLP': 'Consumer Staples',
    'XLE': 'Energy',
    'XLU': 'Utilities',
    'XLB': 'Materials',
    'XLRE': 'Real Estate'
}

STYLES = {
    'SMH': 'Semiconductors',
    'IGV': 'Tech-Software',
    'CIBR': 'Cybersecurity',
    'CLOU': 'Cloud Computing',
    'BOTZ': 'AI & Robotics',
    'IWO': 'Small Cap Growth',
    'IWN': 'Small Cap Value',
    'RSP': 'S&P 500 Equal Weight',
    'QQQ': 'Nasdaq 100',
    'VTV': 'Value ETF'
}

# Read full universe from trading_config.json
CONFIG_PATH = os.path.join(os.path.expanduser('~'), '.hermes', 'profiles', 'bm-investor', 'trading_config.json')

def load_universe_from_config():
    """Load full 40-stock universe from trading_config.json"""
    try:
        with open(CONFIG_PATH, 'r') as f:
            config = json.load(f)
        return config.get('universe', {}).get('symbols', [])
    except Exception as e:
        print(f"Warning: Could not load config from {CONFIG_PATH}: {e}")
        # Fallback to original 13
        return ['NVDA', 'GOOGL', 'AMZN', 'MU', 'WDC', 'SNDK', 'STX', 'TSLA', 'AMD', 'AAPL', 'META', 'SOXS', 'SOXL']

# The user's focus stocks - now reads all 40 from config
CORE_FOCUS_STOCKS = load_universe_from_config()

WATCH_STOCKS = CORE_FOCUS_STOCKS  # Use full universe

def calc_technicals(df):
    if df is None or len(df) < 20:
        return {}
    
    close = df['Close']
    volume = df['Volume'] if 'Volume' in df else None
    
    latest_price = close.iloc[-1]
    prev_price = close.iloc[-2] if len(close) >= 2 else latest_price
    chg_pct = ((latest_price / prev_price) - 1) * 100
    
    # MA periods
    ma5 = close.rolling(5).mean().iloc[-1] if len(close) >= 5 else None
    ma10 = close.rolling(10).mean().iloc[-1] if len(close) >= 10 else None
    sma20 = close.rolling(20).mean().iloc[-1] if len(close) >= 20 else None
    sma50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else None
    sma100 = close.rolling(100).mean().iloc[-1] if len(close) >= 100 else None
    sma200 = close.rolling(200).mean().iloc[-1] if len(close) >= 200 else None
    ma365 = close.rolling(365).mean().iloc[-1] if len(close) >= 365 else None
    
    # RSI (14)
    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rsi = None
    if len(close) >= 14 and loss.iloc[-1] != 0:
        rsi = float(100 - 100 / (1 + gain.iloc[-1] / loss.iloc[-1]))
        
    # MACD
    e12 = close.ewm(span=12).mean()
    e26 = close.ewm(span=26).mean()
    macd_line = e12 - e26
    signal_line = macd_line.ewm(span=9).mean()
    
    macd_val = macd_line.iloc[-1] if len(macd_line) > 0 else None
    sig_val = signal_line.iloc[-1] if len(signal_line) > 0 else None
    macd_hist = macd_val - sig_val if (macd_val is not None and sig_val is not None) else None
    
    macd_hist_prev = (macd_line.iloc[-2] - signal_line.iloc[-2]) if len(macd_line) >= 2 else None
    macd_hist_trend = "expanding" if (macd_hist is not None and macd_hist_prev is not None and abs(macd_hist) > abs(macd_hist_prev)) else "contracting"
    
    # Bollinger Bands
    bb_std = close.rolling(20).std().iloc[-1] if len(close) >= 20 else None
    bb_upper = sma20 + 2 * bb_std if (sma20 and bb_std) else None
    bb_lower = sma20 - 2 * bb_std if (sma20 and bb_std) else None
    
    # Volume metrics
    volume_today = int(volume.iloc[-1]) if volume is not None and not pd.isna(volume.iloc[-1]) else None
    volume_sma20 = float(volume.rolling(20).mean().iloc[-1]) if (volume is not None and len(volume) >= 20) else None
    rel_volume = float(volume_today / volume_sma20) if (volume_today and volume_sma20 and volume_sma20 > 0) else None
    
    high_52w = float(close.rolling(min(len(close), 252)).max().iloc[-1])
    low_52w = float(close.rolling(min(len(close), 252)).min().iloc[-1])
    
    signals = []
    if sma20 and sma50 and sma200:
        if sma20 > sma50 > sma200:
            signals.append("多头排列")
        elif sma20 < sma50 < sma200:
            signals.append("空头排列")
            
    if macd_val is not None and sig_val is not None:
        signals.append("金叉" if macd_val > sig_val else "死叉")
        
    if rel_volume:
        if rel_volume > 1.5:
            signals.append("放量")
        elif rel_volume < 0.5:
            signals.append("缩量")
            
    return {
        'price': float(latest_price),
        'prev_price': float(prev_price),
        'chg_pct': float(chg_pct),
        'ma5': float(ma5) if ma5 else None,
        'ma10': float(ma10) if ma10 else None,
        'sma20': float(sma20) if sma20 else None,
        'sma50': float(sma50) if sma50 else None,
        'sma100': float(sma100) if sma100 else None,
        'sma200': float(sma200) if sma200 else None,
        'ma365': float(ma365) if ma365 else None,
        'rsi': float(rsi) if rsi else None,
        'macd': float(macd_val) if macd_val else None,
        'signal': float(sig_val) if sig_val else None,
        'macd_hist': float(macd_hist) if macd_hist else None,
        'macd_hist_trend': macd_hist_trend,
        'bb_upper': float(bb_upper) if bb_upper else None,
        'bb_lower': float(bb_lower) if bb_lower else None,
        'volume': volume_today,
        'volume_sma20': volume_sma20,
        'rel_volume': rel_volume,
        'high_52w': high_52w,
        'low_52w': low_52w,
        'signals': signals
    }

def fetch_data():
    all_tickers = list(INDICES.keys()) + list(YIELDS.keys()) + list(COMMODITIES.keys()) + list(SECTORS.keys()) + list(STYLES.keys()) + WATCH_STOCKS
    # Deduplicate
    all_tickers = sorted(list(set(all_tickers)))
    
    print(f"Downloading historical data for {len(all_tickers)} tickers...")
    
    try:
        data = yf.download(all_tickers, period="1y", group_by="ticker", timeout=30)
    except Exception as e:
        print(f"Error during batch download: {e}. Trying individually...")
        data = {}
        for t in all_tickers:
            try:
                data[t] = yf.Ticker(t).history(period="1y")
            except:
                data[t] = None
                
    results = {
        'timestamp': datetime.now(BJ_TZ).strftime('%Y-%m-%d %H:%M:%S'),
        'data_date': None,  # Reference date of raw data
        'indices': {},
        'yields': {},
        'commodities': {},
        'sectors': {},
        'styles': {},
        'watchlist': {}
    }
    
    # Find reference date from SPY/GSPC
    ref_df = None
    try:
        if isinstance(data, pd.DataFrame) and 'SPY' in data.columns.levels[0]:
            ref_df = data['SPY']
        elif '^GSPC' in data:
            ref_df = data['^GSPC']
    except:
        pass
        
    if ref_df is not None and not ref_df.empty:
        results['data_date'] = ref_df.index[-1].strftime('%Y-%m-%d')
    else:
        results['data_date'] = datetime.now(timezone(timedelta(hours=-5))).strftime('%Y-%m-%d') # Default Eastern Time
        
    for t in all_tickers:
        # Get df
        df = None
        if isinstance(data, dict):
            df = data.get(t)
        else:
            try:
                if t in data.columns.levels[0]:
                    df = data[t].dropna(subset=['Close'])
            except:
                pass
                
        if df is None or df.empty:
            try:
                df = yf.Ticker(t).history(period="1y").dropna(subset=['Close'])
            except Exception as e:
                print(f"Failed to fetch {t}: {e}")
                continue
                
        tech = calc_technicals(df)
        if not tech:
            continue
            
        # Classify into results
        if t in INDICES:
            results['indices'][t] = {**tech, 'name': INDICES[t]}
        if t in YIELDS:
            results['yields'][t] = {**tech, 'name': YIELDS[t]}
        if t in COMMODITIES:
            results['commodities'][t] = {**tech, 'name': COMMODITIES[t]}
        if t in SECTORS:
            results['sectors'][t] = {**tech, 'name': SECTORS[t]}
        if t in STYLES:
            results['styles'][t] = {**tech, 'name': STYLES[t]}
        if t in WATCH_STOCKS:
            results['watchlist'][t] = tech

    # Ensure output dir exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
        
    print(f"Data successfully saved to {OUTPUT_FILE} (Data Date: {results['data_date']})")

if __name__ == '__main__':
    fetch_data()
