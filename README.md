# US Stock Market Daily Report Generator

自动美股收盘日报生成系统，基于 yfinance + Finnhub 数据源，生成包含 40 只核心自选股的深度技术分析报告。

## 功能特性

- 📊 **40 只核心自选股** - 覆盖半导体、AI、数据中心、核电、矿业等 11 个板块
- 📈 **5 因子组合评分** - 趋势、动量、均线、成交量、52 周高点距离
- ⭐ **重点关注筛选** - 自动筛选前 8 名高亮显示
- 📧 **邮件自动发送** - 支持 QQ 邮箱 SMTP
- 🌙 **深色主题** - 专业级暗色 HTML 报告

## 核心文件

| 文件 | 说明 |
|------|------|
| `us_market_daily_fetch.py` | 数据抓取 + 技术指标计算 |
| `us_market_daily_compile.py` | HTML 报告编译 + 邮件发送 |

## 依赖安装

```bash
pip install yfinance pandas
```

## 环境变量

```bash
export SMTP_HOST="smtp.qq.com"
export SMTP_PORT="465"
export SMTP_USER="your@qq.com"
export SMTP_PASS="your_smtp_password"
export SMTP_TO="recipient@example.com"
```

## 使用方法

### 1. 抓取数据

```bash
python us_market_daily_fetch.py
```

输出：`daily_market_raw_data.json`

### 2. 生成报告

```bash
python us_market_daily_compile.py
```

输出：`YYYYMMDD_美股收盘日报_MARKET_DAILY.html` + 邮件发送

## 组合因子评分逻辑

| 因子 | 权重 | 评分规则 |
|------|------|----------|
| 趋势强度 | 25 分 | 价格>MA20>MA50=25；价格>MA20=15；价格>MA50=10 |
| 动量健康度 | 25 分 | RSI 40-65=25（甜蜜区）；RSI<35=20（超跌反弹）；RSI>70=5（超买） |
| 均线排列 | 20 分 | MA5>MA10>MA20=20（完美多头）；MA5>MA10=15 |
| 成交量 | 15 分 | 量比 1.0-2.0=15（健康放量）；>2.0=10（突破/分歧） |
| 52 周高点距离 | 15 分 | 距高点≤5%=15（强势）；≤15%=12；≤25%=8 |

**筛选规则：** 综合 5 因子评分，取前 8 名作为 "⭐ 重点关注"。

## 40 只核心自选股

**半导体:** NVDA, AMD, MU, AVGO, MRVL, INTC, SOXL, SOXS  
**存储:** MU, WDC, STX, SNDK  
**光模块:** GLW, AAOI, NVTS  
**数据中心:** VRT, SMCI, DELL, NBIS, IREN  
**电力基建:** ETN, PWR, HUBB, GEV  
**矿业/铀:** FCX, TECK, SCCO, MP, UUUU  
**核电:** SMR, OKLO  
**太空/国防/AI:** PLTR, RKLB, ASTS, LUNR, BKSY  
**大盘科技:** AAPL, GOOGL, META, AMZN, TSLA

## 配置文件

股票池配置位于 `~/.hermes/profiles/bm-investor/trading_config.json`

## License

MIT
