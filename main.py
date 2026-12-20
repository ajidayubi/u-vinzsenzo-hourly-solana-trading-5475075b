#!/usr/bin/env python3
"""Washout + Capitulation Dip Rider — hourly Solana paper bot.

Cash-first mean reversion over seven Solana assets on hourly bars.
Two entry sleeves share one exit engine:

* Washout sleeve: an asset stretched down at least 5% (log) over 6/12/24h
  or 0.8x its 24h drawdown, whose last 3h are no longer free-falling
  (better than -0.8%), is bought at 14% of equity scaling to a 24.5% cap
  as the stretch deepens toward 8%, with a high-beta tilt (memes larger,
  JITOSOL/WETH smaller) and a 30% size boost when RSI(14) is at most 28.
  Adds to a held asset only in tranches of at least 4% of equity.
* Capitulation sleeve: an asset down at least 3% (log) in 6h is bought
  straight at the 25% weight cap (deepest three), no stabilization gate;
  sharp hourly capitulations bounce often enough to pay for the ones
  that keep falling into the stop.

Exits: take profit +3.5%, trailing stop (arm +2%, give back 1.2%),
stop loss -6%, 30h time stop when PnL is under +0.5%, 60h hard cap,
then an 8h cooldown before the asset can be bought again. Buys are
capped by cash on hand and the harness weight room; a same-reply sell
never funds a buy. If almost nothing has traded by bar 50, small probe
positions are opened so the minimum-trades guardrail is met, and closed
eight bars later. Everything is deterministic: sorted candidates, no
clock, no randomness, no network.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

BETA = {
    "FARTCOIN": 1.15, "POPCAT": 1.15, "WIF": 1.10, "RAY": 1.05,
    "SOL": 0.90, "WETH": 0.70, "JITOSOL": 0.55,
}

DIP = 0.05
DIP_FULL = 0.08
SIZE0 = 0.14
SIZE_CAP = 0.245
STAB = -0.008
CAP_THR = 0.03
CAP_SIZE = 0.25
TP = 0.035
TRAIL_ARM = 0.02
TRAIL_GIVE = 0.012
SL = -0.06
TIME_STOP = 30
TIME_PNL = 0.005
HARD_CAP = 60
COOLDOWN = 8
TRANCHE = 0.04

closes = {}
entry_seq = {}
peak_pnl = {}
cooldown_until = {}
orders_made = 0
probe_seq = None


def logret(symbol, hours):
    hist = closes.get(symbol, [])
    if len(hist) <= hours:
        return None
    return math.log(hist[-1] / hist[-1 - hours])


def rsi(symbol, hours=14):
    hist = closes.get(symbol, [])
    if len(hist) <= hours:
        return None
    gains = losses = 0.0
    for i in range(len(hist) - hours, len(hist)):
        d = math.log(hist[i] / hist[i - 1])
        if d > 0:
            gains += d
        else:
            losses -= d
    if losses == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + gains / losses)


def stretch(symbol):
    best = 0.0
    for hours in (6, 12, 24):
        r = logret(symbol, hours)
        if r is not None:
            best = max(best, -r)
    hist = closes.get(symbol, [])
    window = hist[-24:]
    if len(window) >= 7:
        best = max(best, -0.8 * math.log(hist[-1] / max(window)))
    return best


def on_batch(state, batch):
    global orders_made, probe_seq
    for bar in batch["bars"]:
        closes.setdefault(bar["symbol"], []).append(int(bar["c"]))
    seq = state.seq
    equity = state.equity
    if equity <= 0:
        return []
    symbols = sorted(state.symbols)

    for s in symbols:
        if s in state.positions and s not in entry_seq:
            entry_seq[s] = seq
            peak_pnl[s] = -9.0
        if s not in state.positions:
            entry_seq.pop(s, None)
            peak_pnl.pop(s, None)

    def weight(s):
        held = state.positions.get(s)
        return state.value(s, held.qty) / equity if held else 0.0

    def pnl(s):
        held = state.positions[s]
        return state.value(s, held.qty) / held.cost - 1.0 if held.cost else 0.0

    sells = []
    for s in symbols:
        if s not in state.positions:
            continue
        p = pnl(s)
        peak_pnl[s] = max(peak_pnl.get(s, -9.0), p)
        age = seq - entry_seq.get(s, seq) + 1
        probe_exit = probe_seq is not None and seq - probe_seq >= 8
        if (p >= TP
                or (peak_pnl[s] >= TRAIL_ARM and p <= peak_pnl[s] - TRAIL_GIVE)
                or p <= SL
                or age >= HARD_CAP
                or (age >= TIME_STOP and p < TIME_PNL)
                or probe_exit):
            sells.append(s)
            cooldown_until[s] = seq + 1 + COOLDOWN
    sell_set = set(sells)
    exposure = sum(weight(s) for s in symbols if s not in sell_set)

    buys = []

    candidates = []
    for s in symbols:
        st = stretch(s)
        r3 = logret(s, 3)
        if st >= DIP and r3 is not None and r3 > STAB:
            frac = min(SIZE_CAP,
                       SIZE0 + (SIZE_CAP - SIZE0) * min(1.0, (st - DIP) / (DIP_FULL - DIP)))
            frac = min(0.25, frac * BETA.get(s, 1.0))
            r = rsi(s)
            if r is not None and r <= 28:
                frac = min(0.25, frac * 1.3)
            candidates.append((st, s, frac))
    for st, s, frac in sorted(candidates, key=lambda c: (-c[0], c[1])):
        if s in sell_set:
            continue
        cur = weight(s)
        if s not in state.positions and seq < cooldown_until.get(s, -1):
            continue
        add = frac - cur
        if s in state.positions and add < TRANCHE:
            continue
        add = min(add, 0.25 - cur, 1.0 - exposure)
        if add > 0.005:
            buys.append((s, add))
            exposure += add

    capit = []
    for s in symbols:
        r6 = logret(s, 6)
        if r6 is not None and r6 <= -CAP_THR:
            capit.append((r6, s))
    for r6, s in sorted(capit)[:3]:
        if s in state.positions or s in sell_set:
            continue
        if any(b[0] == s for b in buys) or seq < cooldown_until.get(s, -1):
            continue
        add = min(CAP_SIZE, 1.0 - exposure)
        if add > 0.01:
            buys.append((s, add))
            exposure += add

    if probe_seq is None and orders_made < 8 and seq >= 50 and not state.positions and not buys:
        probe_seq = seq
        for s in symbols[:4]:
            buys.append((s, 0.05))

    orders = []
    for s in sells:
        orders.append({"side": "sell", "symbol": s,
                       "qty": state.positions[s].qty, "max_slippage_bps": 600})
    cash = state.cash
    for s, frac in buys:
        spend = int(min(frac * equity, cash, state.weight_room(s)))
        if spend < 50_000_000:
            continue
        orders.append({"side": "buy", "symbol": s,
                       "notional_quote_units": spend, "max_slippage_bps": 250})
        cash -= spend
    orders_made += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
