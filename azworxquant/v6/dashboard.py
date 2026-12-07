"""Export a portable, read-only HTML view of a completed local fixture ledger."""
import argparse
from contextlib import closing
from datetime import datetime
from html import escape
import json
from pathlib import Path
import sqlite3

from azworxquant.market_data.core import checksum, publish
from azworxquant.v6.council import verified_experiments
from azworxquant.v6.ledger import read_completed
from azworxquant.v6.prediction import verified_predictions

BUNDLE_SHA256 = "338a625ece52c5b85fb026e222dad5d0f365f745060afbfae96bda91636142e9"


LICENSE_SHA256 = "70c9d5382506dd184465425c08a99ad9bd6d9ac1313c252968ba0b585e5ef823"


def render(database: Path, run_id: str, bundle: bytes, license_text: bytes,
           *, compare=(), journal=None, registry=None, memory=None) -> bytes:
    if checksum(bundle) != BUNDLE_SHA256:
        raise ValueError("expected verified Lightweight Charts 5.3.0 bundle")
    if checksum(license_text) != LICENSE_SHA256:
        raise ValueError("expected Apache license from Lightweight Charts 5.3.0 package")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        runs = [_read_run(db, value) for value in dict.fromkeys((run_id, *compare))]
    if journal is not None:
        with closing(sqlite3.connect(journal.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            for run in runs:
                run["predictions"] = [
                    {"forecast": forecast, "latency_ms": latency, "outcome": outcome}
                    for forecast, latency, outcome in verified_predictions(db, run["run"])
                ]
    research = []
    if registry is not None:
        with closing(sqlite3.connect(registry.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            research = list(verified_experiments(db))
    learning = None
    if memory is not None:
        from azworxquant.v6.learning import museum_of_failures
        with closing(sqlite3.connect(memory.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            eps = db.execute(
                "SELECT episode_id, strategy, status, regime_tag, net_pnl_usd, drawdown_usd "
                "FROM episodes ORDER BY episode_id"
            ).fetchall()
        learning = {
            "episodes": [
                {"episode_id": e[0], "strategy": e[1], "status": e[2],
                 "regime_tag": e[3], "net_pnl_usd": e[4], "drawdown_usd": e[5]}
                for e in eps
            ],
            "museum_of_failures": museum_of_failures(memory),
        }
    data = json.dumps({"runs": runs, "research": research, "learning": learning}, allow_nan=False).replace("<", "\\u003c")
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
#balance, #drawdown { height: 200px }
pre { white-space: pre-wrap; overflow-wrap: anywhere }
table { width: 100%; border-collapse: collapse; text-align: left }
th, td { padding: .6rem; border-bottom: 1px solid #e5eaf0 }
.scroll { overflow: auto }
a { color: #24568c }
</style>
<h1>Inspeksi replay XAU/USD</h1>
<label for="strategy">Pilih replay</label> <select id="strategy"></select>
<p id="summary"></p>
<section><h2>Perbandingan strategi</h2><div class="scroll"><table><thead>
<tr><th>Strategi</th><th>Skenario</th><th>Partisi</th><th>P&amp;L USD</th><th>Drawdown USD</th></tr>
</thead><tbody id="comparison"></tbody></table></div></section>
<section aria-label="Grafik bid M1 UTC"><small>Bid M1 · UTC · panah menunjukkan fill simulasi</small><div id="chart"></div></section>
<section class="scroll"><h2>Fill simulasi</h2>
<table><thead><tr><th>Waktu UTC</th><th>Sisi</th><th>Harga USD</th><th>Biaya USD</th></tr></thead><tbody id="fills"></tbody></table>
</section>
<section><h2>Ekuitas dan drawdown</h2><div id="balance"></div><div id="drawdown"></div></section>
<section><h2>Penolakan risiko</h2><ul id="rejections"></ul></section>
<section><h2>Provenance</h2><pre id="provenance"></pre></section>
<section id="prediction-panel" hidden><h2>Prediksi riset</h2><div class="scroll"><table><thead>
<tr><th>Diterbitkan UTC</th><th>Model</th><th>Horizon</th><th>Prediksi</th><th>Baseline</th><th>Aktual</th></tr>
</thead><tbody id="predictions"></tbody></table></div></section>
<section id="research" hidden><h2>Riwayat riset</h2><p>RC10 terisolasi · kesiapan data mengikuti provenance replay</p><pre id="experiments"></pre></section>
<footer>TradingView Lightweight Charts™ · Copyright © 2025 TradingView, Inc. ·
<a href="https://www.tradingview.com/">TradingView</a> · Apache-2.0</footer>
<details><summary>Lisensi Apache 2.0</summary><pre>""" + escape(license_text.decode()) + """</pre></details>
<script>""" + bundle.decode("utf-8") + "\n</script>\n<script type=\"application/json\" id=\"data\">"
        + data + """</script>
<script>
const {runs, research} = JSON.parse(document.querySelector('#data').textContent);
const chart = LightweightCharts.createChart(document.querySelector('#chart'), {
    autoSize: true, attributionLogo: true, timeScale: { timeVisible: true }
});
const series = chart.addSeries(LightweightCharts.CandlestickSeries);
const markers = LightweightCharts.createSeriesMarkers(series, []);
const line = id => {
    const view = LightweightCharts.createChart(document.querySelector(id), {
        autoSize: true, timeScale: { timeVisible: true, secondsVisible: true }
    });
    return [view, view.addSeries(LightweightCharts.LineSeries)];
};
const balance = line('#balance'), drawdown = line('#drawdown');
const selector = document.querySelector('#strategy');
function cellRow(id, values) {
    const row = document.querySelector(id).insertRow();
    for (const value of values) row.insertCell().textContent = value;
}
for (const [index, run] of runs.entries()) {
    const r = run.replay, m = run.manifest;
    selector.add(new Option([r.strategy, m.scenario, m.partition].filter(Boolean).join(' · '), index));
    cellRow('#comparison', [r.strategy, m.scenario || 'baseline', m.partition || 'fixture',
                           r.net_pnl_usd, r.max_drawdown_usd]);
}
function show() {
    const data = runs[Number(selector.value)], replay = data.replay;
    series.setData(data.bars);
    markers.setMarkers(data.markers);
    chart.timeScale().fitContent();
    for (const [field, [view, plot]] of [['equity', balance], ['drawdown', drawdown]]) {
        const points = new Map();
        for (const row of data.equity) {
            const time = Math.floor(Date.parse(row.utc) / 1000);
            points.set(time, {time, value: Number(row[field])});
        }
        plot.setData([...points.values()]);
        view.timeScale().fitContent();
    }
    document.querySelector('#summary').textContent =
        `${replay.synthetic ? 'Data sintetis' : 'Data historis berizin'} · ${replay.strategy} · ${replay.fills.length} fill · Kas USD ${replay.cash_usd}`;
    document.querySelector('#fills').replaceChildren();
    for (const fill of replay.fills) cellRow('#fills', [fill.utc, fill.side, fill.price, fill.fee]);
    const rejections = document.querySelector('#rejections');
    rejections.replaceChildren();
    for (const order of replay.orders.filter(order => order.status === 'denied')) {
        const item = document.createElement('li');
        item.textContent = `${order.signal_utc} · ${order.denial}`;
        rejections.append(item);
    }
    document.querySelector('#provenance').textContent = JSON.stringify(data.manifest, null, 2);
    document.querySelector('#prediction-panel').hidden = !data.predictions.length;
    document.querySelector('#predictions').replaceChildren();
    for (const {forecast, outcome} of data.predictions) {
        cellRow('#predictions', [forecast.origin_utc, forecast.model, forecast.horizon_minutes,
            forecast.prediction.toFixed(4), forecast.baseline.toFixed(4), outcome?.close ?? 'Menunggu']);
    }
}
selector.addEventListener('change', show);
show();
document.querySelector('#research').hidden = !research.length;
document.querySelector('#experiments').textContent = JSON.stringify(research, null, 2);
document.documentElement.dataset.ready = 'true';
</script></html>
""").encode()


def _read_run(db, run_id):
    manifest, evidence = read_completed(db, run_id)
    replay = evidence["replay"]
    if type(replay.get("synthetic")) is not bool:
        raise ValueError("missing dataset classification")

    def seconds(value):
        return int(datetime.fromisoformat(value).timestamp())

    bars = [{"time": seconds(bar["start"]),
             **{key: float(bar[key]) for key in ("open", "high", "low", "close")}}
            for bar in evidence["bars"]]
    markers = []
    available = {bar["time"] for bar in bars}
    for event in evidence["structure"]:
        time = seconds(event["available_at"]) // 60 * 60
        if event["minutes"] == 1 and time in available and event["kind"] != "pivot":
            markers.append({"time": time, "shape": "circle", "position": "aboveBar",
                            "color": "#52618d", "text": event["kind"].upper()})
    for fill in replay["fills"]:
        time = seconds(fill["utc"]) // 60 * 60
        if time in available:
            buy = fill["side"] == "BUY"
            markers.append({
                "time": time, "shape": "arrowUp" if buy else "arrowDown",
                "position": "belowBar" if buy else "aboveBar",
                "color": "#1b8182" if buy else "#bd6155", "text": fill["side"],
            })
    return {"bars": bars, "markers": sorted(markers, key=lambda item: item["time"]),
            "replay": replay, "run": run_id, "manifest": manifest,
            "equity": evidence.get("equity", []), "predictions": []}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("run_id")
    parser.add_argument("bundle", type=Path)
    parser.add_argument("license", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--compare", action="append", default=[])
    parser.add_argument("--predictions", type=Path)
    parser.add_argument("--registry", type=Path)
    args = parser.parse_args()
    publish(args.output, render(args.database, args.run_id, args.bundle.read_bytes(), args.license.read_bytes(),
                                    compare=args.compare, journal=args.predictions, registry=args.registry))


if __name__ == "__main__":
    main()
