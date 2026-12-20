# Stabilized Washout + Trend Rider — hourly Solana paper bot

[![make.fun](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)
[![rank](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/ajidayubi/u-vinzsenzo-hourly-solana-trading-5475075b/rank.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)
[![reward](https://make.fun/badge/u-vinzsenzo-hourly-solana-trading-5475075b/ajidayubi/u-vinzsenzo-hourly-solana-trading-5475075b/reward.svg)](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)

A cash-first hourly trading bot for the seven Solana assets in the
[Hourly Solana Trading Bot Sprint](https://make.fun/bounty/u-vinzsenzo-hourly-solana-trading-5475075b)
on make.fun. It trades $10,000 of paper money on hourly bars replayed
from on-chain prices; nothing is traded for real.

## Strategy

- **Washout sleeve.** When an asset is stretched down hard over 12–24h
  (or far under its 48h high) *and* the fall is decelerating — the last
  3h are no longer a free-fall — the bot buys it. Size grows with the
  depth of the stretch, from a 14% starter toward the 24.5% per-asset
  cap, with a slight tilt toward the higher-beta names. Waiting for
  stabilization avoids catching the knife mid-crash while still
  entering near the washout low; deeper stretches add tranches.
- **Trend sleeve.** If the median asset is up over 24h and individual
  names confirm with their own 24h gains, the strongest few are held at
  15% each, so a rising tape is not watched from cash. It only uses
  exposure the washout sleeve left idle (75% cap).
- **Exits.** Take profit at +4.2%, a trailing stop once a trade has
  been up 1.5% (give back at most 1.2% from the peak), a −6% stop, and
  a 36h time stop for trades that never worked (60h hard cap). An 8h
  cooldown after each exit keeps the bot from churning the same name
  through noise.
- **Guardrail.** If a quiet tape produced fewer than 8 orders by bar
  55, small 5% probes in four assets are bought and sold again around
  bar 63, so the 8-trade minimum is always met.

Parameters sit in the middle of broad plateaus checked on the dev
window, its 72h sub-windows, an inverted (bull-mirror) copy of the dev
tape, and block-bootstrap resamples — the strategy is built to
generalize to the unseen final window, not to fit specific dev bars.

## Running

Python 3.13, standard library only. `main.py` speaks the
`agent-fun/bars-replay/v1` line protocol via the vendored
`vendor/makefun_bars.py` shim from the competition kit. Deterministic:
fixed parameters, sorted tie-breaks, no clock, no randomness, no
network.

## License

MIT — see [LICENSE](LICENSE).
