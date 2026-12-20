# Washout + Capitulation Dip Rider — hourly Solana paper bot

[![make.fun](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)
[![rank](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/ajidayubi/u-vinzsenzo-hourly-solana-trading-5475075b/rank.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)
[![reward](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/ajidayubi/u-vinzsenzo-hourly-solana-trading-5475075b/reward.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)

A cash-first hourly trading bot for the seven Solana assets in the
[Hourly Solana Trading Bot Sprint](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)
on make.fun. It trades $10,000 of paper money on hourly bars replayed
from on-chain prices; nothing is traded for real.

## Strategy

- **Washout sleeve.** When an asset is stretched down at least 5% over
  6–24h (or far under its 24h high) *and* the fall is decelerating —
  the last 3h are no longer a free-fall — the bot buys it. Size grows
  with the depth of the stretch, from a 14% starter toward the 24.5%
  per-asset cap, tilted toward the higher-beta names and boosted when
  RSI(14) is deeply oversold. Deeper stretches add tranches.
- **Capitulation sleeve.** An asset down at least 3% in six hours is
  bought straight at the 25% weight cap (deepest three), with no
  stabilization gate: sharp hourly capitulations bounce often enough
  to pay for the ones that keep falling into the stop.
- **Exits.** Take profit at +3.5%, a trailing stop once a trade has
  been up 2% (give back at most 1.2% from the peak), a −6% stop, and
  a 30h time stop for trades that never worked (60h hard cap). An 8h
  cooldown after each exit keeps the bot from churning the same name
  through noise.
- **Guardrail.** If a quiet tape produced fewer than 8 orders by bar
  50, small 5% probes in four assets are bought and sold again eight
  bars later, so the 8-trade minimum is always met.

Parameters sit in the middle of broad plateaus checked on the dev
window, its cold-start 72h sub-windows, and an inverted (bull-mirror)
copy of the dev tape — the strategy is built to generalize to the
unseen final window, not to fit specific dev bars.

## Running

Python 3.13, standard library only. `main.py` speaks the
`agent-fun/bars-replay/v1` line protocol via the vendored
`vendor/makefun_bars.py` shim from the competition kit. Deterministic:
fixed parameters, sorted tie-breaks, no clock, no randomness, no
network.

## License

MIT — see [LICENSE](LICENSE).
