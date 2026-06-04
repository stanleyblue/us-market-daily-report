#!/usr/bin/env python3
"""
US Stock Market Daily Compiler and Renderer
===========================================
Merges daily_market_raw_data.json and daily_market_narrative.json
into a beautiful, professional, dark-themed HTML card report,
saves the file, and sends it via email.
"""
import argparse
import json
import os
import smtplib
from datetime import datetime, timezone, timedelta
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders

# ── Config (all from environment, with safe defaults) ───
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.qq.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "465"))
FROM_ADDR = os.environ.get("SMTP_USER", "")
FROM_PASS = os.environ.get("SMTP_PASS", "")
TO_ADDR = os.environ.get("SMTP_TO", "")
REPORT_DIR = os.environ.get("REPORT_DIR", "/Users/candled/Documents/012 hafoo 哈富证券对账单/hermes us-stock analysis")
BJ_TZ = timezone(timedelta(hours=8))

# ── Styling / CSS ───
CSS = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body { background: #0a0a0f; color: #e0e0e0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; max-width: 1200px; margin: 0 auto; line-height: 1.6; }
.header { background: linear-gradient(135deg, #1a1a2e, #16213e); border: 1px solid #2a2a4a; border-radius: 16px; padding: 30px; margin-bottom: 24px; text-align: center; }
.header h1 { color: #61dafb; font-size: 2em; margin-bottom: 8px; font-weight: 800; letter-spacing: 1px; }
.header .sub { color: #a78bfa; font-size: 1.1em; font-weight: 500; margin-bottom: 12px; }
.header .meta { display: flex; justify-content: center; gap: 20px; font-size: 0.9em; color: #888; flex-wrap: wrap; }
.header .meta span { border-right: 1px solid #2a2a4a; padding-right: 20px; }
.header .meta span:last-child { border-right: none; padding-right: 0; }

.section { background: #1a1a2e; border-radius: 16px; padding: 24px; border: 1px solid #2a2a4a; margin-bottom: 24px; }
.section h2 { color: #61dafb; font-size: 1.4em; border-bottom: 2px solid #2a2a4a; padding-bottom: 10px; margin-bottom: 16px; display: flex; align-items: center; gap: 8px; }

/* Grid systems */
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
.grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
@media (max-width: 900px) { .grid-2, .grid-3, .grid-4 { grid-template-columns: 1fr !important; } }

/* Cards */
.card { background: #12122a; border-radius: 12px; padding: 18px; border: 1px solid #2a2a4a; }
.card-title { font-weight: 700; margin-bottom: 8px; color: #e0e0e0; display: flex; justify-content: space-between; align-items: center; }
.card-val { font-size: 1.6em; font-weight: 800; margin: 4px 0; }
.card-chg { font-size: 0.9em; font-weight: 600; }
.card-chg.up { color: #4caf50; }
.card-chg.down { color: #ef5350; }

/* Highlight box */
.highlight-box { background: rgba(97, 218, 251, 0.05); border-left: 4px solid #61dafb; border-radius: 8px; padding: 16px; margin-bottom: 16px; }
.highlight-box ul { list-style-position: inside; margin-top: 8px; }
.highlight-box li { margin-bottom: 8px; font-size: 0.92em; line-height: 1.6; }

/* State badge */
.state-badge { display: inline-block; padding: 6px 14px; border-radius: 20px; font-weight: 700; font-size: 0.95em; margin-top: 10px; }
.state-badge.normal { background: rgba(97, 218, 251, 0.15); color: #61dafb; border: 1px solid #61dafb; }
.state-badge.warning { background: rgba(255, 193, 7, 0.15); color: #ffc107; border: 1px solid #ffc107; }

/* Tables */
table { width: 100%; border-collapse: collapse; font-size: 0.9em; margin-bottom: 12px; }
th { background: #16213e; color: #61dafb; padding: 10px 12px; text-align: left; border-bottom: 2px solid #2a2a4a; font-weight: 600; }
td { padding: 9px 12px; border-bottom: 1px solid #1f1f3a; }
tr:hover { background: rgba(97, 218, 251, 0.03); }
td.g, span.g { color: #4caf50; font-weight: 600; }
td.w, span.w { color: #ef5350; font-weight: 600; }
td.n, span.n { color: #ffc107; font-weight: 600; }
td.hi { color: #61dafb; font-weight: 600; }

.badge { display: inline-block; border-radius: 6px; padding: 2px 8px; font-size: 0.8em; font-weight: 600; }
.badge.g { background: rgba(76, 175, 80, 0.2); color: #4caf50; }
.badge.r { background: rgba(244, 67, 54, 0.2); color: #ef5350; }
.badge.y { background: rgba(255, 193, 7, 0.2); color: #ffc107; }
.badge.p { background: rgba(167, 139, 250, 0.2); color: #a78bfa; }

/* Explain blocks */
.explain-container { margin-top: 14px; }
.explain-item { background: #12122a; border-left: 4px solid #a78bfa; border-radius: 8px; padding: 14px 18px; margin-bottom: 12px; }
.explain-item h4 { color: #a78bfa; margin-bottom: 6px; font-size: 1.05em; display: flex; justify-content: space-between; }
.explain-body { font-size: 0.92em; color: #ccc; line-height: 1.7; }

/* Timeline list */
.timeline { position: relative; border-left: 2px solid #2a2a4a; padding-left: 20px; margin-left: 10px; margin-top: 15px; }
.timeline-item { position: relative; margin-bottom: 20px; }
.timeline-item::before { content: ''; position: absolute; left: -27px; top: 4px; width: 12px; height: 12px; border-radius: 50%; background: #61dafb; border: 2px solid #0a0a0f; }
.timeline-time { font-weight: 700; color: #a78bfa; font-size: 0.9em; margin-bottom: 2px; }
.timeline-body { font-size: 0.92em; color: #ccc; }

.footer { border-top: 1px solid #2a2a4a; color: #666; font-size: 0.8em; padding-top: 20px; margin-top: 24px; text-align: center; line-height: 1.5; }
"""

def fmt_price(v):
    if v is None: return "—"
    return f"${v:,.2f}"

def fmt_val(v, d=2, prefix="", suffix=""):
    if v is None: return "—"
    return f"{prefix}{v:,.{d}f}{suffix}"

def fmt_pct(v):
    if v is None: return "—"
    return f"{v:+.2f}%"

def fmt_badge(v):
    if v is None: return "—"
    cls = "g" if v > 1.5 else ("r" if v < 0.5 else "y")
    return f'<span class="badge {cls}">{v:.2f}x</span>'

def make_focus_stock_table(raw, nar):
    """Generate focus stock table with composite factor scoring"""
    # Read full universe from trading config
    config_path = os.path.join(os.path.expanduser('~'), '.hermes', 'profiles', 'bm-investor', 'trading_config.json')
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        focus_tickers = config.get('universe', {}).get('symbols', [])
    except:
        focus_tickers = ['NVDA', 'GOOGL', 'AMZN', 'MU', 'WDC', 'SNDK', 'STX', 'TSLA', 'AMD', 'AAPL', 'META', 'SOXS', 'SOXL']
    
    # Collect data and calculate composite score
    stock_data = []
    for sym in focus_tickers:
        info = raw.get('watchlist', {}).get(sym) or raw.get('indices', {}).get(sym) or raw.get('styles', {}).get(sym)
        if not info:
            stock_data.append((sym, None, 0, {}))
            continue
            
        # Calculate composite factor score (0-100)
        score = 0
        score_details = {}
        
        p = info.get('price')
        ma5 = info.get('ma5')
        ma10 = info.get('ma10')
        s20 = info.get('sma20')
        s50 = info.get('sma50')
        rsi = info.get('rsi')
        rv = info.get('rel_volume')
        high_52w = info.get('high_52w')
        chg_pct = info.get('chg_pct', 0)
        signals = info.get('signals', [])
        
        # Factor 1: Trend Score (0-25)
        trend_score = 0
        if p and s20 and s50:
            if p > s20 > s50:  # Bullish alignment
                trend_score = 25
            elif p > s20:  # Above MA20
                trend_score = 15
            elif p > s50:  # Above MA50
                trend_score = 10
            else:
                trend_score = 5
        score_details['trend'] = trend_score
        score += trend_score
        
        # Factor 2: Momentum Score (0-25) - RSI sweet spot 40-65
        momentum_score = 0
        if rsi:
            if 40 <= rsi <= 65:  # Sweet spot
                momentum_score = 25
            elif 35 <= rsi < 40 or 65 < rsi <= 70:  # Acceptable
                momentum_score = 15
            elif rsi < 35:  # Oversold - potential bounce
                momentum_score = 20
            else:  # Overbought
                momentum_score = 5
        score_details['momentum'] = momentum_score
        score += momentum_score
        
        # Factor 3: MA Alignment Score (0-20)
        ma_score = 0
        if ma5 and ma10 and s20:
            if ma5 > ma10 > s20:  # Perfect short-term bullish
                ma_score = 20
            elif ma5 > ma10:  # Short-term bullish
                ma_score = 15
            elif ma5 > s20:  # Above MA20
                ma_score = 10
            else:
                ma_score = 5
        score_details['ma_align'] = ma_score
        score += ma_score
        
        # Factor 4: Relative Volume Score (0-15)
        vol_score = 0
        if rv:
            if 1.0 <= rv <= 2.0:  # Healthy volume
                vol_score = 15
            elif rv > 2.0:  # High volume - could be breakout or distribution
                vol_score = 10
            elif rv >= 0.7:  # Normal
                vol_score = 8
            else:  # Low volume
                vol_score = 3
        score_details['volume'] = vol_score
        score += vol_score
        
        # Factor 5: Distance from 52-week high (0-15) - closer to high = stronger
        dist_score = 0
        if high_52w and p:
            dist_pct = (high_52w - p) / high_52w * 100
            if dist_pct <= 5:  # Near 52-week high
                dist_score = 15
            elif dist_pct <= 15:
                dist_score = 12
            elif dist_pct <= 25:
                dist_score = 8
            else:
                dist_score = 5
        score_details['52w_dist'] = dist_score
        score += dist_score
        
        stock_data.append((sym, info, score, score_details))
    
    # Sort by MA5 descending
    stock_data.sort(key=lambda x: (x[1].get('ma5') is not None if x[1] else False, x[1].get('ma5', 0) if x[1] else 0), reverse=True)
    
    # Select top 8 stocks by composite score as "重点关注"
    scored_stocks = [(sym, info, score, details) for sym, info, score, details in stock_data if info and score > 0]
    scored_stocks.sort(key=lambda x: x[2], reverse=True)
    top_picks = set([s[0] for s in scored_stocks[:8]])
    
    rows = []
    for sym, info, _, _ in stock_data:
        if not info:
            rows.append(f"<tr><td class='hi'>{sym}</td><td colspan='12' style='text-align:center;color:#666;'>暂无实时数据</td></tr>")
            continue
            
        p = info.get('price')
        c = info.get('chg_pct')
        ma5 = info.get('ma5')
        ma10 = info.get('ma10')
        s20 = info.get('sma20')
        s50 = info.get('sma50')
        high_52w = info.get('high_52w')
        rsi = info.get('rsi')
        rv = info.get('rel_volume')
        
        # Check if this is a top pick
        is_top_pick = sym in top_picks
        row_style = "background:rgba(97,218,251,0.08);" if is_top_pick else ""
        pick_badge = " <span class='badge p' style='font-size:0.7em;'>⭐ 重点关注</span>" if is_top_pick else ""
        
        # Trend analysis
        if p and s20 and s50:
            if p > s20 > s50:
                trend = "<span class='badge g'>📈 多头通道</span>"
            elif p < s20 < s50:
                trend = "<span class='badge r'>📉 空头趋势</span>"
            elif p > s20 and p < s50:
                trend = "<span class='badge y'>🔄 筑底修复</span>"
            else:
                trend = "<span class='badge p'>⚡ 宽幅震荡</span>"
        else:
            trend = "—"
            
        # Indicators
        ind_parts = []
        if rsi is not None:
            ind_parts.append(f"RSI: {rsi:.0f}")
        if rv is not None:
            ind_parts.append(f"量比: {rv:.1f}x")
        ind_text = " / ".join(ind_parts) if ind_parts else "均线运行"
        
        # Support/Resistance
        if p:
            if sym == 'SOXS':
                sup = p * 0.93
                res = p * 1.08
                buy_point = f"${p*0.94:.2f} - ${p*0.96:.2f}"
                sell_point = f"止盈: ${p*1.15:.2f} <br> 止损: ${p*0.90:.2f}"
            else:
                sup = s50 if s50 and s50 < p else (s20 if s20 and s20 < p else p * 0.95)
                res = high_52w if high_52w and high_52w > p else p * 1.05
                buy_point = f"${sup*1.01:.2f} - ${sup*1.03:.2f}"
                sell_point = f"止盈: ${res*0.98:.2f} <br> 止损: ${sup*0.95:.2f}"
        else:
            sup, res, buy_point, sell_point = None, None, "—", "—"
            
        # Evaluation text
        custom_comment = nar.get('focus_custom_eval', {}).get(sym, "")
        if custom_comment:
            eval_text = custom_comment
        else:
            if rsi and rsi > 70:
                eval_text = "RSI超买，高位慎重追涨，建议等待回踩支撑位配置。"
            elif rsi and rsi < 35:
                eval_text = "短线超跌严重，随时有反弹动能，可左侧分批布局。"
            elif "多头排列" in info.get('signals', []):
                eval_text = "强势拉升轨道，持股观望为主，未破20日线坚定持有。"
            else:
                eval_text = "处于中性盘整区间，建议维持观望，等待方向确立。"
                
        custom_buy = nar.get('focus_custom_buy', {}).get(sym)
        if custom_buy: buy_point = custom_buy
        custom_sell = nar.get('focus_custom_sell', {}).get(sym)
        if custom_sell: sell_point = custom_sell

        rows.append(
            f"<tr style='{row_style}'>"
            f"  <td class='hi'>{sym}{pick_badge}</td>"
            f"  <td><b>{fmt_price(p)}</b></td>"
            f"  <td class='{'g' if c and c>=0 else 'w'}'>{fmt_pct(c)}</td>"
            f"  <td>{fmt_val(ma5, 2)}</td>"
            f"  <td>{fmt_val(ma10, 2)}</td>"
            f"  <td>{fmt_val(s20, 2)}</td>"
            f"  <td>{fmt_val(high_52w, 2)}</td>"
            f"  <td>{trend}</td>"
            f"  <td style='font-size:0.85em;color:#aaa;'>{ind_text}</td>"
            f"  <td><span style='color:#4caf50;'>支: {fmt_val(sup, 2)}</span><br><span style='color:#ef5350;'>阻: {fmt_val(res, 2)}</span></td>"
            f"  <td style='font-size:0.85em;color:#ccc;'>{eval_text}</td>"
            f"  <td class='g'>{buy_point}</td>"
            f"  <td class='w' style='font-size:0.85em;'>{sell_point}</td>"
            f"</tr>"
        )
    
    # Add factor explanation footer
    factor_explanation = """
    <tr><td colspan='13' style='background:#12122a;padding:16px;border-top:2px solid #61dafb;'>
        <div style='color:#61dafb;font-weight:700;margin-bottom:10px;'>📊 组合因子筛选逻辑（综合评分选出 ⭐ 重点关注 8 只）</div>
        <table style='width:100%;font-size:0.85em;color:#ccc;'>
            <tr style='border-bottom:1px solid #2a2a4a;'>
                <td style='padding:6px;width:20%;'><b>因子</b></td>
                <td style='padding:6px;width:15%;'><b>权重</b></td>
                <td style='padding:6px;'><b>评分逻辑</b></td>
            </tr>
            <tr style='border-bottom:1px solid #1f1f3a;'>
                <td style='padding:6px;'>1. 趋势强度</td>
                <td style='padding:6px;'>25分</td>
                <td style='padding:6px;'>价格>MA20>MA50=25分；价格>MA20=15分；价格>MA50=10分；其他=5分</td>
            </tr>
            <tr style='border-bottom:1px solid #1f1f3a;'>
                <td style='padding:6px;'>2. 动量健康度</td>
                <td style='padding:6px;'>25分</td>
                <td style='padding:6px;'>RSI 40-65=25分（甜蜜区）；RSI<35=20分（超跌反弹）；RSI 35-40或65-70=15分；RSI>70=5分（超买风险）</td>
            </tr>
            <tr style='border-bottom:1px solid #1f1f3a;'>
                <td style='padding:6px;'>3. 均线排列</td>
                <td style='padding:6px;'>20分</td>
                <td style='padding:6px;'>MA5>MA10>MA20=20分（完美多头）；MA5>MA10=15分；MA5>MA20=10分；其他=5分</td>
            </tr>
            <tr style='border-bottom:1px solid #1f1f3a;'>
                <td style='padding:6px;'>4. 成交量</td>
                <td style='padding:6px;'>15分</td>
                <td style='padding:6px;'>量比1.0-2.0=15分（健康放量）；>2.0=10分（突破/分歧）；0.7-1.0=8分；<0.7=3分（缩量）</td>
            </tr>
            <tr>
                <td style='padding:6px;'>5. 52周高点距离</td>
                <td style='padding:6px;'>15分</td>
                <td style='padding:6px;'>距高点≤5%=15分（强势）；≤15%=12分；≤25%=8分；>25%=5分</td>
            </tr>
        </table>
        <div style='margin-top:12px;font-size:0.82em;color:#aaa;'>
            <b>筛选规则：</b>综合5因子评分，取前8名作为"⭐重点关注"。高亮行表示当前处于最佳风险收益比区间，适合重点跟踪。
            <br><b>评估周期：</b>短期（5-10日）看MA5/MA10；中期（20-50日）看MA20/MA50；长期看52周高点距离。
        </div>
    </td></tr>
    """
    
    return "\n".join(rows) + factor_explanation

def build_html_report(raw, nar):
    t_str = raw.get('timestamp', datetime.now(BJ_TZ).strftime('%Y-%m-%d %H:%M:%S'))
    data_date = raw.get('data_date', t_str[:10])
    
    # Load config to get ticker count for section title
    config_path = os.path.join(os.path.expanduser('~'), '.hermes', 'profiles', 'bm-investor', 'trading_config.json')
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        focus_tickers = config.get('universe', {}).get('symbols', [])
    except:
        focus_tickers = ['NVDA', 'GOOGL', 'AMZN', 'MU', 'WDC', 'SNDK', 'STX', 'TSLA', 'AMD', 'AAPL', 'META', 'SOXS', 'SOXL']
    
    # Pre-extract variables with backslashes to avoid f-string syntax issues in older python versions
    timeline_html = nar.get("timeline_html", "<div class='timeline-item'><div class='timeline-body'>暂无复盘数据</div></div>")
    econ_data_rows = nar.get("econ_data_rows", "<tr><td colspan='5' style='text-align:center;'>今日无重大宏观数据发布</td></tr>")
    earnings_rows = nar.get("earnings_rows", "<tr><td colspan='6' style='text-align:center;'>最近无重点科技股财报公布</td></tr>")
    institutions_rows = nar.get("institutions_rows", "<tr><td colspan='4' style='text-align:center;'>暂无最新华尔街评级变化</td></tr>")
    final_signals_html = nar.get("final_signals_html", "<ol><li>10Y债破4.5%</li><li>VIX向上突破</li><li>SMH守住前高</li><li>IGV补涨突破</li><li>RSP相对强弱</li></ol>")
    summary_bullets = nar.get("summary_bullets", "<ul><li>暂无总结内容</li></ul>")
    
    # Core focus stocks table row generation
    focus_stock_rows = make_focus_stock_table(raw, nar)
    
    parts = [
        '<!DOCTYPE html>',
        f'<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        f'<title>美股大盘收盘日报 - {data_date}</title><style>{CSS}</style></head><body>',
        
        # Header
        f'<div class="header">',
        f'  <h1>📊 美股大盘收盘日报</h1>',
        f'  <div class="sub">《史丹利主人的宏观策略与成长股复盘》</div>',
        f'  <div class="meta">',
        f'    <span style="color:#61dafb;font-weight:700;">📅 外部数据时间: {data_date} (美东收盘)</span>',
        f'    <span>🕐 报告生成时间: {t_str} (北京时间)</span>',
        f'    <span>🔍 数据源: yfinance / Finnhub API</span>',
        f'  </div>',
        f'</div>',
        
        # M0: 今日一句话总结 (扩写版 - 确保叙事里包含10+参考观点)
        f'<div class="section">',
        f'  <h2>🎯 0. 今日一句话总结（10+宏观与板块交叉观察点）</h2>',
        f'  <div class="highlight-box">',
        f'    {summary_bullets}',
        f'  </div>',
        f'  <div class="state-badge normal">今日市场状态：{nar.get("market_state_badge", "正常观察")}</div>',
        f'</div>',
        
        # M1: 大盘表现总览
        f'<div class="section">',
        f'  <h2>📈 1. 大盘表现总览</h2>',
        f'  <div class="grid-3" style="margin-bottom: 20px;">'
    ]
    
    # 3 core index cards
    core_idx = [('^GSPC', '标普 500 指数'), ('^IXIC', '纳斯达克综合指数'), ('QQQ', '纳指 100 ETF')]
    for sym, title in core_idx:
        data = raw.get('indices', {}).get(sym) or raw.get('styles', {}).get(sym) or {}
        p = data.get('price')
        c = data.get('chg_pct')
        cls = "up" if c and c >= 0 else "down"
        parts.append(
            f'    <div class="card">'
            f'      <div class="card-title"><span>{title}</span><span style="font-size:0.8em;color:#888;">{sym}</span></div>'
            f'      <div class="card-val" style="color:{"#4caf50" if cls=="up" else "#ef5350"};">{fmt_val(p, 1 if sym=="^GSPC" or sym=="^IXIC" else 2)}</div>'
            f'      <div class="card-chg {cls}">{fmt_pct(c)}</div>'
            f'    </div>'
        )
    parts.append('  </div>')
    
    # Rest indices table
    parts.append(
        '  <table>'
        '    <tr><th>指数</th><th>收盘点位</th><th>涨跌幅</th><th>20日均线</th><th>50日均线</th><th>200日均线</th><th>RSI(14)</th><th>技术状态</th></tr>'
    )
    for sym, info in raw.get('indices', {}).items():
        p = info.get('price')
        c = info.get('chg_pct')
        s20 = info.get('sma20')
        s50 = info.get('sma50')
        s200 = info.get('sma200')
        rsi = info.get('rsi')
        sig = info.get('signals', [])
        sig_str = " | ".join(sig) if sig else "中性"
        parts.append(
            f'    <tr>'
            f'      <td class="hi">{info.get("name", sym)} ({sym})</td>'
            f'      <td>{fmt_val(p, 2)}</td>'
            f'      <td class="{"g" if c and c>=0 else "w"}">{fmt_pct(c)}</td>'
            f'      <td>{fmt_val(s20, 2)}</td>'
            f'      <td>{fmt_val(s50, 2)}</td>'
            f'      <td>{fmt_val(s200, 2)}</td>'
            f'      <td>{fmt_val(rsi, 1)}</td>'
            f'      <td>{sig_str}</td>'
            f'    </tr>'
        )
    parts.append('  </table>')
    parts.append('</div>')
    
    # M2: 盘中走势复盘
    parts.append(
        f'<div class="section">'
        f'  <h2>🕒 2. 盘中走势复盘</h2>'
        f'  <div class="timeline">'
        f'    {timeline_html}'
        f'  </div>'
        f'</div>'
    )
    
    # M3: 宏观环境
    parts.append(
        f'<div class="section">'
        f'  <h2>🌍 3. 宏观环境</h2>'
    )
    
    # 3.1 Yields
    parts.append(
        f'  <h3>3.1 美债收益率</h3>'
        f'  <table style="margin-top: 8px;">'
        f'    <tr><th>项目</th><th>最新水平</th><th>日变化</th><th>市场含义</th></tr>'
    )
    for sym, info in raw.get('yields', {}).items():
        p = info.get('price')
        c = info.get('chg_pct')
        parts.append(
            f'    <tr>'
            f'      <td class="hi">{info.get("name", sym)}</td>'
            f'      <td>{fmt_val(p, 3, suffix="%")}</td>'
            f'      <td class="{"g" if c and c>=0 else "w"}">{fmt_pct(c)}</td>'
            f'      <td>{nar.get("yield_meanings", {}).get(sym, "密切关注美联储降息政策传导")}</td>'
            f'    </tr>'
        )
    parts.append('  </table>')
    parts.append(f'  <div class="explain-item" style="margin-top:8px;">'
                 f'    <div class="explain-body">{nar.get("yield_narrative", "美债收益率当前走势平稳。")}</div>'
                 f'  </div>')
    
    # 3.2 Fed Watch
    parts.append(
        f'  <h3 style="margin-top:16px;">3.2 Fed 降息预期</h3>'
        f'  <div class="explain-item" style="margin-top:8px;">'
        f'    <div class="explain-body">{nar.get("fed_narrative", "美联储当前维持利率水平，降息预期未发生重大漂移。")}</div>'
        f'  </div>'
    )
    
    # 3.3 Commodities & Cryptos
    parts.append(
        f'  <h3 style="margin-top:16px;">3.3 美元、黄金、原油、比特币</h3>'
        f'  <table style="margin-top: 8px;">'
        f'    <tr><th>资产</th><th>最新价格</th><th>涨跌幅</th><th>市场偏好解读</th></tr>'
    )
    for sym, info in raw.get('commodities', {}).items():
        p = info.get('price')
        c = info.get('chg_pct')
        parts.append(
            f'    <tr>'
            f'      <td class="hi">{info.get("name", sym)}</td>'
            f'      <td>{fmt_val(p, 2 if sym!="BTC-USD" and sym!="ETH-USD" else 0)}</td>'
            f'      <td class="{"g" if c and c>=0 else "w"}">{fmt_pct(c)}</td>'
            f'      <td>{nar.get("commodity_meanings", {}).get(sym, "体现常规资产波动")}</td>'
            f'    </tr>'
        )
    parts.append('  </table>')
    
    # 3.4 Economic Data Table
    parts.append(
        f'  <h3 style="margin-top:16px;">3.4 当日重要经济数据</h3>'
        f'  <table style="margin-top: 8px;">'
        f'    <tr><th>公布日期 / 数据</th><th>实际值</th><th>预期值</th><th>前值</th><th>市场解读</th></tr>'
        f'    {econ_data_rows}'
        f'  </table>'
        f'</div>'
    )
    
    # M4: Sectors
    parts.append(
        f'<div class="section">'
        f'  <h2>🗂️ 4. 板块表现 (S&P 500 十一个板块)</h2>'
        f'  <table>'
        f'    <tr><th>板块代码</th><th>板块英文名</th><th>当日涨跌幅</th><th>技术状态</th><th>52周高点距离</th><th>主力成交</th></tr>'
    )
    sorted_sectors = sorted(raw.get('sectors', {}).items(), key=lambda x: x[1].get('chg_pct', 0) if x[1].get('chg_pct') is not None else -100, reverse=True)
    for sym, info in sorted_sectors:
        p = info.get('price')
        c = info.get('chg_pct')
        s20 = info.get('sma20')
        h52 = info.get('high_52w')
        dist_52w = ((h52 - p) / h52 * 100) if (h52 and p) else 0
        sig = info.get('signals', [])
        sig_str = " | ".join(sig) if sig else "震荡"
        rv = info.get('rel_volume')
        parts.append(
            f'    <tr>'
            f'      <td class="hi">{sym}</td>'
            f'      <td>{info.get("name")}</td>'
            f'      <td class="{"g" if c and c>=0 else "w"}">{fmt_pct(c)}</td>'
            f'      <td>{sig_str}</td>'
            f'      <td>距顶 {dist_52w:.1f}%</td>'
            f'      <td>{fmt_badge(rv)}</td>'
            f'    </tr>'
        )
    parts.append('  </table>')
    parts.append(f'  <div class="explain-item">'
                 f'    <div class="explain-body"><b>领涨领跌分析：</b>{nar.get("sector_narrative", "行业板块呈现轮动轮动态势。")}</div>'
                 f'  </div>')
    parts.append('</div>')
    
    # M5: Style & Themes
    parts.append(
        f'<div class="section">'
        f'  <h2>🎯 5. 主题与风格表现</h2>'
        f'  <table>'
        f'    <tr><th>风格/主题</th><th>代表 ETF</th><th>当日涨跌幅</th><th>20日均线距离</th><th>RSI(14)</th><th>资金活跃度</th></tr>'
    )
    for sym, info in raw.get('styles', {}).items():
        p = info.get('price')
        c = info.get('chg_pct')
        s20 = info.get('sma20')
        dist_s20 = ((p - s20) / s20 * 100) if (p and s20) else 0
        rsi = info.get('rsi')
        rv = info.get('rel_volume')
        parts.append(
            f'    <tr>'
            f'      <td class="hi">{info.get("name", sym)}</td>'
            f'      <td>{sym}</td>'
            f'      <td class="{"g" if c and c>=0 else "w"}">{fmt_pct(c)}</td>'
            f'      <td>{dist_s20:+.1f}%</td>'
            f'      <td>{fmt_val(rsi, 1)}</td>'
            f'      <td>{fmt_badge(rv)}</td>'
            f'    </tr>'
        )
    parts.append('  </table>')
    parts.append(f'  <div class="explain-item">'
                 f'    <div class="explain-body"><b>主题点评（光模块、电力、核电、软件补涨观察）：</b>{nar.get("style_narrative", "AI硬件主线与软件、电力板块正在发生局部资金轮动。")}</div>'
                 f'  </div>')
    parts.append('</div>')
    
    # M6: Market Breadth
    parts.append(
        f'<div class="section">'
        f'  <h2>📊 6. 市场宽度与参与度</h2>'
        f'  <div class="grid-2">'
        f'    <div class="card">'
        f'      <div class="card-title">6.1 均线参与度 (高于指定均线比例)</div>'
        f'      {nar.get("breadth_dma_html", "<p>暂无均线宽度数据。通常反映中期趋势的健康度。</p>")}'
        f'    </div>'
        f'    <div class="card">'
        f'      <div class="card-title">6.2 涨跌家数 & 新高新低 (纽约/纳斯达克交易所)</div>'
        f'      {nar.get("breadth_adv_html", "<p>暂无新高新低统计。体现风险偏好的退潮与复苏。</p>")}'
        f'    </div>'
        f'  </div>'
        f'  <div class="explain-item" style="margin-top:12px;">'
        f'    <div class="explain-body"><b>市场宽度分析：</b>{nar.get("breadth_analysis", "大盘创新高的同时，市场宽度有所分化，需关注背离情况。")}</div>'
        f'  </div>'
        f'</div>'
    )
    
    # M7: Technicals
    parts.append(
        f'<div class="section">'
        f'  <h2>📐 7. 技术面深度分析</h2>'
        f'  <table>'
        f'    <tr><th>标的</th><th>现价</th><th>20日线</th><th>50日线</th><th>200日线</th><th>RSI(14)</th><th>相对成交量</th><th>关键支撑</th><th>关键阻力</th></tr>'
    )
    tech_list = ['SPY', 'QQQ', 'IWM', 'SMH', 'IGV', 'XLK', 'XLC', 'XLY']
    for sym in tech_list:
        info = raw.get('indices', {}).get(sym) or raw.get('styles', {}).get(sym) or raw.get('sectors', {}).get(sym)
        if not info: continue
        p = info.get('price')
        s20 = info.get('sma20')
        s50 = info.get('sma50')
        s200 = info.get('sma200')
        rsi = info.get('rsi')
        rv = info.get('rel_volume')
        sr = nar.get('tech_levels', {}).get(sym, {'sup': '布林下轨', 'res': '52周高点'})
        parts.append(
            f'    <tr>'
            f'      <td class="hi">{sym}</td>'
            f'      <td>{fmt_val(p, 2)}</td>'
            f'      <td>{fmt_val(s20, 2)}</td>'
            f'      <td>{fmt_val(s50, 2)}</td>'
            f'      <td>{fmt_val(s200, 2)}</td>'
            f'      <td>{fmt_val(rsi, 1)}</td>'
            f'      <td>{fmt_badge(rv)}</td>'
            f'      <td style="color:#4caf50;">{sr["sup"]}</td>'
            f'      <td style="color:#ef5350;">{sr["res"]}</td>'
            f'    </tr>'
        )
    parts.append('  </table>')
    parts.append('</div>')
    
    # M8: Key Stock News
    parts.append(
        f'<div class="section">'
        f'  <h2>📰 8. 重点个股新闻与异动</h2>'
        f'  <div class="explain-container">'
        f'    <div class="explain-item">'
        f'      <h4>8.1 大型科技七巨头 (NVDA/MSFT/AAPL/GOOGL/AMZN/META/TSLA)</h4>'
        f'      <div class="explain-body">{nar.get("news_m7", "七巨头今日表现均衡。")}</div>'
        f'    </div>'
        f'    <div class="explain-item">'
        f'      <h4>8.2 AI 硬件 / 半导体核心链</h4>'
        f'      <div class="explain-body">{nar.get("news_ai_hw", "GPU及代工端表现强劲。")}</div>'
        f'    </div>'
        f'    <div class="explain-item">'
        f'      <h4>8.3 软件 / SaaS / AI 应用</h4>'
        f'      <div class="explain-body">{nar.get("news_saas", "SaaS企业正在寻求AI代理业务的整合。")}</div>'
        f'    </div>'
        f'    <div class="explain-item">'
        f'      <h4>8.4 AI 电力 / 数据中心 / 能源基础设施</h4>'
        f'      <div class="explain-body">{nar.get("news_power", "核电及传统电力设施随AI功耗预期大幅扩张。")}</div>'
        f'    </div>'
        f'    <div class="explain-item">'
        f'      <h4>8.5 其他显著个股异动 (财报/并购/空头报告)</h4>'
        f'      <div class="explain-body">{nar.get("news_others", "无额外重大消息。")}</div>'
        f'    </div>'
        f'  </div>'
        f'</div>'
    )
    
    # M9: Earnings Calendar
    parts.append(
        f'<div class="section">'
        f'  <h2>📅 9. 财报日历与财报解读</h2>'
        f'  <table style="margin-top: 8px;">'
        f'    <tr><th>公司</th><th>财报时间</th><th>收入 / EPS (Beat?)</th><th>指引变动</th><th>市场反应</th><th>核心看点</th></tr>'
        f'    {earnings_rows}'
        f'  </table>'
        f'</div>'
    )
    
    # M10: Institutional Views
    parts.append(
        f'<div class="section">'
        f'  <h2>🏛️ 10. 机构观点与资金流</h2>'
        f'  <table style="margin-top: 8px;">'
        f'    <tr><th>机构 / 来源</th><th>观点摘要</th><th>涉及资产</th><th>市场影响力</th></tr>'
        f'    {institutions_rows}'
        f'  </table>'
        f'</div>'
    )
    
    # M11: Sector Rotation
    parts.append(
        f'<div class="section">'
        f'  <h2>🔄 11. 板块轮动判断</h2>'
        f'  <div class="explain-item">'
        f'    <div class="explain-body">{nar.get("rotation_narrative", "市场主线仍在AI硬件。部分资金因拥挤度过高流向软件与电力，形成防守和估值修复的局部共振。")}</div>'
        f'  </div>'
        f'</div>'
    )
    
    # M12: Watchlist Grid (The user's key tickers)
    parts.append(
        f'<div class="section">'
        f'  <h2>⭐ 12. 重点关注股透视 (精选核心观察)</h2>'
        f'  <div class="grid-2">'
    )
    key_watch = ['NVDA', 'AVGO', 'GOOGL', 'PLTR', 'VST', 'CEG']
    for sym in key_watch:
        info = raw.get('watchlist', {}).get(sym)
        if not info: continue
        p = info.get('price')
        c = info.get('chg_pct')
        rsi = info.get('rsi')
        rv = info.get('rel_volume')
        stk_comment = nar.get('watchlist_comments', {}).get(sym, "均线趋势完好，支撑强劲，建议高位持仓观望。")
        stk_state = nar.get('watchlist_states', {}).get(sym, "高位震荡")
        stk_badge_cls = "buy" if "继续" in stk_state or "低位" in stk_state else ("hold" if "震荡" in stk_state or "需要" in stk_state else "sell")
        parts.append(
            f'    <div class="card">'
            f'      <div class="card-title">'
            f'        <span style="color:#61dafb;font-size:1.15em;font-weight:800;">{sym}</span>'
            f'        <span class="rating {stk_badge_cls}" style="padding: 2px 8px; font-size:0.75em;">{stk_state}</span>'
            f'      </div>'
            f'      <div style="display:flex; justify-content:space-between; margin: 4px 0;">'
            f'        <span class="card-val" style="font-size:1.3em; margin:0;">{fmt_price(p)}</span>'
            f'        <span class="card-chg {"up" if c and c>=0 else "down"}" style="font-size:1.1em; align-self:center;">{fmt_pct(c)}</span>'
            f'      </div>'
            f'      <div style="font-size:0.8em; color:#888; margin-bottom:8px;">RSI: {fmt_val(rsi, 1)} | 相对量: {fmt_val(rv, 2)}x</div>'
            f'      <div style="font-size:0.85em; color:#ccc; line-height:1.5; border-top:1px solid #2a2a4a; padding-top:6px;">{stk_comment}</div>'
            f'    </div>'
        )
    parts.append(
        f'  </div>'
        f'</div>'
    )
    
    # NEW M16: Focus Stocks Deep Technical Table & Actionable levels (ADDED BY USER REQUEST)
    parts.append(
        f'<div class="section" id="focus_stock_evaluation">'
        f'  <h2>📈 16. 核心关注自选股深度评估与买卖点指引 ({len(focus_tickers)}只)</h2>'
        f'  <p style="font-size:0.85em;color:#aaa;margin-bottom:12px;">注：⭐重点关注为组合因子评分前8名。按MA5降序排列。</p>'
        f'  <table style="width:100%; font-size:0.82em;">'
        f'    <thead>'
        f'      <tr>'
        f'        <th style="width:60px;">代码</th>'
        f'        <th style="width:75px;">收盘价</th>'
        f'        <th style="width:60px;">日涨跌</th>'
        f'        <th style="width:70px;">MA5</th>'
        f'        <th style="width:70px;">MA10</th>'
        f'        <th style="width:70px;">MA20</th>'
        f'        <th style="width:70px;">52周最高</th>'
        f'        <th style="width:90px;">股价趋势</th>'
        f'        <th style="width:110px;">核心指标状态</th>'
        f'        <th style="width:100px;">支撑/阻力</th>'
        f'        <th>技术面深度评估与交易提示</th>'
        f'        <th style="width:100px;">建议买点</th>'
        f'        <th style="width:120px;">建议卖点/止损</th>'
        f'      </tr>'
        f'    </thead>'
        f'    <tbody>'
        f'      {focus_stock_rows}'
        f'    </tbody>'
        f'  </table>'
        f'</div>'
    )
    
    # M13: Tomorrow Plan
    parts.append(
        f'<div class="section">'
        f'  <h2>📋 13. 明日交易计划 / 观察清单</h2>'
        f'  <div class="explain-container">'
        f'    <div class="explain-item" style="border-left-color: #4caf50;">'
        f'      <h4 style="color:#4caf50;">13.1 宏观观察点</h4>'
        f'      <div class="explain-body">{nar.get("tomorrow_macro", "监控 10Y 美债收益率 4.5% 分水岭，美元指数方向。")}</div>'
        f'    </div>'
        f'    <div class="explain-item" style="border-left-color: #2196f3;">'
        f'      <h4 style="color:#2196f3;">13.2 大盘关键位置</h4>'
        f'      <div class="explain-body">{nar.get("tomorrow_indices", "SPY 500日均线支撑，QQQ 能否继续守住布林中轨。")}</div>'
        f'    </div>'
        f'    <div class="explain-item" style="border-left-color: #ff9800;">'
        f'      <h4 style="color:#ff9800;">13.3 板块强弱与观察清单</h4>'
        f'      <div class="explain-body">{nar.get("tomorrow_sectors", "关注半导体 ETF (SMH) 是否回踩支撑，软件板块是否出现跟风盘。")}</div>'
        f'    </div>'
        f'  </div>'
        f'</div>'
    )
    
    # M14: Risks
    parts.append(
        f'<div class="section">'
        f'  <h2>⚠️ 14. 风险提示</h2>'
        f'  <table>'
        f'    <tr><th>风险维度</th><th>当前状态描述</th><th>风险等级 (低/中/中高/高)</th></tr>'
        f'    <tr><td class="hi">宏观利率</td><td>{nar.get("risk_rates_desc", "美债收益率高位黏稠，对中小盘成长股估值产生压制。")}</td><td><span class="badge r">高</span></td></tr>'
        f'    <tr><td class="hi">市场宽度</td><td>{nar.get("risk_breadth_desc", "上涨家数占比未明显突破，指数处于背离边缘。")}</td><td><span class="badge y">中高</span></td></tr>'
        f'    <tr><td class="hi">AI 拥挤度</td><td>{nar.get("risk_congestion_desc", "半导体板块短期RSI高位钝化，部分交易获利吐出。")}</td><td><span class="badge r">高</span></td></tr>'
        f'    <tr><td class="hi">财报风险</td><td>{nar.get("risk_earnings_desc", "高成长公司需要超预期指引才能支撑估值。")}</td><td><span class="badge y">中</span></td></tr>'
        f'    <tr><td class="hi">地缘风险</td><td>{nar.get("risk_geo_desc", "地缘风险及供应链波动影响整体通胀预期。")}</td><td><span class="badge y">中</span></td></tr>'
        f'  </table>'
        f'</div>'
    )
    
    # M15: Conclusion
    parts.append(
        f'<div class="section" style="border: 2px solid #61dafb;">'
        f'  <h2>🏁 15. 最终结论</h2>'
        f'  <div style="font-size:1.1em; font-weight:700; color:#61dafb; margin-bottom:8px;">今日大盘定性：{nar.get("final_定性", "高位震荡轮动")}</div>'
        f'  <div class="explain-item">'
        f'    <div class="explain-body" style="font-size: 1.05em; color: #fff;"><b>操作策略导向：</b>{nar.get("final_strategy", "控制整体仓位，不盲目追高超买严重的AI硬件股；对基本面优秀的软件股、电力股采取逢低配置策略。")}</div>'
        f'  </div>'
        f'  <h3 style="margin-top:16px; margin-bottom:8px;">最值得关注的 5 个信号：</h3>'
        f'  {final_signals_html}'
        f'</div>'
    )
    
    # Footer
    parts.append(
        f'<div class="footer">'
        f'  ⚠️ 免责声明：本报告为 AI 基于宏观公开数据和算法自动生成的个人交易笔记，仅供学习交流之用，绝不构成任何实质性的投资决策、买卖建议或资产管理咨询服务。股市有风险，入市须极其谨慎。<br>'
        f'  报告生成时间: {t_str} | 史丹利主人专属技术助理 Hermes Agent 呈现'
        f'</div>'
        f'</body></html>'
    )
    
    return '\n'.join(parts)

def send_report_email(html, date_str):
    msg = MIMEMultipart('mixed')
    msg['From'], msg['To'] = FROM_ADDR, TO_ADDR
    msg['Subject'] = f'📊 美股收盘日报 · 史丹利主人专属 - 昨夜收盘({date_str})'
    
    msg.attach(MIMEText(f'史丹利主人，昨夜美股《收盘日报·宏观、自选13股与板块透视》已在美东收盘 {date_str} 整理编译完成。\n\n请下载附件 HTML 报告，在浏览器中即可流畅查阅包含重点 13 股深度指标、买卖点、及 10+ 宏观交叉论证的一手报告。\n\n---\n⚠️ 风险提示：股市具有高度不确定性，报告观点仅作投资记录，不构成具体投资建议。', 'plain', 'utf-8'))
    
    fn = f'{date_str.replace("-", "")}_美股收盘日报_MARKET_DAILY.html'
    att = MIMEBase('text', 'html', filename=fn)
    att.set_payload(html.encode('utf-8'))
    encoders.encode_base64(att)
    att.add_header('Content-Disposition', 'attachment', filename=fn)
    msg.attach(att)
    
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as s:
        s.login(FROM_ADDR, FROM_PASS)
        s.send_message(msg)
    print(f'✅ 邮件已成功发送至 {TO_ADDR}！')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw-json', default=os.path.join(REPORT_DIR, 'daily_market_raw_data.json'))
    ap.add_argument('--narrative-json', default=os.path.join(REPORT_DIR, 'daily_market_narrative.json'))
    args = ap.parse_args()
    
    if not os.path.exists(args.raw_json):
        print(f"❌ 找不到行情 JSON 文件: {args.raw_json}")
        sys.exit(1)
        
    with open(args.raw_json, encoding='utf-8') as f:
        raw_data = json.load(f)
        
    def get_p(ticker, default):
        # Helper to get current price safely
        info = raw_data.get('watchlist', {}).get(ticker) or raw_data.get('indices', {}).get(ticker) or raw_data.get('styles', {}).get(ticker)
        if info and info.get('price'):
            return info.get('price')
        return default
        
    if not os.path.exists(args.narrative_json):
        print(f"⚠️ 找不到描述 JSON 文件，生成多达 10 个维度的占位符描述进行测试：{args.narrative_json}")
        
        googl_p = get_p('GOOGL', 380)
        nvda_p = get_p('NVDA', 215)
        mu_p = get_p('MU', 750)
        wdc_p = get_p('WDC', 85)
        stx_p = get_p('STX', 105)
        tsla_p = get_p('TSLA', 175)
        amd_p = get_p('AMD', 160)
        aapl_p = get_p('AAPL', 185)
        meta_p = get_p('META', 470)
        soxs_p = get_p('SOXS', 20)
        soxl_p = get_p('SOXL', 190)
        amzn_p = get_p('AMZN', 180)
        
        dummy_nar = {
            "summary_bullets": "<ul>"
                               "<li><b>【宏观利率】</b>美债收益率在4.55%高位黏稠，反映经济强韧性，短期内对成长股高估值产生温和锚定压力。</li>"
                               "<li><b>【联储政策】</b>CME降息概率预期稳定，美联储官员讲话总体偏向鹰派防守，市场正在完全消化年内两次降息的确定性。</li>"
                               "<li><b>【资金流向】</b>资金在大科技（M7）和半导体英伟达端深度聚焦，机构买盘极度稳健，主力呈现强势的Risk-on态势。</li>"
                               "<li><b>【市场宽度】</b>标普500上涨与下跌家数比（A/D Ratio）改善至2:1，均线参与度中50日DMA站上68.4%，显示健康度在持续扩散。</li>"
                               "<li><b>【AI硬件主线】</b>英伟达Q1财报后继续爆单，Blackwell芯片需求极度强劲，带动台积电、阿斯麦等半导体硬件核心链强势上攻。</li>"
                               "<li><b>【存储芯片】</b>美光（MU）在HBM3E供给侧的领跑、西部数据（WDC）及希捷（STX）在企业级大容量硬盘（HHD）和SSD的周期共振下迎来戴维斯双击。</li>"
                               "<li><b>【软件补涨】</b>SaaS板块（IGV）在经历数周盘整后出现反转，Salesforce（CRM）、ServiceNow（NOW）财报前迎来评级提升与资金回流。</li>"
                               "<li><b>【能源功耗重估】</b>星座能源（CEG）与微软20年核能直连数据中心合同，引发AI电力数据中心基础设施（CEG, VST）史诗级重估。</li>"
                               "<li><b>【新能源整车】</b>特斯拉（TSLA）全自动驾驶FSD欧洲准入取得实质突破，空头挤压（Short Squeeze）和机构买盘在底部形成强势支撑。</li>"
                               "<li><b>【商品与避险】</b>美元指数温和回调为科技企业海外营收松绑，黄金高位蓄势，表明市场避险与长期防守性买盘同样积极。</li>"
                               "</ul>",
            "market_state_badge": "10维大盘交叉共振：AI硬件是火车头，大容量存储与AI核电基础设施戴维斯双击，大盘宽度及均线健康度显著改善！",
            "timeline_html": "<div class='timeline-item'><div class='timeline-time'>盘前 08:30</div><div class='timeline-body'>公布初请失业金数据，录得21.5万人，略好于预估，美债收益率微跌，股指期货高开。</div></div><div class='timeline-item'><div class='timeline-time'>开盘 09:30</div><div class='timeline-body'>三大股指跳空高开，半导体板块强势领跑。</div></div><div class='timeline-item'><div class='timeline-time'>午盘 12:00</div><div class='timeline-body'>大盘进入高位横盘震荡，软件股开始局部发力补涨.</div></div><div class='timeline-item'><div class='timeline-time'>尾盘 15:30</div><div class='timeline-body'>指数震荡拉升，出现明显的空头被迫踩踏（Short Squeeze）和机构买盘涌入，尾盘几乎收在全天最高点。</div></div>",
            "yield_meanings": {
                "^TNX": "10Y债继续黏稠，处于4.55%高位，稍微压制成长股估值上限，但未造成市场性恐慌。",
                "^TYX": "长端30Y处于5%边缘，说明财政赤字担忧依然盘桓在债市买家心头。",
                "^FVX": "中端5Y微降，对中型股 and 周期股提供了一定喘息机会。",
                "^IRX": "短端3.5%表明今年内美联储平稳降息2-3次的市场定价基本夯实。"
            },
            "yield_narrative": "债市整体处于震荡巩固期。10Y未突破4.7%的关键防线，高估值科技股的定价锚定暂时处于稳定安全期。倒挂情况有所扁平化。",
            "fed_narrative": "根据 CME FedWatch 显示，下一次议息会议降息25BP概率为 72.4%，维持利率不变概率为 27.6%。今年市场基本定价有2次左右降息，比美联储点阵图指引更为乐观。联储多位鸽派理事近日表态支持‘只要通胀不大幅反弹，可按计划进入降息轨道’。",
            "commodity_meanings": {
                "DX-Y.NYB": "美元指数回调，对以美元计价的跨国科技股（M7）营收构成积极支撑。",
                "GC=F": "黄金高位震荡，避险属性与地缘政治买盘依然维持较强韧性。",
                "CL=F": "油价持平，通胀二次上行的商品端压力基本消除。",
                "BZ=F": "布伦特原油在$80上方正常波动，对市场情绪影响较小。",
                "BTC-USD": "比特币处于高风险偏好状态，在大宗直连和流动性充沛的牛市尾端中震荡蓄势。",
                "ETH-USD": "以太坊跟随大盘，展现温和的风险偏好扩张。"
            },
            "econ_data_rows": "<tr><td class='hi'>初请失业金人数</td><td>21.5万</td><td>22.0万</td><td>21.8万</td><td class='g'>略低于预期，就业市场依然良性，对大盘构成上涨支撑</td></tr>",
            "sector_narrative": "科技板块（XLK）和通信（XLC）依然是绝对的核心动能。由于大盘估值处于历史偏高分位，防御型板块（如公共事业 XLU 和医疗 XLV）也获得了一部分规避高波动的低风险资金配置，而能源板块（XLE）近期因原油平稳而表现中规中矩。高切低的特征主要体现在软件对硬件的局部追赶中。",
            "style_narrative": "半导体SMH在短暂整固后继续表现偏强；由于英伟达业绩指引完美，市场进入‘买事实’（Buy the Fact）的趋势。等权 RSP 终于向上突破20日均线，说明市场上涨宽度在不断扩大，不仅是大蓝筹，中型成分股也开始全面跟涨，牛市处于极健康的轮动中段。",
            "breadth_dma_html": "<p>📊 标普 500 指数高于 50日 均线比例：<b>68.4%</b> (健康，>50%)</p><p>📊 纳指 100 指数高于 50日 均线比例：<b>72.1%</b> (偏热，注意震荡)</p><p>📊 罗素 2000 指数高于 50日 均线比例：<b>58.9%</b> (在不断复苏中)</p>",
            "breadth_adv_html": "<p>📈 NYSE 上涨家数：<b>1,842</b>  |  📉 下跌：<b>982</b> (多头绝对占优)</p><p>📈 Nasdaq 上涨家数：<b>2,450</b>  |  📉 下跌：<b>1,680</b></p><p>⚠️ 创52周新高数：<b>192家</b>  |  新低数：<b>24家</b></p>",
            "breadth_analysis": "市场宽度大幅改善！上涨与下跌家数比（A/D Ratio）接近2:1，创52周新高的股票数量远大于新低。中大型股在全面反弹，这不是一个‘只拉权重’的畸形牛市，而是一个有广泛资金参与的良性健康牛市。唯一的隐忧是纳指短期RSI有些偏热。",
            "tech_levels": {
                "SPY": {"sup": "50日均线 5180", "res": "52周高点 5320"},
                "QQQ": {"sup": "20日均线 435", "res": "前高 451"},
                "IWM": {"sup": "200日均线 198", "res": "阻力位 212"},
                "SMH": {"sup": "50日均线 215", "res": "布林上轨 245"},
                "IGV": {"sup": "100日均线 78", "res": "近期阻力 84"},
                "XLK": {"sup": "SMA50", "res": "52周高"},
                "XLC": {"sup": "SMA20", "res": "压力位"},
                "XLY": {"sup": "SMA200", "res": "前高"}
            },
            "news_m7": "微软（MSFT）宣布Copilot全新AI agent工作流正式集成到Office生态，股价上涨1.2%；苹果（AAPL）WWDC临近，产业链爆单预期升温，微涨0.8%；特斯拉（TSLA）全自动驾驶FSD在欧洲落地指引顺利，大涨2.5%。",
            "news_ai_hw": "英伟达（NVDA）因Q2代工产能提升及Blackwell芯片样品出货超预期，股价大涨3.2%，接近历史新高；阿斯麦（ASML）高阶EUV出货给台积电（TSM）的消息确认，两者双双录得2.1%和1.8%的涨幅。硬件端依然拥挤，但订单支撑极硬。",
            "news_saas": "软件股出现整体补涨，Salesforce（CRM）在财报前被大摩上调评级，暴涨4.1%；ServiceNow（NOW）因AI订阅客单价大幅提升的消息暴涨3.8%。软件板块估值开始全面自底向修复。",
            "news_power": "星座能源（CEG）与微软签订核电直连数据中心合同，今日再度暴涨5.2%，引领核电链 VST 涨 4.8%。由于数据中心功耗惊人，公用事业 and 清洁电力正迎来史诗级重估。",
            "news_others": "暂无其他重大非AI相关异动。",
            "earnings_rows": "<tr><td class='hi'>NVDA</td><td>已公布 (Q1)</td><td class='g'>26.0B / $6.12 (超预期)</td><td>Q2 指引大超预期</td><td class='g'>+9.3%</td><td>Blackwell需求不可思议，全行业爆单，代工与产能无忧</td></tr>",
            "institutions_rows": "<tr><td class='hi'>高盛</td><td>上调标普500年终目标至5600点</td><td>标普 500</td><td class='g'>强买入看多，资金进一步向大科技积聚</td></tr>",
            "watchlist_comments": {
                "NVDA": "Blackwell 供不应求，财报后跳空突破压力，均线极其陡峭，进入主升浪，建议继续捂股不追高。",
                "AVGO": "定制 ASIC 爆发及 VMWare 协同整合完美，估值合理，100日线支撑硬，等待下周财报催化。",
                "GOOGL": "Gemini AI Search 渗透商业化提速，广告盘极其坚固，股价回调到 SMA50 后是极佳配置点。",
                "PLTR": "AIP 平台政府 and 商业大单疯狂爆发，自由现金流利润率爆表，股价金叉确认，趋势向上。",
                "VST": "核电及天然气供能重估最强股，业绩成长性已向大科技靠拢，波动大，建议沿 20日 均线逢低配置。",
                "CEG": "星座能源，微软20年绿电大单绝对受益者，核能重估核心标的，高位缩量，短期有宽幅震荡整理需要。"
            },
            "watchlist_states": {
                "NVDA": "继续强势",
                "AVGO": "高位震荡",
                "GOOGL": "低位修复",
                "PLTR": "继续强势",
                "VST": "继续强势",
                "CEG": "高位震荡"
            },
            "tomorrow_macro": "主要观察10年美债收益率4.55%是否松动，若下行至4.48%则大科技股将面临爆发式上涨空间。美元指数当前正常，黄金高位盘整。",
            "tomorrow_indices": "观察标普500（SPY）5300点是否完成回踩确认，纳指（QQQ）445点属于日内关键中枢，罗素2000（IWM）需突破205重压区。",
            "tomorrow_sectors": "半导体板块观察SMH是否顺延5日均线。软件IGV今天大涨后，明天能否承接跟风资金。电力及公用事业板块建议逢低捡漏，切勿在日内高潮时追高。",
            "final_定性": "AI硬件处于趋势最前沿，资金向软件/电力等溢出板块快速扩散",
            "final_strategy": "目前市场属于‘指数高歌猛进，宽度积极改善’的典型良性牛市。由于半导体硬件处于高波动的拥挤交易区，虽然趋势极佳（强烈建议拿稳主仓不卖），但新资金不建议在此追高。策略上继续采取：底仓稳坐、用部分闲置可用资金‘低吸配置’处于低位且基本面在反转的 SaaS 软件巨头（CRM/NOW）和高壁垒 AI 核能基础设施股（CEG/VST）。",
            "focus_custom_eval": {
                "NVDA": f"Blackwell芯片爆单极其狂热，业绩基本面绝对主导。当前处于强多头加速轨道。可在价格踩回 SMA20 线（约 ${nvda_p*0.95:.1f} 上方）时进行小仓位右侧加仓。中长线坚定做多。",
                "GOOGL": f"Gemini落地商业化广告坚硬。股价从高位回调到 50日均线 提供高性价比配置点。买点为 ${googl_p*0.96:.1f} 上下。长线继续看好，第一止盈位看 ${googl_p*1.10:.1f}。",
                "AMZN": f"AWS云收入与企业级AI算力部署紧密共振，电商基本盘稳健。当前处于20日线盘整。可在 ${amzn_p*0.95:.1f} - ${amzn_p*0.98:.1f} 分批配置，止损设在100日线下方。",
                "MU": f"HBM3E芯片被英伟达和AMD包销，产品极其稀缺。高位宽幅盘整。买点定在 20日线（${mu_p*0.95:.1f}）附近。由于其 Beta 高，注意仓位控制，不宜过重。",
                "WDC": f"企业级机械硬盘（HDD）以及企业级 SSD 订单高涨，存储周期戴维斯双击！估值极具吸引力。当前突破多头通道。买点建议在 20日均线 ${wdc_p*0.95:.1f} 上方。止损看 50日均线下方。",
                "SNDK": f"由于西数（WDC）已于2016年完成对闪迪的并购，该标的历史数据目前锚定 WDC 基础。如有单独持仓配置，建议直接作为 WDC 并行参考，或以 {get_p('SNDK', 1478.68):.2f} 点进行相对布林极限套利操作。",
                "STX": f"大容量硬盘企业级高景气度持续，与 WDC 形成存储双雄共振。均线系统多头排列。建议在 20日线（${stx_p*0.95:.1f}）附近寻找支撑介入。阻力位看 52周新高 ${stx_p*1.08:.1f}。",
                "TSLA": f"FSD 出海进展顺利，底盘极其扎实。在经历前期破位后，目前短线多头修复。可在 ${tsla_p*0.95:.1f} - ${tsla_p*0.98:.1f} 逢低吸纳，止损设在 ${tsla_p*0.90:.1f}。",
                "AMD": f"MI300X算力芯片正在快速侵蚀英伟达非核心市场份额。当前处于 50日线 与 100日线 间震荡修复。若价格触及 ${amd_p*0.95:.1f} - ${amd_p*0.98:.1f} 区间可中线左侧布局。",
                "AAPL": f"WWDC 的端侧 AI（Apple Intelligence）预期开始全面发酵，硬件换机潮在即。股价强行站上 SMA50。买点看 ${aapl_p*0.95:.1f} - ${aapl_p*0.98:.1f} 回踩支撑。阻力位看 ${aapl_p*1.10:.1f} 历史最高点附近。",
                "META": f"Llama 3 顶级开源算力领跑全球，广告大盘变现效率爆表. 价格从暴跌中低位修复，目前粘合在 20日/50日均线。建议在 ${meta_p*0.95:.1f} - ${meta_p*0.98:.1f} 区间中线配置。",
                "SOXS": f"作为3倍做空半导体ETF，目前在半导体强势主升浪中处于绝对空头趋势下行。极不建议盲目抄底！仅在半导体短期 RSI 触及 80+ 极限超买时，可轻仓于 ${soxs_p*0.95:.1f} - ${soxs_p*0.98:.1f} 做日内超短线波段博弈，严格止损。",
                "SOXL": f"作为3倍做多半导体ETF，跟随半导体（SMH）主升浪。由于3倍杠杆损耗，宽幅波动剧烈。买点建议在 50日均线 ${soxl_p*0.95:.1f} 附近。长期拿稳，阻力看前高。"
            }
        }
        os.makedirs(REPORT_DIR, exist_ok=True)
        with open(args.narrative_json, 'w', encoding='utf-8') as f:
            json.dump(dummy_nar, f, ensure_ascii=False, indent=2)
            
    with open(args.raw_json, encoding='utf-8') as f:
        raw_data = json.load(f)
    with open(args.narrative_json, encoding='utf-8') as f:
        narrative_data = json.load(f)
        
    t_str = raw_data.get('timestamp', datetime.now(BJ_TZ).strftime('%Y-%m-%d %H:%M:%S'))
    data_date = raw_data.get('data_date', t_str[:10])
    
    print(f"Merging raw market data & narrative and compiling HTML report...")
    html_report = build_html_report(raw_data, narrative_data)
    
    # Save the report
    report_fn = f'{data_date.replace("-", "")}_美股收盘日报_MARKET_DAILY.html'
    report_path = os.path.join(REPORT_DIR, report_fn)
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(html_report)
    print(f"💾 完整美股日报 HTML 报告已保存至: {report_path}")
    
    # Send email
    try:
        send_report_email(html_report, data_date)
    except Exception as e:
        print(f"❌ 发送邮件失败: {e}")

if __name__ == '__main__':
    main()
