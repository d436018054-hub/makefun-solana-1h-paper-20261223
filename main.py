"""Solana 1H paper-trading bot for make.fun free bounty.

Risk-capped momentum: trade only when 6h and 24h momentum agree,
scale down in high volatility, otherwise stay in cash.
No external data, no network, deterministic.
"""


def _closes(history):
    out = []
    for bar in history or []:
        if isinstance(bar, dict):
            v = bar.get("close", bar.get("c"))
        elif isinstance(bar, (list, tuple)):
            v = bar[4] if len(bar) > 4 else bar[-1]
        else:
            v = getattr(bar, "close", None)
        try:
            out.append(float(v))
        except (TypeError, ValueError):
            pass
    return out


def decide(history=None, bar=None, portfolio=None, **kwargs):
    closes = _closes(history)
    if bar is not None:
        closes += _closes([bar])
    if len(closes) < 25 or closes[-1] <= 0:
        return {"SOL": 0.0, "cash": 1.0}
    mom6 = closes[-1] / closes[-7] - 1.0
    mom24 = closes[-1] / closes[-25] - 1.0
    rets = [closes[i] / closes[i - 1] - 1.0 for i in range(len(closes) - 24, len(closes))]
    vol = (sum(r * r for r in rets) / len(rets)) ** 0.5
    if mom6 * mom24 <= 0 or abs(mom24) < 0.004:
        return {"SOL": 0.0, "cash": 1.0}
    strength = min(1.0, abs(mom24) / 0.04)
    vol_scale = min(1.0, 0.01 / vol) if vol > 0 else 1.0
    weight = 0.85 * strength * vol_scale
    if mom24 < 0:
        weight = -weight
    return {"SOL": round(weight, 6), "cash": round(1.0 - abs(weight), 6)}


class Bot:
    def __init__(self):
        self.history = []

    def on_bar(self, bar, portfolio=None):
        self.history.append(bar)
        return decide(self.history, portfolio=portfolio)

    decide = on_bar


if __name__ == "__main__":
    demo = [{"close": 100 + i * 0.5} for i in range(30)]
    print(decide(demo))
