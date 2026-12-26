---
name: stock-picker-momentum
description: >
  Filters market universe (NIFTY 50 / NIFTY 100), applies liquidity guidelines (Price > 100 INR,
  Volume > 1M, circuit/earnings exclusion), and selects high-momentum pullback continuation setups.
  Use when selecting candidate stocks, finding swing trade setups, or screening momentum opportunities.
---

# Stock Picker Momentum

## Overview
Identifies high-momentum, structure-aligned stock picks in the Indian equity market (NSE).
It applies strict universe filters (Nifty 50/100, Price > ₹100, Volume > 1M), excludes high-risk events (earnings within 5 days, recent circuit hits), conducts **360° forensic negative screening and news-price reaction correlation** to eliminate value/macro traps (e.g. merger overhang, global IT discretionary cuts, commodity dumping), and picks pullback continuation opportunities with clean domestic catalysts after confirmed Break of Structure (BOS) events.

## When to use this skill
- When asked to pick, suggest, or recommend stocks for trading or investment.
- When searching for high-momentum swing trade opportunities with robust fundamental & news backing.
- When building a watchlist of structure-aligned stocks with proven relative strength.
- When evaluating setup quality against liquidity, earnings exclusion, and forensic narrative filters.

Do **NOT** use this skill for executing brokerage orders (use `zerodha-kite-executor`) or portfolio allocation calculation (use `portfolio-rebalancer`).

## Inputs / Prerequisites
- Daily market scanner output or stock ticker list.
- Earnings release calendar, recent 30-to-90 day news flow, and 10-day price history.

## Workflow

### Step 1 — Apply Universe & Liquidity Filters
Verify target stock meets all liquidity criteria per [references/universe-filters.md](references/universe-filters.md):
- [ ] Part of NIFTY 50 or NIFTY 100 index (Cash segment).
- [ ] Stock price > ₹100 (Waived for established NIFTY 100 large-caps with Market Cap > ₹20,000 Cr & Volume > 1M).
- [ ] 20-day Average Daily Volume > 1,000,000 shares.

### Step 2 — Forensic Negative Screening & Narrative Vetting (Gate 1 & Gate 2)
Reject any stock that fails the forensic checks per [references/forensic-catalyst-audit.md](references/forensic-catalyst-audit.md):
- [ ] **NO Merger / Restructuring Overhang** (e.g. HDFC Bank CDR compression).
- [ ] **NO Global Macro / IT Discretionary Tech Slowdown** (e.g. US enterprise tech capex cuts).
- [ ] **NO Global Commodity Glut / Dumping** (e.g. Chinese steel margin squeeze).
- [ ] **NO Unfavorable News-Price Reaction** (ensure positive news resulted in institutional accumulation, not distribution).
- [ ] Earnings release NOT scheduled within 5 trading days.
- [ ] NO Upper or lower circuit hit in the last 10 trading days.
- [ ] ADX(14) ≥ 20 and price NOT squeezed between 20 EMA and 50 EMA.

### Step 3 — Verify Domestic Catalyst & Technical Structure (Gate 3 & Gate 4)
1. Confirm verifiable domestic growth catalyst (Pricing power, RoE ≥ 18%, multi-month order backlog).
2. Pass candidate stock through `technical-regime-analyzer`:
   - Confirm Nifty 50 is in **Trending Up** or Sideways-Consolidation regime.
   - Confirm stock is forming higher highs and higher lows above 20 & 50 EMAs with ADX > 25.
   - Confirm valid BOS breakout and clean retracement into demand zone.

### Step 4 — Define Trade Plan & Position Limits
Construct the exact trade parameter plan:
- **Entry Price**: Confirmed bullish candle close above previous candle high in demand zone.
- **Stop Loss**: Below demand zone low $- 0.3\%$ buffer.
- **Targets**:
  - Target 1 (1:1.5 R:R): Exit 50% position, move SL to breakeven.
  - Target 2 (1:2.5+ R:R): Exit remaining 50% or trail with 20 EMA.
- **Concentration Check**: Verify new entry does not push sector weight over 30%.

## Verification
Confirm stock picker output includes:
- [ ] Liquidity verification (Price > ₹100, Vol > 1M).
- [ ] Forensic negative check confirmation (zero merger overhang, zero macro tech drag).
- [ ] News vs past price reaction correlation analysis.
- [ ] Regime score verification (≥ 0.60).
- [ ] Specific Entry Price, Stop Loss, Target 1, and Target 2 values with R:R $\ge 1:2$.

## References
- [references/universe-filters.md](references/universe-filters.md) — Universe rules, earnings exclusion specs, and R:R target rules.
- [references/forensic-catalyst-audit.md](references/forensic-catalyst-audit.md) — Forensic negative vetting, news-price correlation, and catalyst verification specs.
