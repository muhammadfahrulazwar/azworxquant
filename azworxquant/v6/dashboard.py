"""Export a portable, read-only HTML view of a completed local fixture ledger."""
import argparse
from contextlib import closing
from datetime import datetime
from html import escape
import json
from pathlib import Path
import sqlite3

from azworxquant.market_data.core import checksum, publish

BUNDLE_SHA256 = "338a625ece52c5b85fb026e222dad5d0f365f745060afbfae96bda91636142e9"


LICENSE_SHA256 = "70c9d5382506dd184465425c08a99ad9bd6d9ac1313c252968ba0b585e5ef823"


def render(database: Path, run_id: str, bundle: bytes, license_text: bytes) -> bytes:
    if checksum(bundle) != BUNDLE_SHA256:
        raise ValueError("expected verified Lightweight Charts 5.3.0 bundle")
    if checksum(license_text) != LICENSE_SHA256:
        raise ValueError("expected Apache license from Lightweight Charts 5.3.0 package")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT evidence FROM simulation_run WHERE id = ?", (run_id,)).fetchone()
    if not row or row[0] is None:
        raise ValueError("completed simulation not found")
    evidence = json.loads(row[0])
    replay = evidence["replay"]
    if replay.get("synthetic") is not True:
        raise ValueError("expected synthetic replay evidence")

    def seconds(value):
        return int(datetime.fromisoformat(value).timestamp())

    bars = [{"time": seconds(bar["start"]),
             **{key: float(bar[key]) for key in ("open", "high", "low", "close")}}
            for bar in evidence["bars"]]
    markers = []
    available = {bar["time"] for bar in bars}
    for fill in replay["fills"]:
        time = seconds(fill["utc"]) // 60 * 60
        if time in available:
            buy = fill["side"] == "BUY"
            markers.append({
                "time": time, "shape": "arrowUp" if buy else "arrowDown",
                "position": "belowBar" if buy else "aboveBar",
                "color": "#1b8182" if buy else "#bd6155", "text": fill["side"],
            })
    data = json.dumps({"bars": bars, "markers": markers, "replay": replay, "run": run_id},
                      allow_nan=False).replace("<", "\\u003c")
    return ("""<!doctype html>
<html lang="id"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline';">
<title>Inspeksi replay XAU/USD</title>
<style>
:root { color-scheme: light; font: 16px system-ui; background: #eef1f5; color: #162238 }
body { margin: auto; padding: 2rem 1rem; max-width: 1100px }
h1 { margin: 0; letter-spacing: -.04em }
small, footer { color: #405168 }
section { margin: 1.2rem 0; padding: 1.2rem; border: 1px solid #d8e0e9;
          background: white; border-radius: 14px }
#chart { height: 380px }
table { width: 100%; border-collapse: collapse; text-align: left }
th, td { padding: .6rem; border-bottom: 1px solid #e5eaf0 }
.scroll { overflow: auto }
a { color: #24568c }
</style>
<h1>Inspeksi replay XAU/USD</h1>
<p id="summary">Simulasi fixture sintetis</p>
<section aria-label="Grafik bid M1 UTC"><small>Bid M1 · UTC · panah menunjukkan fill simulasi</small><div id="chart"></div></section>
<section class="scroll"><h2>Fill simulasi</h2>
<table><thead><tr><th>Waktu UTC</th><th>Sisi</th><th>Harga USD</th><th>Biaya USD</th></tr></thead><tbody id="fills"></tbody></table>
</section>
<footer>TradingView Lightweight Charts™ · Copyright © 2025 TradingView, Inc. ·
<a href="https://www.tradingview.com/">TradingView</a> · Apache-2.0</footer>
<details><summary>Lisensi Apache 2.0</summary><pre>""" + escape(license_text.decode()) + """</pre></details>
<script>""" + bundle.decode("utf-8") + "\n</script>\n<script type=\"application/json\" id=\"data\">"
        + data + """</script>
<script>
const data = JSON.parse(document.querySelector('#data').textContent);
const chart = LightweightCharts.createChart(document.querySelector('#chart'), {
    autoSize: true, attributionLogo: true, timeScale: { timeVisible: true }
});
const series = chart.addSeries(LightweightCharts.CandlestickSeries);
series.setData(data.bars);
LightweightCharts.createSeriesMarkers(series, data.markers);
chart.timeScale().fitContent();
const replay = data.replay;
document.querySelector('#summary').textContent =
    `Fixture sintetis · ${replay.strategy} · ${replay.fills.length} fill · Kas USD ${replay.cash_usd}`;
for (const fill of replay.fills) {
    const row = document.querySelector('#fills').insertRow();
    for (const value of [fill.utc, fill.side, fill.price, fill.fee]) {
        row.insertCell().textContent = value;
    }
}
document.documentElement.dataset.ready = 'true';
</script></html>
""").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("run_id")
    parser.add_argument("bundle", type=Path)
    parser.add_argument("license", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    publish(args.output, render(args.database, args.run_id, args.bundle.read_bytes(), args.license.read_bytes()))


if __name__ == "__main__":
    main()
