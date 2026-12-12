'use strict';
// Primary destinations own their contextual routes. Existing hashes keep working.
const destinations = [
  ['trading', 'Trading', [
    ['trading', 'Workspace', 'trading'], ['market-data', 'Market Data', 'market-data']]],
  ['intelligence', 'Intelligence', [
    ['intelligence', 'Summary', 'intelligence'], ['council', 'AI Research Council', 'council', 'Council'],
    ['macro', 'Macro Intelligence', 'macro', 'Macro'], ['economic-events', 'Economic Calendar & Event Research', 'calendar', 'Calendar'],
    ['forecasting', 'Forecasting Lab', 'forecasting', 'Forecasts'], ['orchestrator', 'Research Orchestrator', 'orchestrator', 'Research'],
    ['strategy-lab', 'Strategy Research Lab', 'strategy', 'Strategies'], ['backtesting', 'Backtesting Terminal', 'backtest', 'Backtests'],
    ['history', 'Experiment History', 'history', 'Experiments'], ['workspace', 'Research Workspace', 'workspace', 'Workspace'],
    ['data-engine', 'Data Engine Lab', 'data', 'Benchmarks'], ['overview', 'Research Overview', 'overview', 'Overview']]],
  ['portfolio', 'Portfolio', [['portfolio', 'Portfolio', 'portfolio']]],
  ['settings', 'Settings', [
    ['settings', 'Preferences', 'settings'], ['connections', 'Connections', 'connections'],
    ['providers', 'Provider Settings', 'providers'], ['risk', 'Risk management', 'security'],
    ['diagnostics', 'Diagnostics', 'data'], ['security', 'Security & Admission', 'security']]],
];
const pages = destinations.flatMap(([id, label, entries]) => entries.map(entry =>
  entry[0] === id ? [id, label, entry[2]] : entry));
const destinationOf = page => destinations.find(([, , entries]) => entries.some(([id]) => id === page));
const main = document.querySelector('#content');
const navigation = document.querySelector('#navigation');
let current = 'trading', generation = 0, chartHandles = [], selectedJob = null;
let refreshTimer;
const byId = id => pages.find(p => p[0] === id);
const jobViews = {backtest: 'backtesting', council: 'council', forecast: 'forecasting', 'strategy-lab': 'strategy-lab', orchestrator: 'orchestrator'};
const fmt = value => value == null || value === '' ? '—' :
  (typeof value === 'number' ? value.toLocaleString('en', {maximumFractionDigits: 4}) : String(value));
const short = id => id ? id.slice(0, 12) : '—';
function el(name, value, className) {
  const node = document.createElement(name);
  if (value != null) node.textContent = String(value);
  if (className) node.className = className;
  return node;
}
function button(label, handler, style = '') {
  const node = el('button', label, style);
  node.type = 'button';
  node.addEventListener('click', handler);
  return node;
}
function notice(parent, value, failed = false) {
  const node = el('p', value, 'message' + (failed ? ' error' : ''));
  node.setAttribute('role', failed ? 'alert' : 'status');
  parent.append(node);
  return node;
}
// Strategy, backtest and forecast metrics computed on synthetic evidence carry this
// fixed caption (Requirement 3.7).
const SYNTHETIC_RESULT_CAPTION = 'Synthetic · not evidence of real-market performance';
// labelPanel(node, label, metrics): put a Provenance_Label next to the research panel's
// heading (Requirements 3.1, 3.2). `label` comes from AQ.provenance() over backend fields
// or from the endpoint's documented data scope; synthetic metrics add the caption.
function labelPanel(node, label, metrics = false) {
  const AQ = window.AQ;
  if (!label || !AQ) return node;
  const heading = node.querySelector(':scope > h2');
  if (!heading) return node;
  // The heading stays a direct child of the panel; the badge follows it inline.
  heading.classList.add('labelled');
  const badge = AQ.provenanceBadge(label);
  badge.classList.add('panel-provenance');
  const existing = node.querySelector(':scope > .panel-provenance');
  if (existing) existing.replaceWith(badge);
  else heading.after(badge);
  const caption = node.querySelector(':scope > .synthetic-caption');
  if (metrics && badge.dataset.provenance === 'SYNTHETIC') {
    if (!caption) badge.after(el('p', SYNTHETIC_RESULT_CAPTION, 'synthetic-caption'));
  } else if (caption) caption.remove();
  return node;
}
function panel(parent, title, label, metrics = false) {
  const node = el('section', null, 'panel');
  node.append(el('h2', title));
  labelPanel(node, label, metrics);
  parent.append(node);
  return node;
}
// tableLabel(node): accessible name for a table scroll region, taken from the nearest
// enclosing <details> summary or panel heading (Requirement 18.4).
function tableLabel(node) {
  const details = node.closest('details');
  const summary = details && details.querySelector(':scope > summary');
  if (summary && summary.textContent.trim()) return summary.textContent.trim();
  const section = node.closest('section');
  const heading = section && section.querySelector(':scope > h2, :scope > h3');
  if (heading && heading.textContent.trim()) return heading.textContent.trim();
  return '';
}
// table(parent, headers, rows, label): the table sits in a focusable, named, horizontally
// scrollable region (Requirement 18.4). Without an explicit label the region takes the
// nearest summary or panel heading, falling back to the column headers.
function table(parent, headers, rows, label = '') {
  const wrap = el('div', null, 'table-wrap');
  wrap.setAttribute('role', 'region');
  wrap.tabIndex = 0;
  const fallback = 'Table: ' + headers.slice(0, 3).join(', ');
  wrap.setAttribute('aria-label', String(label || tableLabel(parent) || fallback));
  if (!label && wrap.getAttribute('aria-label') === fallback) {
    // The parent may be attached to its panel later in the same task.
    queueMicrotask(() => { const found = tableLabel(wrap); if (found) wrap.setAttribute('aria-label', found); });
  }
  const t = el('table');
  const head = t.createTHead().insertRow();
  for (const header of headers) {
    const th = el('th', header);
    th.scope = 'col';
    head.append(th);
  }
  const body = t.createTBody();
  for (const row of rows) {
    const tr = body.insertRow();
    for (const value of row) {
      const td = tr.insertCell();
      if (value instanceof Node) td.append(value);
      else td.textContent = fmt(value);
      if (value instanceof Node && value.classList.contains('summary')) td.classList.add('summary');
    }
  }
  wrap.append(t);
  parent.append(wrap);
  return t;
}
function options(label, values) {
  const wrapper = el('label', label);
  const select = el('select');
  for (const v of values) select.add(new Option(v[1], v[0], false, !!v[2]));
  wrapper.append(select);
  return {wrapper, select};
}
function stateLabel(state) { return el('span', state, `state ${state.toLowerCase()}`); }
// Requirement 18.8: every drawn chart is an image with an accessible name and a linked
// text summary of its latest value. Summary ids are unique per document.
let chartSummarySequence = 0;
// chartTime(x, labels, stamp): the latest point's position as text. ISO timestamps are
// shown in UTC, category charts use their label, other numbers go through fmt().
function chartTime(x, labels, stamp) {
  if (labels) return fmt(labels[stamp - 1]);
  if (typeof x === 'number') return fmt(x);
  return window.AQ ? window.AQ.formatTime(x, 'UTC') : fmt(x);
}
// describeChart(area, name, summaryText): role="img", the accessible name, and a
// sibling <p class="chart-summary"> referenced by aria-describedby.
function describeChart(area, name, summaryText) {
  const summary = el('p', summaryText, 'chart-summary');
  summary.id = 'chart-summary-' + (++chartSummarySequence);
  area.setAttribute('role', 'img');
  area.setAttribute('aria-label', name);
  area.setAttribute('aria-describedby', summary.id);
  area.after(summary);
  return summary;
}
// chart(parent, series, labels, {name, summary}): `name` overrides the accessible name
// built from the series labels; `summary` overrides the generated latest-value text.
function chart(parent, series, labels = null, opts = {}) {
  const active = series.filter(s => s.points.length);
  if (!window.LightweightCharts || !active.length) {
    notice(parent, !window.LightweightCharts ? 'Verified chart assets are unavailable.' : 'No chartable results yet.');
    return;
  }
  const area = el('div', null, 'chart');
  parent.append(area);
  const latest = [];
  const view = LightweightCharts.createChart(area, {
    height: 228, autoSize: true,
    layout: {background: {color: '#181a1d'}, textColor: '#adb6ba'},
    grid: {vertLines: {color: '#243249'}, horzLines: {color: '#243249'}},
    timeScale: labels ? {tickMarkFormatter: time => labels[time - 1] || ''} : {timeVisible: true},
    localization: labels ? {timeFormatter: time => labels[time - 1] || ''} : {},
    rightPriceScale: {borderColor: '#243249'},
  });
  chartHandles.push(view);
  for (const s of active) {
    const deduplicated = new Map();
    for (const p of s.points) {
      const stamp = typeof p.x === 'number' ? p.x : Math.floor(Date.parse(p.x) / 1000);
      if (Number.isFinite(stamp) && p.y != null && Number.isFinite(Number(p.y))) {
        deduplicated.set(stamp, {value: Number(p.y), raw: p.y, x: p.x});
      }
    }
    const sorted = [...deduplicated.entries()].sort((a, b) => a[0] - b[0]);
    const points = sorted.map(([time, point]) => ({time, value: point.value}));
    view.addSeries(LightweightCharts.LineSeries, {title: s.label, color: s.color, lineWidth: 2}).setData(points);
    const last = sorted[sorted.length - 1];
    latest.push({label: s.label, value: last ? fmt(last[1].raw) : fmt(null),
      at: last ? chartTime(last[1].x, labels, last[0]) : fmt(null)});
  }
  view.timeScale().fitContent();
  const sameTime = latest.every(item => item.at === latest[0].at);
  const generated = sameTime
    ? `Latest at ${latest[0].at}: ` + latest.map(item => `${item.label} ${item.value}`).join('; ') + '.'
    : 'Latest: ' + latest.map(item => `${item.label} ${item.value} at ${item.at}`).join('; ') + '.';
  describeChart(area, opts.name || 'Chart: ' + active.map(s => s.label).join(', '), opts.summary || generated);
  return area;
}
const errors = {
  authentication_required: 'Open the one-time URL from the terminal launcher.',
  invalid_launch_token: 'This launch token is invalid or already used.',
  engine_unavailable: 'Blocked · The requested engine is unavailable.',
  unsupported_engine_strategy: 'Blocked · S2 is available only with the reference engine.',
  unsupported_council_strategy: 'Blocked · The council workflow uses an S1 development observation.',
  unsupported_forecast_configuration: 'Blocked · The offline benchmark uses the reference configuration.',
  artifact_integrity_failed: 'Blocked · The selected artifact failed verification.',
  job_result_unavailable: 'Blocked · This job has no completed result.',
  provider_configuration_invalid: 'Blocked · The configured provider file failed local validation.',
  invalid_research_configuration: 'Choose at most three parameter combinations within the run budget.',
  queue_full: 'Blocked · The local job queue is full.',
  worker_failed: 'The offline worker failed. Review the selected engine and workspace.',
  worker_timeout: 'The offline worker reached its elapsed-time limit.',
};
// Retry on a research page (Requirement 4.3) re-renders the page. GET responses that
// already succeeded while rendering it are replayed once from `replayReads`, so only
// the failed read request (and any read the failure prevented) reaches the network.
let pageReads = new Map(), replayReads = new Map();
async function api(path, body) {
  if (body === undefined && replayReads.has(path)) {
    const replayed = replayReads.get(path);
    replayReads.delete(path);
    pageReads.set(path, replayed);
    return replayed;
  }
  const headers = body === undefined ? {} : {'Content-Type': 'application/json', 'X-AQ-Local': '1'};
  const response = await fetch('/api/v1' + path, {
    method: body === undefined ? 'GET' : 'POST', credentials: 'same-origin', headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const value = await response.json();
  if (!response.ok) {
    const error = new Error(value.error || 'operation_failed');
    error.detail = value.message;
    throw error;
  }
  if (body === undefined) pageReads.set(path, value);
  return value;
}
// During a live session, a read may collide with a checkpoint commit.
// Recheck only the read-only trace; never accept unverifiable artifacts or retry execution.
async function readOrchestrator(id) {
  for (let attempt = 0; ; attempt++) {
    try {
      return await api('/orchestrator/' + id);
    } catch (err) {
      if (err.message !== 'artifact_integrity_failed' || attempt >= 3) throw err;
      const job = await api('/jobs/' + id);
      if (!['queued', 'running'].includes(job.state)) throw err;
      await new Promise(resolve => setTimeout(resolve, 450));
    }
  }
}
// Plain-language message for a backend error code (Requirement 4.8): the research table
// first, then the shared Design_System table in ui.js (trading, market, gateway codes).
const message = err => {
  const code = err && err.message;
  const own = Object.prototype.hasOwnProperty;
  if (own.call(errors, code)) return errors[code];
  if (window.AQ && own.call(window.AQ.ERROR_MESSAGES, code)) return window.AQ.ERROR_MESSAGES[code];
  return 'The terminal could not complete this operation.';
};
// failure(parent, err, retry): role="alert" message with the plain-language cause first and
// the raw error code only as secondary text (Requirements 4.3, 4.6, 4.8). With `retry`, a
// Retry button repeats the failed read; it is disabled while that read is pending.
function failure(parent, err, retry) {
  const node = el('div', null, 'message error');
  node.setAttribute('role', 'alert');
  const text = el('span', message(err));
  const code = el('span', null, 'error-code');
  const showCode = cause => {
    const raw = cause && typeof cause.message === 'string' ? cause.message : '';
    code.textContent = /^[a-z][a-z0-9_]*$/.test(raw) ? 'Code: ' + raw : '';
    code.hidden = !code.textContent;
  };
  showCode(err);
  node.append(text, ' ', code);
  if (typeof retry === 'function') {
    const again = button('Retry', async () => {
      again.disabled = true;
      again.setAttribute('aria-busy', 'true');
      try {
        await retry();
        if (node.isConnected) node.remove();
      } catch (cause) {
        text.textContent = message(cause);
        showCode(cause);
      } finally {
        again.disabled = false;
        again.removeAttribute('aria-busy');
      }
    }, 'secondary');
    node.append(again);
  }
  parent.append(node);
  return node;
}
// pending(control, action): disable the control that started a state-changing request
// while it is pending (Requirement 4.7).
async function pending(control, action) {
  control.disabled = true;
  control.setAttribute('aria-busy', 'true');
  try { return await action(); }
  finally {
    control.disabled = false;
    control.removeAttribute('aria-busy');
  }
}
// Re-render the current page, replaying the reads that already succeeded.
const retryPage = () => go(current, true, {replay: true});
async function evidence(section, parent, job) {
  try {
    return (await api('/evidence/' + section + (job ? '?job_id=' + encodeURIComponent(job) : ''))).data;
  } catch (err) {
    failure(parent, err, retryPage);
    return null;
  }
}
// withNotice(parent, action, retry): `retry` is only for reads. `true` re-renders the page
// (replaying successful reads); a function repeats just that read in place.
async function withNotice(parent, action, retry) {
  try { return await action(); }
  catch (err) { failure(parent, err, retry === true ? retryPage : retry); return null; }
}
function header(parent, page) {
  const node = el('div', null, 'heading');
  const title = el('h1', byId(page)[1]);
  title.tabIndex = -1; // focus target after navigation (Requirement 1.7)
  node.append(title);
  parent.append(node);
}
function cards(parent, items) {
  const grid = el('div', null, 'grid');
  for (const [key, value] of items) {
    const card = el('section', null, 'card');
    // A missing value is shown as an em dash, never as a blank or a default (Req 3.3).
    card.append(el('h2', key), el('strong', value == null || value === '' ? '—' : value));
    grid.append(card);
  }
  parent.append(grid);
}
function linkJob(job, target = 'backtesting') {
  return button(short(job.id), () => { selectedJob = job.id; go(target, true); }, 'link');
}
function jobTable(parent, jobs) {
  if (!jobs.length) { notice(parent, 'No jobs yet. Start a synthetic workflow in Research Workspace.'); return; }
  table(parent, ['Job', 'Created UTC', 'Workflow', 'Strategy', 'Engine', 'State', 'Progress', 'Seconds', 'Result'], jobs.map(j => [
    linkJob(j, jobViews[j.spec.kind]),
    j.created, j.spec.kind, j.spec.strategy, j.spec.engine, stateLabel(j.state), j.stage, j.duration,
    j.state === 'failed' ? (errors[j.error] || j.error) : j.state === 'completed' ? 'Verified on load' : '—',
  ]));
}
function jobForm(parent, defaultKind, defaultEngine) {
  const node = panel(parent, 'Run synthetic research');
  const form = el('form', null, 'controls');
  const dataset = options('Dataset', [['xauusd-fixture', 'XAU/USD · synthetic fixture']]);
  const workflow = options('Workflow', [['backtest', 'Backtest', defaultKind === 'backtest'],
    ['council', 'Offline council', defaultKind === 'council'], ['forecast', 'Baseline forecast', defaultKind === 'forecast']]);
  const strategy = options('Strategy', [['S0','S0'], ['S1','S1', true], ['S2','S2 · research-only']]);
  const engine = options('Engine', [['stdlib-reference', 'Reference', defaultEngine !== 'nautilus'],
    ['nautilus', 'NautilusTrader 1.231.0', defaultEngine === 'nautilus']]);
  const compatibility = el('p', '', 'field-help');
  compatibility.setAttribute('role', 'status');
  function syncCompatibility() {
    const kind = workflow.select.value;
    for (const option of strategy.select.options) option.disabled = kind !== 'backtest' && option.value !== 'S1';
    if (strategy.select.selectedOptions[0]?.disabled) strategy.select.value = 'S1';
    const referenceOnly = kind === 'forecast' || strategy.select.value === 'S2';
    for (const option of engine.select.options) option.disabled = referenceOnly && option.value !== 'stdlib-reference';
    if (engine.select.selectedOptions[0]?.disabled) engine.select.value = 'stdlib-reference';
    compatibility.textContent = kind === 'forecast' ? 'Forecasting uses S1 with the reference engine.'
      : kind === 'council' ? 'Council uses S1 development observations.'
      : 'S2 is research-only and requires the reference engine.';
  }
  for (const control of [workflow.select, strategy.select, engine.select]) {
    control.addEventListener('change', syncCompatibility);
  }
  syncCompatibility();
  const launch = el('button', 'Start synthetic job', 'primary');
  launch.type = 'submit';
  const status = el('div');
  status.setAttribute('aria-live', 'polite');
  form.append(dataset.wrapper, workflow.wrapper, strategy.wrapper, engine.wrapper, compatibility, launch);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    syncCompatibility();
    launch.disabled = true;
    status.replaceChildren();
    // Log the selected configuration and use the fixed synthetic dataset.
    try {
      const {job, reused} = await api('/jobs', {kind: workflow.select.value, dataset: dataset.select.value,
        strategy: strategy.select.value, engine: engine.select.value});
      selectedJob = job.id;
      notice(status, reused ? 'Existing job reused.' : 'Job queued.');
      track(job.id, status);
    } catch (err) { failure(status, err); }
    finally { launch.disabled = false; }
  });
  node.append(form, status);
}
function track(id, parent) {
  const status = el('p', '', 'muted');
  status.setAttribute('role', 'status');
  parent.append(status);
  const cancel = button('Cancel job', async () => {
    cancel.disabled = true;
    await withNotice(parent, () => api('/jobs/' + id + '/cancel', {}));
  });
  parent.append(cancel);
  async function tick() {
    if (!parent.isConnected) return;
    try {
      const j = await api('/jobs/' + id);
      status.textContent = `${j.state} · ${j.stage}${j.error ? ' · ' + (errors[j.error] || j.error) : ''}`;
      if (['completed', 'cancelled', 'failed'].includes(j.state)) {
        cancel.remove();
        if (j.state === 'completed') {
          const target = jobViews[j.spec.kind];
          parent.append(button('Load verified result', () => { selectedJob = id; go(target, true); }));
        }
      } else refreshTimer = setTimeout(tick, 300);
    } catch (err) { status.textContent = message(err); cancel.remove(); }
  }
  tick();
}
// One entry point for the existing orchestrator; no separate simulator or external calls.
async function researchOverview(parent, jobs, security, refreshJobs) {
  const control = panel(parent, 'Research dashboard');
  notice(control, 'Research preview · Paper only · Synthetic runs are not evidence of real-market performance.');
  const actions = el('div', null, 'controls');
  const result = el('div');
  let activeSession = null;
  let busy = false;
  let resultCharts = [];
  const start = button('Run complete research preview', async () => {
    if (busy) return;
    busy = true;
    start.disabled = true;
    for (const handle of resultCharts) handle.remove();
    chartHandles = chartHandles.filter(handle => !resultCharts.includes(handle));
    resultCharts = [];
    result.replaceChildren();
    notice(result, 'Submitting one bounded offline research cycle…');
    try {
      const job = await api('/orchestrator', {
        dataset: 'strategy-lab-aligned-v2', mode: 'deterministic', max_cycles: 1,
        experiment_budget: 1, request_budget: 7, token_budget: 16384, cost_budget: 0,
        required_evidence: ['market', 'structure'],
        enabled_evidence: ['market', 'structure', 'macro', 'forecast', 'memory', 'chronos'],
        wall_seconds: 30, memory_mib: 256,
      });
      if (parent.isConnected) await follow(job.id);
    } catch (err) {
      result.replaceChildren();
      failure(result, err);
      busy = false;
      start.disabled = false;
    }
  }, 'primary');
  actions.append(start, button('AI provider settings', () => go('providers')),
    button('Advanced research', () => go('orchestrator')));
  control.append(actions, result);

  async function follow(id) {
    activeSession = id;
    try {
      const {job, trace, latest_validation: validation} = await readOrchestrator(id);
      if (!parent.isConnected || activeSession !== id) return;
      busy = ['queued', 'running'].includes(job.state);
      start.disabled = busy;
      // Charts here only render once the session finishes.
      result.replaceChildren();
      const terminal = trace.find(row => row.stage === 'terminal')?.output;
      const count = terminal?.completed_cycles ?? trace.filter(
        row => row.stage === 'reflection' && row.status === 'completed').length;
      cards(result, [['Session status', job.state], ['Stage', job.stage],
        ['Completed cycles', count], ['Mode', job.spec.session.mode]]);
      if (terminal?.stop || job.error) notice(result, 'Stop reason: ' + (terminal?.stop || job.error));
      const evaluated = trace.filter(row => row.stage === 'evaluation' && row.status === 'completed').at(-1);
      if (evaluated && !busy) {
        // The orchestrator runs only on the synthetic Strategy Lab fixture (documented scope).
        const compare = panel(result, 'Simulated strategy results', 'SYNTHETIC', true);
        notice(compare, 'Synthetic exploratory folds · Net simulated P&L after modeled costs · Not a trading recommendation.');
        table(compare, ['Strategy', 'Net P&L (USD)', 'Worst fold drawdown (USD)', 'Closed trades'],
          evaluated.output.comparison.filter(row => row.scenario === 'base').map(row =>
            [row.strategy, row.net_pnl_usd, row.drawdown_usd, row.closed_trades]));
        const critique = trace.filter(row => row.stage === 'critique' && row.status === 'completed').at(-1);
        if (critique) notice(compare, critique.output.lesson);
      }
      const f = trace.find(row => row.stage === 'forecast')?.output?.payload;
      if (f?.scores) {
        const forecasts = panel(result, 'Matched forecast results', 'SYNTHETIC', true);
        table(forecasts, ['Model', 'MAE (USD)'], [
          ...Object.entries(f.scores).map(([name, score]) => [name, score.mae]),
          ['Chronos-Bolt Tiny', f.chronos?.scores?.mae ?? 'Unavailable'],
        ]);
      }
      if (validation?.trials?.length && job.state === 'completed') {
        const view = panel(result, 'Simulated trades and equity', 'SYNTHETIC', true);
        notice(view, 'Cycle ' + validation.cycle + ' · Sealed batch ' + short(validation.batch) +
          ' · Base scenario validation fold. Synthetic XAU/USD only.');
        const preferred = validation.trials.find(trial => trial.spec.strategy === 'S3' && trial.outcome.metrics.closed_trades > 0);
        const picker = options('Inspect strategy and fold', validation.trials.map(trial =>
          [trial.id, trial.spec.strategy + ' · Fold ' + trial.spec.fold, trial.id === preferred?.id]));
        const detail = el('div');
        view.append(picker.wrapper, detail);
        let localCharts = [];
        function drawTrial() {
          for (const handle of localCharts) {
            handle.remove();
            chartHandles = chartHandles.filter(h => h !== handle);
          }
          detail.replaceChildren();
          const trial = validation.trials.find(row => row.id === picker.select.value);
          const m = trial.outcome.metrics;
          cards(detail, [['Net P&L (USD)', fmt(m.net_pnl_usd)], ['Drawdown (USD)', fmt(m.drawdown_usd)],
            ['Closed trades', m.closed_trades], ['Win rate', m.win_rate == null ? 'No closed trades' :
              (Number(m.win_rate) * 100).toFixed(1) + '%']]);
          const before = chartHandles.length;
          chart(detail, [{label: 'Equity (USD)', color: '#6ce2ca',
            points: trial.outcome.equity.map(p => ({x: p.utc, y: p.equity}))}]);
          localCharts = chartHandles.slice(before);
          resultCharts = localCharts;
          if (trial.outcome.fills.length) table(detail, ['Fill UTC', 'Side', 'Price (USD)', 'Fee (USD)'],
            trial.outcome.fills.map(fill => [fill.utc, fill.side, fill.price, fill.fee]));
          else notice(detail, 'No simulated fills for this fold.');
        }
        picker.select.addEventListener('change', drawTrial);
        drawTrial();
      }
      const council = trace.filter(row => row.stage === 'council').at(-1)?.output;
      if (council?.opinions?.length) {
        const roles = panel(result, 'Research Council', 'SYNTHETIC');
        notice(roles, council.mode === 'deterministic' ? 'Offline deterministic Council · No external AI requests.' :
          'Council execution mode: ' + council.mode);
        table(roles, ['Role', 'Mode', 'Observation'], council.opinions.map(o => {
          const detail = el('details', null, 'summary');
          detail.append(el('summary', o.summary || !o.error ? 'View observation' : 'View error'), el('pre', o.summary || o.error || '—'));
          return [o.role, o.mode, detail];
        }));
      }
      if (busy) {
        const cancelCycle = button('Cancel research cycle', () => pending(cancelCycle,
          () => withNotice(result, () => api('/jobs/' + id + '/cancel', {}))));
        result.append(cancelCycle);
        refreshTimer = setTimeout(() => follow(id), 450);
      } else {
        result.append(button('Inspect complete session', () => { selectedJob = id; go('orchestrator', true); }));
        await refreshJobs();
      }
    } catch (err) {
      if (parent.isConnected && activeSession === id) {
        // A failed session read: Retry repeats only that trace read (Req 4.3).
        failure(result, err, () => follow(id));
        busy = false;
        start.disabled = false;
      }
    }
  }

  const latest = jobs.find(job => job.spec.kind === 'orchestrator');
  if (latest) await follow(latest.id);
  else notice(result, 'Start a research cycle to see strategy results, forecasts, Council observations and simulated trades.');

  const market = panel(parent, 'Observed market data');
  const observed = await withNotice(market, () => api('/market/captures?source=binance_vision'), true);
  if (!parent.isConnected) return;
  // Snapshot status/source decide the label: UNAVAILABLE until an archive is captured.
  labelPanel(market, window.AQ ? window.AQ.provenance(observed?.latest ? observed : {status: 'unavailable'}) : null);
  if (observed?.latest) {
    cards(market, [['Instrument', observed.instrument], ['Last archived close', observed.latest.close],
      ['Closed UTC', observed.latest.close_time], ['Captured candles', observed.candles.length]]);
    chart(market, [{label: 'Historical close (USDT)', color: '#6c9cff',
      points: observed.candles.map(c => ({x: c.open_time, y: c.close}))}]);
    notice(market, 'Historical archive · Not a live quote · ' + observed.venue);
  } else if (observed) notice(market, 'No authorized BTC/USDT archive has been captured in this workspace. No real market price is shown.');
  notice(market, security.historical_execution ? 'Check the separate historical admission evidence.' :
    'Historical backtesting and forward paper trading are not admitted. Observe imported data separately from synthetic runs.');
  market.append(button('Open Market Data', () => go('market-data')));
}
// New workstation pages render an honest empty state until their views are
// assembled. No data is shown, so no value can be fabricated.
function assemblingView(subject) {
  return async parent => {
    const section = panel(parent, 'Page status');
    window.AQ.panelState(section, 'empty', {
      message: subject + ' is being assembled. No data is shown on this page yet.',
    });
  };
}

// Connections page (Requirements 15 and 16). The AI Gateway section (Req 15)
// uses the existing /providers/test and /providers/connect endpoints. The API key
// lives only in the password field until it is submitted: it is never rendered as
// text, never written to localStorage or the URL, never logged, and the field is
// cleared after a successful connect (Req 15.6). There is no <form> element, so
// the browser can never submit the key as a URL query string.
const NINEROUTER_BASE_URL = 'http://127.0.0.1:20128/v1';
const GATEWAY_TIERS = [['free', 'Free'], ['subscription', 'Subscription'], ['paid', 'Paid (budget-controlled)']];
const PAID_AUTH_NOTE = 'Paid inference requires launch-time authorization. Restart the terminal with paid ' +
  'inference authorized to connect a paid tier.';

async function renderAiGatewaySection(parent, events) {
  const AQ = window.AQ;
  const section = AQ.panel(parent, 'AI Gateway', {id: 'connections-ai-gateway'});
  const body = section.body;
  let paidAuthorized = false; // fail closed until GET /security reports otherwise
  let connectedTier = null;   // tier the operator submitted on the last successful connect

  const field = (id, labelText, control, help) => {
    const wrap = AQ.el('div', null, 'field');
    control.id = id;
    wrap.append(AQ.el('label', {text: labelText, attrs: {for: id}}), control);
    if (help) {
      const hint = AQ.el('p', {text: help, className: 'field-help', attrs: {id: id + '-help'}});
      control.setAttribute('aria-describedby', hint.id);
      wrap.append(hint);
    }
    return wrap;
  };
  const numberInput = (value, min, max) => {
    const input = AQ.el('input');
    input.type = 'number';
    input.inputMode = 'numeric';
    input.min = String(min);
    if (max != null) input.max = String(max);
    if (value != null) input.value = String(value);
    return input;
  };

  // 9Router is the default local gateway preset (Req 15.5).
  const preset = AQ.el('div', null, 'gateway-preset');
  preset.append(AQ.badge('Default preset', 'info'),
    AQ.el('p', {className: 'gateway-preset-text', children: [
      'Local gateway: 9Router · ', AQ.el('code', NINEROUTER_BASE_URL)]}));

  const urlInput = AQ.el('input');
  urlInput.type = 'url';
  urlInput.value = NINEROUTER_BASE_URL;
  urlInput.placeholder = NINEROUTER_BASE_URL;
  urlInput.required = true;
  urlInput.spellcheck = false;
  urlInput.setAttribute('autocomplete', 'off');
  const usePreset = AQ.button('Use 9Router preset', () => {
    urlInput.value = NINEROUTER_BASE_URL;
    urlInput.focus();
  }, {variant: 'ghost'});
  preset.append(usePreset);

  // API key: password input, autocomplete off, show/hide toggle (Req 15.2).
  const keyInput = AQ.el('input');
  keyInput.type = 'password';
  keyInput.setAttribute('autocomplete', 'off');
  keyInput.setAttribute('autocapitalize', 'off');
  keyInput.spellcheck = false;
  keyInput.placeholder = 'Enter gateway API key';
  const keyField = field('gateway-api-key', 'Gateway API key', keyInput,
    'Held in session memory only. The key is never saved to disk, browser storage, or the URL, ' +
    'and this field is cleared after a successful connect.');
  const toggle = AQ.button('', null, {variant: 'secondary', icon: 'eye', ariaLabel: 'Show API key'});
  toggle.setAttribute('aria-controls', keyInput.id);
  const setKeyVisible = visible => {
    keyInput.type = visible ? 'text' : 'password';
    toggle.setAttribute('aria-pressed', String(visible));
    toggle.setAttribute('aria-label', visible ? 'Hide API key' : 'Show API key');
    toggle.replaceChildren(AQ.icon(visible ? 'eye-off' : 'eye', {size: 16}));
  };
  toggle.addEventListener('click', () => setKeyVisible(keyInput.type === 'password'));
  setKeyVisible(false);
  const keyRow = AQ.el('div', null, 'input-with-action');
  keyInput.replaceWith(keyRow);
  keyRow.append(keyInput, toggle);

  const tierSelect = AQ.el('select');
  for (const [value, label] of GATEWAY_TIERS) tierSelect.add(new Option(label, value, value === 'free', value === 'free'));

  const grid = AQ.el('div', null, 'form-grid');
  const urlField = field('gateway-base-url', 'Gateway base URL', urlInput,
    'The 9Router default is ' + NINEROUTER_BASE_URL + '. Any OpenAI-compatible gateway URL also works.');
  urlField.classList.add('field-full');
  keyField.classList.add('field-full');
  grid.append(urlField, keyField, field('gateway-tier', 'Billing tier', tierSelect));

  // Advanced budget fields (Req 15.1). All values are validated again by the backend.
  const budgetInput = numberInput(0, 0);
  const tokenBudgetInput = numberInput(16384, 256, 100000);
  const headroomInput = numberInput(512, 0, 16384);
  const councilInput = numberInput(1024, 1, 16384);
  const proposalInput = numberInput(2048, 1, 16384);
  const timeoutInput = numberInput(null, 1, 60);
  timeoutInput.placeholder = '60 local / 10 remote';
  const modelInput = AQ.el('input');
  modelInput.type = 'text';
  modelInput.spellcheck = false;
  modelInput.setAttribute('autocomplete', 'off');
  modelInput.placeholder = 'Leave blank for gateway-managed routing';
  const advanced = AQ.el('details', null, 'gateway-advanced');
  const advancedGrid = AQ.el('div', null, 'form-grid');
  advancedGrid.append(
    field('gateway-spend-budget', 'Spending budget (nano-USD)', budgetInput, 'Zero blocks any paid spend.'),
    field('gateway-token-budget', 'Total token budget', tokenBudgetInput),
    field('gateway-headroom', 'Additional token capacity per request', headroomInput),
    field('gateway-council-output', 'Council output tokens', councilInput),
    field('gateway-proposal-output', 'Proposal output tokens', proposalInput),
    field('gateway-timeout', 'Gateway timeout (seconds)', timeoutInput),
    field('gateway-model', 'Route / Model override (optional)', modelInput),
  );
  advanced.append(AQ.el('summary', 'Advanced budget settings'), advancedGrid);

  const paidNote = AQ.el('p', {text: PAID_AUTH_NOTE, className: 'message warning gateway-paid-note',
    attrs: {id: 'gateway-paid-note'}});
  paidNote.hidden = true;
  const authLine = AQ.el('p', 'Paid inference: checking launch-time authorization…', 'field-help');

  const testBtn = AQ.button('Test Connection', null, {variant: 'secondary'});
  const saveBtn = AQ.button('Save & Connect', null, {variant: 'primary'});
  const actions = AQ.el('div', null, 'form-actions');
  actions.append(testBtn, saveBtn);

  const status = AQ.el('div', null, 'gateway-status');
  status.setAttribute('aria-live', 'polite');

  body.append(preset, grid, advanced, authLine, paidNote, actions, status);

  // Paid tier while the backend reports paid_authorized:false disables Save & Connect (Req 15.4).
  const paidBlocked = () => tierSelect.value === 'paid' && !paidAuthorized;
  const syncPaidGate = () => {
    const blocked = paidBlocked();
    paidNote.hidden = !blocked;
    saveBtn.disabled = blocked;
    if (blocked) saveBtn.setAttribute('aria-describedby', paidNote.id);
    else saveBtn.removeAttribute('aria-describedby');
  };
  tierSelect.addEventListener('change', syncPaidGate);

  const tierLabel = (tier, mode) => {
    const match = GATEWAY_TIERS.find(t => t[0] === tier);
    if (match) return match[1];
    if (mode === 'free-only') return 'Free';
    if (mode === 'budget-controlled') return 'Budget-controlled (subscription or paid)';
    return mode ? String(mode) : null;
  };

  // Resolved route, tier and credential readiness (Req 15.3). Values come only
  // from the backend provider summary; no secret is part of that payload.
  const renderStatus = data => {
    status.replaceChildren();
    status.append(AQ.el('h3', 'Connection status', 'gateway-status-title'));
    const saved = data && data.saved_gateway;
    const profile = data && Array.isArray(data.profiles) ? data.profiles.find(p => p.id === 'gateway') : null;
    if (!saved || !profile) {
      AQ.emptyState(status, {title: 'No AI Gateway connected',
        message: 'Enter the gateway base URL and API key, then choose Save & Connect.'});
      return;
    }
    const roleChain = data.routes && Object.values(data.routes)[0];
    const route = Array.isArray(roleChain) && roleChain.length
      ? roleChain.map(r => r.provider + '/' + r.model).join(' → ') : saved.model;
    const ready = profile.credential_configured === true;
    const list = AQ.el('dl', null, 'kv-list');
    const row = (term, value) => list.append(AQ.el('dt', term),
      AQ.el('dd', value instanceof Node ? value : AQ.fmt(value)));
    row('Gateway endpoint', saved.base_url);
    row('Resolved route', route);
    row('Billing tier', tierLabel(connectedTier, data.mode));
    row('Credential readiness', ready
      ? AQ.badge('Ready · held in session memory', 'positive')
      : AQ.badge('No credential held this session', 'warning'));
    row('Terminal inference', data.terminal_inference);
    status.append(list);
  };

  const failure = (err, secret) => {
    const mapped = AQ.errorMessage(err);
    const detail = err && typeof err.detail === 'string' && err.detail !== 'network' ? err.detail : '';
    // Never echo a backend message that could contain the submitted key.
    const safeDetail = detail && !(secret && detail.includes(secret)) ? ' ' + detail : '';
    AQ.alertNear(actions, mapped.message + safeDetail, {code: mapped.code});
  };
  const basePayload = () => ({base_url: urlInput.value.trim(), secret: keyInput.value, model: modelInput.value.trim()});
  const optionalNumber = input => (input.value.trim() === '' ? null : Number(input.value));

  testBtn.addEventListener('click', () => AQ.busy(testBtn, async () => {
    AQ.clearAlert(actions);
    const payload = basePayload();
    setKeyVisible(false);
    try {
      const result = await AQ.api('/providers/test', payload);
      if (!parent.isConnected) return;
      const d = result.data || {};
      AQ.toast(d.resolved_model ? 'Connection OK · route ' + d.resolved_model
        : 'Connection OK · ' + AQ.fmt(d.model_count) + ' model(s) available');
    } catch (err) {
      if (parent.isConnected) failure(err, payload.secret);
    }
  }));

  saveBtn.addEventListener('click', async () => {
    if (paidBlocked()) { syncPaidGate(); return; }
    AQ.clearAlert(actions);
    const payload = Object.assign(basePayload(), {
      tier: tierSelect.value,
      cost_nano_usd: Number(budgetInput.value || 0),
      token_budget: Number(tokenBudgetInput.value || 16384),
      reservation_headroom_tokens: Number(headroomInput.value || 0),
      max_output_tokens: Number(councilInput.value || 1024),
      proposal_max_output_tokens: Number(proposalInput.value || 2048),
      timeout_seconds: optionalNumber(timeoutInput),
    });
    setKeyVisible(false);
    try {
      const result = await AQ.busy(saveBtn, () => AQ.api('/providers/connect', payload));
      if (!parent.isConnected) return;
      keyInput.value = '';
      connectedTier = payload.tier;
      renderStatus(result.data);
      AQ.toast('AI Gateway connected (session memory only).');
    } catch (err) {
      if (parent.isConnected) failure(err, payload.secret);
    } finally {
      payload.secret = '';
      syncPaidGate();
    }
  });

  // "Disconnect all credentials" (Req 16.5) also clears the gateway key; re-read
  // the backend summary so this section never claims a credential it lost.
  events.addEventListener('aq:credentials-changed', async () => {
    try {
      const again = await AQ.api('/providers');
      if (parent.isConnected) renderStatus(again.data || {});
    } catch (err) {
      if (parent.isConnected) AQ.panelState(status, 'error', {error: err});
    }
  });

  syncPaidGate();
  AQ.panelState(status, 'loading', {message: 'Reading gateway status…'});
  const [security, providers] = await Promise.allSettled([AQ.api('/security'), AQ.api('/providers')]);
  if (!parent.isConnected) return;
  paidAuthorized = security.status === 'fulfilled' && security.value.data
    && security.value.data.paid_authorized === true;
  authLine.textContent = paidAuthorized ? 'Paid inference: authorized at launch for this session.'
    : 'Paid inference: not authorized at launch. Free and subscription tiers remain available.';
  syncPaidGate();
  AQ.panelState(status, 'success');
  if (providers.status === 'fulfilled') {
    const data = providers.value.data || {};
    if (data.saved_gateway) {
      urlInput.value = data.saved_gateway.base_url || NINEROUTER_BASE_URL;
      modelInput.value = data.saved_gateway.model || '';
    }
    renderStatus(data);
  } else {
    const retry = async () => {
      const again = await AQ.api('/providers');
      if (!parent.isConnected) return;
      AQ.panelState(status, 'success');
      renderStatus(again.data || {});
    };
    AQ.panelState(status, 'error', {error: providers.reason, retry});
  }
}

// Broker, exchange and wallet connectors (Requirement 16). Every value comes from
// GET /api/trading/connectors or GET /api/trading/settings and reaches the DOM as
// text. Secret inputs are never prefilled: the masked "***" values in the settings
// payload are ignored and only the has_* flags are shown (Req 16.4). A secret field
// left blank is sent as "***", which the backend treats as "keep the held
// Session_Secret"; the AI Gateway key is always sent as "***" because it is not
// edited here (Req 16.3). Secret inputs are cleared after every save attempt.
const CONNECTOR_SAFETY = [
  'Live execution is disabled for every connector. Orders fill only on the built-in paper account.',
  'MT5 requires a verified demo account. Real (live) MT5 accounts are rejected.',
  'Solana monitoring reads a public wallet address only and never accepts private keys or seed phrases.',
];
const CONNECTOR_CAPABILITIES = [
  ['historical_candles', 'Historical candles'], ['realtime_quotes', 'Real-time quotes'],
  ['bid_ask_spread', 'Bid/ask spread'], ['paper_execution', 'Paper execution'],
  ['demo_execution', 'Demo execution'], ['short_selling', 'Short selling'],
  ['wallet_monitoring', 'Wallet monitoring'],
];
// Non-secret settings the connector form does not edit; they are sent back unchanged.
const CONNECTOR_PASSTHROUGH = ['ai_base_url', 'ai_combo', 'starting_balance', 'max_drawdown_pct'];
const CONNECTOR_SECRETS = [
  ['mt5_password', 'has_mt5_password'], ['ccxt_api_key', 'has_ccxt_api_key'], ['ccxt_api_secret', 'has_ccxt_api_secret'],
];
const UNCHANGED_SECRET = '***';

function connectionField(id, labelText, control, help) {
  const AQ = window.AQ;
  const wrap = AQ.el('div', null, 'field');
  control.id = id;
  wrap.append(AQ.el('label', {text: labelText, attrs: {for: id}}), control);
  if (help) {
    const hint = AQ.el('p', {text: help, className: 'field-help', attrs: {id: id + '-help'}});
    control.setAttribute('aria-describedby', hint.id);
    wrap.append(hint);
  }
  return wrap;
}

function connectionInput(type, maxLength) {
  const input = window.AQ.el('input');
  input.type = type;
  input.spellcheck = false;
  input.setAttribute('autocomplete', 'off');
  input.setAttribute('autocapitalize', 'off');
  if (maxLength) input.maxLength = maxLength;
  return input;
}

function renderConnectorSection(parent) {
  const AQ = window.AQ;
  const notify = () => parent.dispatchEvent(new CustomEvent('aq:credentials-changed'));

  // --- Connector status cards (Req 16.1, 16.6, 16.8) -------------------------
  const section = AQ.panel(parent, 'Broker, exchange, and wallet connectors', {id: 'connections-connectors'});
  const safety = AQ.el('ul', null, 'connector-safety');
  safety.setAttribute('aria-label', 'Connector safety');
  for (const line of CONNECTOR_SAFETY) safety.append(AQ.el('li', line));
  const host = AQ.el('div', null, 'connector-cards');
  const grid = AQ.el('div', null, 'connector-grid');
  host.append(grid);
  section.body.append(safety, host);
  const cards = new Map();

  const updateCard = (card, record) => {
    card.record = record;
    card.title.textContent = AQ.fmt(record.name);
    const badge = AQ.provenanceBadge(AQ.provenance({mode: record.mode, kind: record.kind}));
    card.badge.replaceWith(badge);
    card.badge = badge;
    const caps = record.capabilities && typeof record.capabilities === 'object' ? record.capabilities : {};
    const supported = CONNECTOR_CAPABILITIES.filter(([key]) => caps[key] === true).map(([, label]) => label);
    const list = AQ.el('dl', null, 'kv-list');
    const row = (term, value) => list.append(AQ.el('dt', term),
      AQ.el('dd', value instanceof Node ? value : AQ.fmt(value)));
    row('Mode', record.mode);
    row('Connection', record.connected === true ? AQ.badge('Connected', 'positive') : AQ.badge('Not connected', 'warning'));
    row('Status', record.status_text);
    row('Capabilities', supported.length ? supported.join(', ') : 'None reported');
    row('Live execution', caps.live_execution === true ? 'Reported enabled' : 'Disabled');
    row('Last checked (UTC)', AQ.formatTime(record.last_checked_utc, 'UTC'));
    row('Error detail', record.error ? record.error : 'None');
    card.details.replaceChildren(list);
  };

  const createCard = id => {
    const root = AQ.el('article', null, 'card connector-card');
    root.dataset.connector = id;
    const title = AQ.el('h3', null, 'connector-card-title');
    title.id = 'connector-' + id.replace(/[^a-z0-9_-]/gi, '-') + '-title';
    root.setAttribute('aria-labelledby', title.id);
    const header = AQ.el('div', null, 'connector-card-header');
    const badge = AQ.el('span');
    header.append(title, badge);
    const details = AQ.el('div', null, 'connector-details');
    const card = {root, title, badge, details, record: null};
    const test = AQ.button('Test', async () => {
      AQ.clearAlert(test);
      try {
        await AQ.busy(test, loadConnectors);
        if (!parent.isConnected) return;
        const fresh = cards.get(id);
        AQ.toast(fresh ? AQ.fmt(fresh.record.name) + ': ' + AQ.fmt(fresh.record.status_text)
          : 'Connector status refreshed.', {tone: 'info'});
      } catch (err) {
        if (parent.isConnected && test.isConnected) AQ.alertNear(test, err);
      }
    }, {variant: 'secondary', icon: 'refresh'});
    card.test = test;
    const actions = AQ.el('div', null, 'form-actions');
    actions.append(test);
    root.append(header, details, actions);
    return card;
  };

  const renderCards = list => {
    const ordered = [];
    const seen = new Set();
    for (const record of list) {
      if (!record || typeof record !== 'object') continue;
      const id = String(record.connector_id || record.kind || 'connector-' + ordered.length);
      if (seen.has(id)) continue;
      seen.add(id);
      let card = cards.get(id);
      if (!card) { card = createCard(id); cards.set(id, card); }
      updateCard(card, record);
      card.test.setAttribute('aria-label', 'Test ' + AQ.fmt(record.name));
      ordered.push(card.root);
    }
    for (const [id, card] of cards) if (!seen.has(id)) { card.root.remove(); cards.delete(id); }
    // Re-order only when the set changed, so a focused Test button keeps focus.
    const same = ordered.length === grid.children.length && ordered.every((node, i) => grid.children[i] === node);
    if (!same) grid.replaceChildren(...ordered);
    if (!ordered.length) AQ.panelState(host, 'empty', {message: 'The terminal reported no connectors.'});
    else AQ.panelState(host, 'success');
  };

  // Test (Req 16.6) and every save re-read GET /api/trading/connectors.
  async function loadConnectors() {
    const data = await AQ.api('/api/trading/connectors');
    if (!parent.isConnected) return;
    renderCards(Array.isArray(data.connectors) ? data.connectors : []);
  }

  // --- Connector settings form (Req 16.2-16.5) --------------------------------
  const form = AQ.panel(parent, 'Connector settings', {id: 'connections-connector-settings'});
  let settings = null; // last redacted payload from the backend; null fails closed

  const mt5Login = connectionInput('text', 64);
  mt5Login.inputMode = 'numeric';
  const mt5Server = connectionInput('text', 128);
  mt5Server.placeholder = 'Broker demo server, e.g. MetaQuotes-Demo';
  const exchange = connectionInput('text', 32);
  exchange.placeholder = 'binance';
  const testnet = AQ.el('input');
  testnet.type = 'checkbox';
  testnet.id = 'connector-ccxt-testnet';
  const rpcUrl = connectionInput('url', 256);
  rpcUrl.placeholder = 'https://api.mainnet-beta.solana.com';
  const wallet = connectionInput('text', 64);

  const secretInputs = {};
  const secretField = (key, id, labelText, emptyPlaceholder) => {
    const input = connectionInput('password', 256);
    input.dataset.emptyPlaceholder = emptyPlaceholder;
    const wrap = connectionField(id, labelText, input,
      'Held in session memory only. Never saved to disk, browser storage, or the URL.');
    const held = AQ.el('p', null, 'field-help secret-held');
    held.id = id + '-held';
    input.setAttribute('aria-describedby', input.getAttribute('aria-describedby') + ' ' + held.id);
    wrap.append(held);
    secretInputs[key] = {input, held};
    return wrap;
  };
  const showHeld = () => {
    for (const [key, flag] of CONNECTOR_SECRETS) {
      const {input, held} = secretInputs[key];
      const isHeld = !!settings && settings[flag] === true;
      held.replaceChildren(isHeld ? AQ.badge('Session secret held', 'positive') : AQ.badge('No secret held', 'neutral'),
        isHeld ? ' Leave blank to keep it.' : ' Not set for this session.');
      input.placeholder = isHeld ? 'Leave blank to keep the held secret' : input.dataset.emptyPlaceholder;
    }
  };
  const clearSecrets = () => { for (const [key] of CONNECTOR_SECRETS) secretInputs[key].input.value = ''; };

  const fieldset = (legend, note, ...fields) => {
    const node = AQ.el('fieldset', null, 'connector-fieldset');
    node.append(AQ.el('legend', legend));
    if (note) node.append(AQ.el('p', note, 'field-help connector-fieldset-note'));
    const inner = AQ.el('div', null, 'form-grid');
    inner.append(...fields);
    node.append(inner);
    return node;
  };
  const testnetField = AQ.el('div', null, 'connector-check');
  testnetField.append(AQ.el('label', {children: [testnet, ' Use exchange testnet (sandbox)']}));
  const mt5Set = fieldset('MetaTrader 5 demo', 'Only a verified MT5 demo account connects. Live accounts are rejected.',
    connectionField('connector-mt5-login', 'MT5 demo login', mt5Login),
    connectionField('connector-mt5-server', 'MT5 demo server', mt5Server),
    secretField('mt5_password', 'connector-mt5-password', 'MT5 demo password', 'Enter MT5 demo password'));
  const ccxtSet = fieldset('CCXT crypto exchange', 'Testnet or public read-only access. No live orders are routed.',
    connectionField('connector-ccxt-exchange', 'Exchange', exchange, 'CCXT exchange id, for example binance.'),
    testnetField,
    secretField('ccxt_api_key', 'connector-ccxt-api-key', 'Exchange API key', 'Enter exchange API key'),
    secretField('ccxt_api_secret', 'connector-ccxt-api-secret', 'Exchange API secret', 'Enter exchange API secret'));
  const solanaSet = fieldset('Solana wallet monitor', 'Public address only. Never enter a private key or seed phrase.',
    connectionField('connector-solana-rpc', 'Solana RPC URL', rpcUrl),
    connectionField('connector-solana-wallet', 'Public wallet address', wallet,
      'A public Solana address. Private keys and seed phrases are never accepted.'));

  const legacyNote = AQ.el('p', 'Legacy plaintext secrets were removed from the settings file. ' +
    'Re-enter them for this session if needed.', 'message');
  const saveBtn = AQ.button('Save connector settings', null, {variant: 'primary'});
  const disconnectBtn = AQ.button('Disconnect all credentials', null, {variant: 'danger'});
  const actions = AQ.el('div', null, 'form-actions');
  actions.append(disconnectBtn, saveBtn);
  form.body.append(mt5Set, ccxtSet, solanaSet, actions);

  const applySettings = data => {
    settings = data && typeof data === 'object' ? data : null;
    if (!settings) return;
    const text = v => (typeof v === 'string' ? v : '');
    mt5Login.value = text(settings.mt5_login);
    mt5Server.value = text(settings.mt5_server);
    exchange.value = text(settings.ccxt_exchange);
    testnet.checked = settings.ccxt_testnet !== false;
    rpcUrl.value = text(settings.solana_rpc_url);
    wallet.value = text(settings.solana_wallet);
    if (settings.legacy_plaintext_migrated === true && !legacyNote.isConnected) actions.before(legacyNote);
    showHeld();
  };
  async function loadSettings() {
    const data = await AQ.api('/api/trading/settings');
    if (parent.isConnected) applySettings(data);
  }

  const validRpc = value => {
    if (value === '') return true;
    try { const url = new URL(value); return url.protocol === 'http:' || url.protocol === 'https:'; }
    catch (_) { return false; }
  };

  saveBtn.addEventListener('click', async () => {
    AQ.clearAlert(actions);
    AQ.clearAlert(rpcUrl);
    if (!settings) { AQ.alertNear(actions, 'Connector settings are not loaded yet. Reload the page and try again.'); return; }
    const rpc = rpcUrl.value.trim();
    if (!validRpc(rpc)) { AQ.alertNear(rpcUrl, 'Enter an http or https Solana RPC URL.'); rpcUrl.focus(); return; }
    const payload = {};
    for (const key of CONNECTOR_PASSTHROUGH) if (typeof settings[key] === 'string') payload[key] = settings[key];
    Object.assign(payload, {
      ai_api_key: UNCHANGED_SECRET,
      mt5_login: mt5Login.value.trim(),
      mt5_server: mt5Server.value.trim(),
      ccxt_exchange: exchange.value.trim().toLowerCase() || 'binance',
      ccxt_testnet: testnet.checked,
      solana_rpc_url: rpc,
      solana_wallet: wallet.value.trim(),
    });
    for (const [key] of CONNECTOR_SECRETS) {
      const value = secretInputs[key].input.value;
      payload[key] = value === '' ? UNCHANGED_SECRET : value;
    }
    clearSecrets(); // never left in the DOM after submission
    try {
      const saved = await AQ.busy(saveBtn, () => AQ.api('/api/trading/settings', payload));
      if (!parent.isConnected) return;
      applySettings(saved);
      AQ.toast('Connector settings saved. Secrets are held in session memory only.');
      await loadConnectors().catch(err => { if (parent.isConnected) AQ.alertNear(actions, err); });
    } catch (err) {
      if (parent.isConnected) AQ.alertNear(actions, err);
    } finally {
      for (const [key] of CONNECTOR_SECRETS) payload[key] = '';
    }
  });

  disconnectBtn.addEventListener('click', async () => {
    AQ.clearAlert(actions);
    const confirmed = await AQ.dialog({
      title: 'Disconnect all credentials?',
      body: 'This clears every session secret held by the terminal: the AI Gateway key, the MT5 demo password, ' +
        'and the exchange API key and secret. Saved non-secret settings are kept.',
      confirmLabel: 'Disconnect all',
      danger: true,
      onConfirm: () => AQ.api('/api/trading/credentials/disconnect', {}),
    });
    if (!confirmed || !parent.isConnected) return;
    clearSecrets();
    AQ.toast('All session credentials disconnected.');
    notify();
    const [reread, status] = await Promise.allSettled([loadSettings(), loadConnectors()]);
    if (!parent.isConnected) return;
    if (reread.status === 'rejected') {
      settings = null; // fail closed: Save stays blocked until settings are re-read
      showHeld();
      AQ.alertNear(actions, reread.reason);
    } else if (status.status === 'rejected') {
      AQ.alertNear(actions, status.reason);
    }
  });

  // --- Read-only market diagnostics (Req 16.7) --------------------------------
  const diag = AQ.panel(parent, 'Read-only market diagnostics', {id: 'connections-diagnostics'});
  diag.body.append(AQ.el('p', 'Public read-only checks. They contact the market source only when you run them ' +
    'and never place an order.', 'field-help'));
  const checks = [
    ['Binance public ticker (BTC/USDT)', '/api/trading/market-quote/binance', d =>
      `Last ${AQ.fmt(d.price)} · Bid ${AQ.fmt(d.bid)} · Ask ${AQ.fmt(d.ask)} · ${AQ.formatTime(d.timestamp_utc, 'UTC')}`],
    ['Binance closed 1-minute bar (BTC/USDT)', '/api/trading/market-bar/binance', d =>
      `O ${AQ.fmt(d.open)} · H ${AQ.fmt(d.high)} · L ${AQ.fmt(d.low)} · C ${AQ.fmt(d.close)} · ` +
      `Volume ${AQ.fmt(d.volume)} · Bar start ${AQ.formatTime(d.start_utc, 'UTC')}`],
    ['MT5 demo quote (XAU/USD)', '/api/trading/market-quote/mt5', d =>
      `Bid ${AQ.fmt(d.bid)} · Ask ${AQ.fmt(d.ask)} · Mid ${AQ.fmt(d.price)} · ${AQ.formatTime(d.timestamp_utc, 'UTC')}`],
  ];
  const diagTable = AQ.table(diag.body, ['Check', 'Provenance', 'Result'],
    checks.map(([label]) => [label, AQ.provenanceBadge('UNAVAILABLE'), 'Not run yet']),
    {label: 'Read-only market diagnostics'});
  const diagRows = [...diagTable.tBodies[0].rows];
  for (const tr of diagRows) tr.cells[2].setAttribute('aria-live', 'polite');
  const runBtn = AQ.button('Run market diagnostics', null, {variant: 'secondary', icon: 'refresh'});
  const diagActions = AQ.el('div', null, 'form-actions');
  diagActions.append(runBtn);
  diag.body.append(diagActions);
  runBtn.addEventListener('click', () => AQ.busy(runBtn, async () => {
    for (const tr of diagRows) tr.cells[2].textContent = 'Checking…';
    const results = await Promise.allSettled(checks.map(([, path]) => AQ.api(path)));
    if (!parent.isConnected) return;
    results.forEach((result, i) => {
      const [, , describe] = checks[i];
      const [, provCell, resultCell] = diagRows[i].cells;
      if (result.status === 'fulfilled' && result.value && typeof result.value === 'object') {
        provCell.replaceChildren(AQ.provenanceBadge(AQ.provenance(result.value)));
        resultCell.replaceChildren(describe(result.value));
      } else {
        const mapped = AQ.errorMessage(result.reason);
        provCell.replaceChildren(AQ.provenanceBadge('UNAVAILABLE'));
        resultCell.replaceChildren('Unavailable · ' + mapped.message,
          mapped.code ? AQ.el('span', 'Code: ' + mapped.code, 'error-code') : '');
      }
    });
  }));

  // --- Initial load -----------------------------------------------------------
  AQ.panelState(host, 'loading', {message: 'Reading connector status…'});
  const settingsState = AQ.el('div');
  form.body.prepend(settingsState);
  AQ.panelState(settingsState, 'loading', {message: 'Reading connector settings…'});
  const initialSettings = async () => {
    await loadSettings();
    AQ.panelState(settingsState, 'success');
  };
  const initialConnectors = loadConnectors().catch(err => {
    if (parent.isConnected) AQ.panelState(host, 'error', {error: err, retry: loadConnectors});
  });
  const initialForm = initialSettings().catch(err => {
    if (parent.isConnected) AQ.panelState(settingsState, 'error', {error: err, retry: initialSettings});
  });
  return Promise.all([initialConnectors, initialForm]);
}

async function connectionsView(parent) {
  // Both sections append their panels synchronously, then load in parallel.
  const gateway = el('details', null, 'technical-details');
  gateway.append(el('summary', 'AI Gateway'));
  const gatewayBody = el('div');
  gateway.append(gatewayBody);
  parent.append(gateway);
  await Promise.all([renderAiGatewaySection(gatewayBody, parent), renderConnectorSection(parent)]);
}

// Settings page (Requirements 11.6, 11.7 and 17). Display preferences live only in
// the Preference_Store (AQ.loadPrefs/AQ.savePrefs, localStorage 'aq.prefs', three
// non-sensitive keys) and apply immediately: savePrefs sets <html data-density>,
// the formatTime() default zone, and pages built afterwards read autoRefresh.
// Risk limits are tighten-only: the backend rejects any value above its shipped
// ceiling with risk_limit_out_of_bounds and leaves every limit unchanged.
const PREF_TIMEZONES = [['UTC', 'UTC'], ['Asia/Jakarta', 'Asia/Jakarta (WIB)'], ['local', 'Browser local time']];
const RISK_FIELDS = [
  ['max_drawdown_pct', 'Maximum drawdown (%)', 'New paper entries are rejected once drawdown reaches this percentage.'],
  ['max_position_pct', 'Maximum position size (% of cash)', 'Largest single paper order as a percentage of available cash.'],
  ['max_aggregate_exposure_pct', 'Maximum aggregate exposure (% of cash)',
    'Total open paper exposure as a percentage of available cash.'],
  ['stop_loss_pct', 'Runner stop loss (fraction of price)', 'Autonomous runner stop distance, for example 0.015 = 1.5%.'],
  ['take_profit_pct', 'Runner take profit (fraction of price)', 'Autonomous runner target distance, for example 0.03 = 3%.'],
];

function renderPreferencesSection(parent) {
  const AQ = window.AQ;
  const section = AQ.panel(parent, 'Display preferences', {id: 'settings-preferences'});
  section.body.append(AQ.el('p', 'Display preferences are saved in this browser.', 'field-help'));
  let prefs = AQ.loadPrefs();
  const save = partial => { prefs = AQ.savePrefs(partial); sync(); };

  const tzSelect = AQ.el('select');
  tzSelect.id = 'settings-timezone';
  for (const [value, label] of PREF_TIMEZONES) tzSelect.add(new Option(label, value));
  tzSelect.addEventListener('change', () => save({timezone: tzSelect.value}));
  const tzField = AQ.el('div', null, 'field');
  tzField.append(AQ.el('label', {text: 'Display time zone', attrs: {for: tzSelect.id}}), tzSelect);

  const density = AQ.segmented([
    ['comfortable', 'Comfortable', 'Standard row and panel spacing.'],
    ['compact', 'Compact', 'Tighter table rows and panels.'],
  ], prefs.density, value => save({density: value}), {label: 'Table density'});
  const refresh = AQ.segmented([
    [true, 'On', 'Refresh watchlist quotes every five seconds.'],
    [false, 'Off', 'The watchlist opens paused; resume it on the Trading Workstation when needed.'],
  ], prefs.autoRefresh, value => save({autoRefresh: value}), {label: 'Automatic market refresh'});

  const grid = AQ.el('div', null, 'form-grid');
  grid.append(tzField, density, refresh);
  const preview = AQ.el('p', null, 'field-help');
  preview.id = 'settings-time-preview';
  preview.setAttribute('role', 'status');
  tzSelect.setAttribute('aria-describedby', preview.id);
  section.body.append(grid, preview);

  function sync() {
    tzSelect.value = prefs.timezone;
    density.setValue(prefs.density);
    refresh.setValue(prefs.autoRefresh);
    preview.textContent = `Times now display as ${AQ.formatTime(new Date().toISOString())}. ` +
      `Density ${prefs.density} · automatic market refresh ${prefs.autoRefresh ? 'on' : 'off'}.`;
  }
  // Keep the controls current if preferences change elsewhere; detach once the page is gone.
  const onPrefs = event => {
    if (!section.isConnected) { window.removeEventListener('aq:prefs', onPrefs); return; }
    prefs = AQ.normalizePrefs(event.detail);
    sync();
  };
  window.addEventListener('aq:prefs', onPrefs);
  sync();
}

async function renderRiskSection(parent) {
  const AQ = window.AQ;
  const section = AQ.panel(parent, 'Risk limits', {id: 'settings-risk', provenance: 'PAPER'});
  section.body.append(AQ.el('p', 'Shipped ceilings are fixed. Active limits may be adjusted within those ceilings. ' +
    'Each value must be greater than zero and no higher than its shipped ceiling; invalid updates keep the current limits.',
  'message settings-risk-note'));
  const host = AQ.el('div');
  section.body.append(host);
  const inputs = {};
  const helps = {};
  const grid = AQ.el('div', null, 'form-grid');
  for (const [key, label, description] of RISK_FIELDS) {
    const input = AQ.el('input');
    input.type = 'text';
    input.id = `risk-${key}`;
    input.inputMode = 'decimal';
    input.spellcheck = false;
    input.setAttribute('autocomplete', 'off');
    const help = AQ.el('p', {text: description, className: 'field-help', attrs: {id: `${input.id}-help`}});
    const limits = AQ.el('p', {text: 'Applied — · Ceiling —', className: 'field-help', attrs: {id: `${input.id}-limits`}});
    input.setAttribute('aria-describedby', `${limits.id} ${help.id}`);
    const field = AQ.el('div', null, 'field');
    field.append(AQ.el('label', {text: label, attrs: {for: input.id}}), input, limits, help);
    const cell = AQ.el('div'); // grid cell: an inline field error lands under its field
    cell.append(field);
    grid.append(cell);
    inputs[key] = input;
    helps[key] = limits;
  }
  const facts = AQ.el('dl', null, 'kv-list');
  const fact = (term, value) => { facts.append(AQ.el('dt', term), AQ.el('dd', value)); };
  const save = AQ.button('Save risk limits', null, {variant: 'primary', icon: 'check'});
  const actions = AQ.el('div', null, 'form-actions');
  actions.append(save);

  function render(payload, {resetInputs = true} = {}) {
    if (!payload || typeof payload.limits !== 'object' || !payload.limits ||
        typeof payload.ceilings !== 'object' || !payload.ceilings) throw new Error('operation_failed');
    for (const [key] of RISK_FIELDS) {
      const applied = payload.limits[key];
      const ceiling = payload.ceilings[key];
      helps[key].textContent = `Applied ${AQ.fmt(applied)} · Ceiling ${AQ.fmt(ceiling)}`;
      if (resetInputs) inputs[key].value = applied == null ? '' : String(applied);
    }
    facts.replaceChildren();
    // Req 11.7: short selling is shown as disabled and no control can enable it.
    fact('Short selling', 'Disabled. SELL only reduces or closes an existing long paper position.');
    fact('Fee', `${AQ.fmt(payload.fee_bps)} bps (read-only)`);
    fact('Slippage', `${AQ.fmt(payload.slippage_bps)} bps (read-only)`);
    // The editor appears only after a successful read, so no placeholder value is ever editable.
    if (!grid.isConnected) section.body.append(grid, facts, actions);
  }
  async function load() {
    AQ.panelState(host, 'loading', {message: 'Reading risk limits…'});
    render(await AQ.api('/api/trading/risk'));
    AQ.panelState(host, 'success');
  }

  save.addEventListener('click', () => {
    AQ.clearAlert(actions);
    const body = {};
    let firstInvalid = null;
    for (const [key] of RISK_FIELDS) {
      const input = inputs[key];
      AQ.clearAlert(input);
      const value = input.value.trim();
      if (AQ.isPositiveDecimal(value)) {
        input.removeAttribute('aria-invalid');
        body[key] = value;
      } else {
        input.setAttribute('aria-invalid', 'true');
        AQ.alertNear(input, 'Enter a positive decimal number, for example 10 or 0.01.');
        firstInvalid = firstInvalid || input;
      }
    }
    if (firstInvalid) { firstInvalid.focus(); return; } // never reaches the network
    return AQ.busy(save, async () => {
      try {
        const payload = await AQ.api('/api/trading/risk', body);
        if (!section.isConnected) return;
        render(payload);
        AQ.toast('Risk limits saved.');
      } catch (err) {
        if (!section.isConnected) return;
        AQ.alertNear(actions, err);
        // Show the limits the backend still applies; keep the operator's entries for correction.
        try { render(await AQ.api('/api/trading/risk'), {resetInputs: false}); } catch (_) { /* keep last read */ }
      }
    });
  });

  try { await load(); } catch (err) {
    if (section.isConnected) AQ.panelState(host, 'error', {error: err, retry: () => load()});
  }
}

async function renderDiagnosticsSection(parent) {
  const AQ = window.AQ;
  const section = AQ.panel(parent, 'System diagnostics', {id: 'settings-diagnostics'});
  const link = AQ.el('a', {text: 'Open Security & Admission', className: 'link', attrs: {href: '#security'}});
  section.body.append(AQ.el('p', {className: 'field-help', children: [
    'Historical admission gates and local execution restrictions are listed on the Security & Admission page. ',
    link]}));
  const host = AQ.el('div');
  section.body.append(host);
  async function load() {
    AQ.panelState(host, 'loading', {message: 'Reading system health…'});
    const health = await AQ.api('/health');
    if (!section.isConnected) return;
    const facts = AQ.el('dl', null, 'kv-list');
    for (const [term, value] of [
      ['Version', health.version], ['Status', health.status], ['Worker limit', health.worker_limit],
      ['Maximum pending jobs', health.max_pending],
      ['External inference', health.external_inference === true ? 'Enabled' : 'Disabled'],
    ]) facts.append(AQ.el('dt', term), AQ.el('dd', AQ.fmt(value)));
    const engines = health.engines && typeof health.engines === 'object' ? Object.entries(health.engines) : [];
    const deps = health.dependencies && typeof health.dependencies === 'object' ? Object.entries(health.dependencies) : [];
    host.replaceChildren(facts);
    AQ.table(host, ['Engine', 'Available'], engines.map(([name, ok]) => [name, ok === true ? 'Yes' : 'No']),
      {label: 'Engine availability'});
    AQ.table(host, ['Package', 'Installed version'], deps.map(([name, ver]) => [name, ver == null ? 'Not installed' : ver]),
      {label: 'Optional dependency versions'});
    AQ.panelState(host, 'success');
  }
  try { await load(); } catch (err) {
    if (section.isConnected) AQ.panelState(host, 'error', {error: err, retry: () => load()});
  }
}

function settingsView(parent) {
  renderPreferencesSection(parent);
  const bot = AQ.panel(parent, 'Bot preferences');
  const links = el('div', null, 'control-group');
  const risk = navLink('risk', 'Risk limits', 'security');
  risk.className = 'inline-link';
  links.append(AQ.button('Open bot settings', async () => {
    await go('trading');
    const settings = main.querySelector('.runner-details');
    if (settings) {
      settings.open = true;
      settings.querySelector('summary').focus();
    }
  }, {variant: 'secondary', icon: 'trading'}), risk);
  bot.body.append(links);
}

// Portfolio & History page (Requirement 13). Every value comes from the Paper_Engine
// summary (/api/trading/summary, latest 50 orders and 50 closed positions, latest 100
// equity points), the in-memory runner history (/api/trading/autonomous/status) or the
// connector list (/api/trading/connectors). Metrics and the journal filter are the pure
// AQ.portfolio helpers; the journal rows exactly as displayed are kept in
// AQ.portfolio.displayedJournal() for the CSV export.
const PORTFOLIO_CURVE_COLORS = {equity: '#6ce2ca', drawdown: '#6c9cff'};
const PORTFOLIO_FILTER_LABELS = {symbol: 'Symbol', side: 'Side', status: 'Status', source: 'Source'};
const PORTFOLIO_STATUS_TONES = {FILLED: 'positive', PENDING_APPROVAL: 'warning', REJECTED: 'danger',
  BLOCKED: 'danger', CANCELLED: 'neutral', EXPIRED: 'neutral', SIGNAL_ONLY: 'info', HOLD: 'neutral'};

// Downloads text as a file through a blob: object URL and a temporary anchor with a
// `download` attribute. Navigating an anchor is not governed by the terminal CSP's
// fetch directives, so no CSP change is needed and no data: URL is used.
function portfolioDownload(filename, text, type) {
  const url = URL.createObjectURL(new Blob([text], {type}));
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.hidden = true;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

// azworxquant-paper-journal-YYYYMMDDTHHMMSSZ.csv (UTC).
function portfolioCsvName() {
  const stamp = new Date().toISOString().replace(/\.\d+Z$/, 'Z').replace(/[-:]/g, '');
  return 'azworxquant-paper-journal-' + stamp + '.csv';
}

function portfolioSide(text) {
  const node = el('span', null, text === 'BUY' ? 'side-buy' : text === 'SELL' ? 'side-sell' : null);
  node.textContent = text;
  return node;
}

function portfolioPnl(value) {
  const AQ = window.AQ;
  const sign = AQ.portfolio.decimalSign(value);
  const node = el('span', null, sign > 0 ? 'pnl-pos' : sign < 0 ? 'pnl-neg' : null);
  if (sign) node.append(AQ.icon(sign > 0 ? 'arrow-up' : 'arrow-down', {size: 12}),
    AQ.srOnly(sign > 0 ? 'Profit: ' : 'Loss: '));
  node.append(document.createTextNode(AQ.money(value)));
  return node;
}

// Equity or drawdown curve: a Lightweight line chart when the verified bundle is
// loaded, otherwise a table of the most recent points (never an invented value).
function portfolioCurve(body, {label, ariaLabel, color, points, valueHeader, display}) {
  const AQ = window.AQ;
  const usable = points.filter(p => p.y != null && p.y !== '' && AQ.portfolio.parseDecimal(p.y) !== null);
  if (usable.length < 2) {
    AQ.emptyState(body, {icon: 'forecast', message: 'Not enough equity points yet. Paper activity builds the curve.'});
    return;
  }
  const latest = usable[usable.length - 1];
  const summary = `Latest ${valueHeader.toLowerCase()} ${display(latest.y)} at ${AQ.formatTime(latest.x)} · `
    + `${usable.length} points.`;
  if (window.LightweightCharts && typeof window.LightweightCharts.createChart === 'function') {
    // The chart helper links this summary to the chart (Requirement 18.8).
    chart(body, [{label, color, points: usable}], null, {name: ariaLabel, summary});
  } else {
    body.append(el('p', 'Interactive charts are unavailable. Showing the most recent points.', 'field-help'));
    AQ.table(body, ['Time', valueHeader], usable.slice(-20).reverse().map(p => [AQ.formatTime(p.x), display(p.y)]),
      {label: ariaLabel + ', most recent points'});
    body.append(el('p', summary, 'chart-summary'));
  }
}

async function portfolioView(parent) {
  const AQ = window.AQ;
  const P = AQ.portfolio;
  const pct = value => { const text = fmt(value); return text === '—' ? text : text + '%'; };
  const toneOf = value => ({1: 'positive', '-1': 'negative'})[P.decimalSign(value)] || 'neutral';

  const balances = AQ.panel(null, 'Paper balances', {provenance: 'PAPER', id: 'portfolio-balances'});
  const equityPanel = AQ.panel(null, 'Equity curve (USD)', {provenance: 'PAPER', id: 'portfolio-equity'});
  const drawdownPanel = AQ.panel(null, 'Drawdown (%)', {provenance: 'PAPER', id: 'portfolio-drawdown'});
  const metricsPanel = AQ.panel(null, 'Performance metrics', {provenance: 'PAPER', id: 'portfolio-metrics'});
  const journalPanel = AQ.panel(null, 'Trading journal', {provenance: 'PAPER', id: 'portfolio-journal'});
  const executionsPanel = AQ.panel(null, 'Execution history', {provenance: 'PAPER', id: 'portfolio-executions'});
  const closedPanel = AQ.panel(null, 'Closed positions', {provenance: 'PAPER', id: 'portfolio-closed'});
  const connectorsPanel = AQ.panel(null, 'External connector accounts', {id: 'portfolio-connectors'});
  const openPanel = AQ.panel(null, 'Open positions', {id: 'portfolio-open'});
  const charts = el('div', null, 'portfolio-charts');
  charts.append(equityPanel, drawdownPanel);
  const accountDetails = el('details', null, 'technical-details');
  accountDetails.append(el('summary', 'External accounts'), connectorsPanel);
  parent.append(balances, charts, openPanel, metricsPanel, journalPanel, executionsPanel, closedPanel, accountDetails);

  // Each read owns its panels' loading/error states; Retry re-invokes the stored thunk (Req 4.x).
  const withLoad = (targets, thunk, render) => {
    const run = async () => {
      for (const node of targets) AQ.panelState(node, 'loading');
      try {
        const data = await thunk();
        if (!parent.isConnected) return;
        for (const node of targets) AQ.panelState(node, 'success');
        render(data);
      } catch (err) {
        if (!parent.isConnected) return;
        for (const node of targets) AQ.panelState(node, 'error', {error: err, retry: run});
      }
    };
    return run();
  };

  const renderSummary = summary => {
    const open = Array.isArray(summary.open_positions) ? summary.open_positions : [];
    const closed = Array.isArray(summary.closed_positions) ? summary.closed_positions : [];
    const orders = Array.isArray(summary.orders) ? summary.orders : [];
    const curve = Array.isArray(summary.equity_curve) ? summary.equity_curve : [];

    // Balances (Req 13.1). Unrealized PnL is the exact sum of the open positions'
    // unrealized_pnl values; '—' when any value is missing or invalid.
    const unrealized = P.sumDecimal(open.map(p => p && p.unrealized_pnl));
    if (open.length) {
      AQ.table(openPanel.body, ['Symbol', 'Side', 'Quantity', 'Entry price', 'Current price', 'Unrealized PnL'],
        open.map(position => [fmt(position.symbol), portfolioSide(position.side), fmt(position.qty),
          AQ.money(position.entry_price), AQ.money(position.current_price), portfolioPnl(position.unrealized_pnl)]),
        {label: 'Open paper positions'});
    } else AQ.emptyState(openPanel.body, {icon: 'portfolio', message: 'No open paper positions.'});
    AQ.cards(balances.body, [
      ['Starting balance', AQ.money(summary.starting_balance), {provenance: 'PAPER'}],
      ['Cash balance', AQ.money(summary.cash_balance), {provenance: 'PAPER'}],
      ['Equity', AQ.money(summary.equity), {provenance: 'PAPER'}],
      ['Realized PnL', AQ.money(summary.realized_pnl), {provenance: 'PAPER', tone: toneOf(summary.realized_pnl)}],
      ['Unrealized PnL', AQ.money(unrealized), {provenance: 'PAPER', tone: toneOf(unrealized),
        hint: open.length + ' open position' + (open.length === 1 ? '' : 's')}],
      ['Drawdown', pct(summary.drawdown_pct), {provenance: 'PAPER'}],
    ]);


    // Equity and drawdown charts from equity_curve (Req 13.2).
    portfolioCurve(equityPanel.body, {label: 'Paper equity (USD)', ariaLabel: 'Paper equity curve in US dollars',
      color: PORTFOLIO_CURVE_COLORS.equity, valueHeader: 'Equity', display: value => AQ.money(value),
      points: curve.map(point => ({x: point && point.utc, y: point && point.equity}))});
    portfolioCurve(drawdownPanel.body, {label: 'Paper drawdown (%)', ariaLabel: 'Paper drawdown curve in percent',
      color: PORTFOLIO_CURVE_COLORS.drawdown, valueHeader: 'Drawdown', display: pct,
      points: curve.map(point => ({x: point && point.utc, y: point && point.drawdown_pct}))});

    // Performance metrics from closed positions (Req 13.3, 3.5, 3.6).
    const m = P.metrics(closed);
    AQ.cards(metricsPanel.body, [
      ['Closed trades', String(m.total), {provenance: 'PAPER'}],
      ['Wins', String(m.wins), {provenance: 'PAPER'}],
      ['Losses', String(m.losses), {provenance: 'PAPER'}],
      ['Win rate', m.labels.win_rate, {provenance: 'PAPER'}],
      ['Gross profit', AQ.money(m.gross_profit), {provenance: 'PAPER'}],
      ['Gross loss', AQ.money(m.gross_loss), {provenance: 'PAPER'}],
      ['Profit factor', m.labels.profit_factor, {provenance: 'PAPER',
        hint: m.profit_factor === null && m.total > 0 && m.labels.profit_factor === '—'
          ? 'Every closed trade broke even.' : null}],
      ['Average realized PnL per trade', m.avg_realized === null ? m.labels.avg_realized : AQ.money(m.avg_realized),
        {provenance: 'PAPER', tone: m.avg_realized === null ? 'neutral' : toneOf(m.avg_realized)}],
    ]);
    metricsPanel.body.append(el('p', 'Computed from the latest ' + closed.length + ' closed paper position'
      + (closed.length === 1 ? '' : 's') + ' returned by the paper engine (at most 50). Breakeven trades: '
      + m.breakeven + '.', 'muted'));
    if (m.unavailable) {
      metricsPanel.body.append(el('p', m.unavailable + ' closed position(s) have no valid realized PnL and are '
        + 'excluded from these metrics.', 'message error'));
    }

    // Execution history: FILLED orders with fill price, fee and notional (Req 13.5).
    const fills = orders.filter(o => o && String(o.status).toUpperCase() === 'FILLED');
    if (!fills.length) {
      AQ.emptyState(executionsPanel.body, {icon: 'history', message: 'No filled paper orders yet.'});
    } else {
      AQ.table(executionsPanel.body, ['Time', 'Symbol', 'Side', 'Quantity', 'Fill price', 'Fee', 'Notional',
        'Strategy'], fills.map(o => [AQ.formatTime(o.created_utc), fmt(o.symbol),
        portfolioSide(String(o.side || '').toUpperCase() || '—'), fmt(o.qty), AQ.money(o.price), AQ.money(o.fee),
        AQ.money(P.multiplyDecimal(o.qty, o.price)), fmt(o.strategy)]),
      {label: 'Filled paper orders with fill price, fee and notional'});
    }

    // Closed positions (Req 13.6). The exit price is the position's final price.
    if (!closed.length) {
      AQ.emptyState(closedPanel.body, {icon: 'portfolio', message: 'No closed paper positions yet.'});
    } else {
      AQ.table(closedPanel.body, ['Symbol', 'Side', 'Quantity', 'Entry price', 'Exit price', 'Realized PnL',
        'Open time', 'Close time'], closed.map(p => [fmt(p && p.symbol),
        portfolioSide(String((p && p.side) || '').toUpperCase() || '—'), fmt(p && p.qty), AQ.money(p && p.entry_price),
        AQ.money(p && p.current_price), portfolioPnl(p && p.realized_pnl), AQ.formatTime(p && p.opened_utc),
        AQ.formatTime(p && p.closed_utc)]), {label: 'Closed paper positions'});
    }
  };

  // Trading journal (Req 13.4): orders + runner decisions, newest first, filterable.
  const renderJournal = ([summary, runner]) => {
    const rows = P.journalRows(summary, runner);
    const choices = P.journalOptions(rows);
    const filters = {symbol: '', side: '', status: '', source: ''};
    const controls = el('div', null, 'control-group');
    const count = el('p', null, 'muted');
    count.setAttribute('role', 'status');
    count.setAttribute('aria-live', 'polite');
    const tableHost = el('div');
    for (const key of P.JOURNAL_FILTERS) {
      const wrap = el('div', null, 'field');
      const select = AQ.el('select', {attrs: {id: 'portfolio-journal-' + key}});
      select.append(AQ.el('option', {text: 'All', attrs: {value: ''}}));
      for (const value of choices[key]) select.append(AQ.el('option', {text: value, attrs: {value}}));
      select.addEventListener('change', () => { filters[key] = select.value; draw(); });
      wrap.append(AQ.el('label', {text: PORTFOLIO_FILTER_LABELS[key], attrs: {for: select.id}}), select);
      controls.append(wrap);
    }
    // CSV export of exactly the displayed rows and values (Req 13.7).
    const exportReason = el('p', null, 'field-help');
    exportReason.id = 'portfolio-journal-export-reason';
    const exportButton = AQ.button('Export journal CSV', () => {
      const shown = P.displayedJournal();
      if (!shown.rows.length) return;
      portfolioDownload(portfolioCsvName(), P.toCsv(shown.columns, shown.rows), 'text/csv;charset=utf-8');
      AQ.toast('Exported ' + shown.rows.length + ' journal ' + (shown.rows.length === 1 ? 'row' : 'rows')
        + ' as CSV.');
    }, {variant: 'secondary', icon: 'download'});
    exportButton.id = 'portfolio-journal-export';
    exportButton.setAttribute('aria-describedby', exportReason.id);
    const exportWrap = el('div', null, 'field');
    exportWrap.append(exportButton, exportReason);
    controls.append(exportWrap);
    journalPanel.body.append(controls, count, tableHost,
      el('p', 'Latest 50 paper orders and up to 100 runner decisions held in memory by the running terminal.',
        'field-help'));

    function draw() {
      const shown = P.filterJournal(rows, filters);
      const cells = shown.map(row => P.journalCells(row));
      P.setDisplayedJournal(cells);
      count.textContent = 'Showing ' + shown.length + ' of ' + rows.length + ' journal entries.';
      exportButton.disabled = !cells.length;
      exportReason.textContent = cells.length
        ? 'Exports the ' + cells.length + (cells.length === 1 ? ' row' : ' rows') + ' shown, exactly as displayed.'
        : 'Nothing to export: no journal rows are shown.';
      tableHost.replaceChildren();
      if (!rows.length) {
        AQ.emptyState(tableHost, {icon: 'history', message: 'No paper orders or runner decisions yet.'});
        return;
      }
      if (!shown.length) {
        AQ.emptyState(tableHost, {icon: 'search', message: 'No journal entries match the selected filters.'});
        return;
      }
      // Side and status cells carry exactly the displayed text inside a styled element.
      AQ.table(tableHost, P.JOURNAL_COLUMNS, cells.map(c => c.map((value, index) => {
        if (index === 3) return portfolioSide(value);
        if (index === 4) return AQ.badge(value, PORTFOLIO_STATUS_TONES[value] || 'neutral');
        return value;
      })), {label: 'Trading journal, newest first'});
    }
    draw();
  };

  // External connector account summaries, only for connectors reporting connected: true (Req 13.8).
  const renderConnectors = data => {
    const list = data && Array.isArray(data.connectors) ? data.connectors : [];
    const connected = list.filter(c => c && typeof c === 'object' && c.kind !== 'paper' && c.connected === true);
    if (!connected.length) {
      AQ.emptyState(connectorsPanel.body, {icon: 'connections',
        message: 'No external connector is connected. Account summaries appear here only for connected connectors.',
        action: ['Open Connections', () => go('connections')]});
      return;
    }
    connectorsPanel.body.append(el('p', 'Live execution is disabled for every connector.', 'field-help'));
    for (const c of connected) {
      const block = AQ.el('section', {className: 'connector-account', attrs: {'data-connector': String(c.connector_id || '')}});
      const heading = el('h3', fmt(c.name));
      heading.append(document.createTextNode(' '), AQ.provenanceBadge(AQ.provenance({mode: c.mode, source: c.name})));
      block.append(heading, el('p', 'Mode: ' + fmt(c.mode) + ' · ' + fmt(c.status_text), 'muted'));
      const summary = c.account_summary && typeof c.account_summary === 'object' ? c.account_summary : {};
      const entries = Object.entries(summary);
      if (!entries.length) block.append(el('p', 'No account summary reported. Unavailable.', 'muted'));
      else {
        AQ.table(block, ['Field', 'Value'], entries.map(([key, value]) => [key.replace(/_/g, ' '),
          value !== null && typeof value === 'object' ? JSON.stringify(value) : fmt(value)]),
        {label: fmt(c.name) + ' account summary'});
      }
      connectorsPanel.body.append(block);
    }
  };

  await Promise.all([
    withLoad([balances, equityPanel, drawdownPanel, metricsPanel, executionsPanel, closedPanel, openPanel],
      () => AQ.api('/api/trading/summary'), renderSummary),
    withLoad([journalPanel], () => Promise.all([AQ.api('/api/trading/summary'),
      AQ.api('/api/trading/autonomous/status')]), renderJournal),
    withLoad([connectorsPanel], () => AQ.api('/api/trading/connectors'), renderConnectors),
  ]);
}

const views = {
  risk: renderRiskSection,
  diagnostics: renderDiagnosticsSection,
  async trading(parent) {
    const view = window.AQTradingView;
    if (view && typeof view.render === 'function') return view.render(parent);
    return assemblingView('The Trading Workstation')(parent);
  },
  // Intelligence Hub (Requirement 12). Six independent panels: Council roles,
  // token consumption, configured provider limits, research memory/experiments,
  // a combined decision history, and the matched-origin forecast comparison.
  // Every panel owns its own loading/empty/error state so a slow or failing read
  // never blocks the others and never fabricates a value (Req 4.x). Research
  // evidence and forecasts are synthetic; usage reflects real gateway accounting.
  async intelligence(parent) {
    const AQ = window.AQ;
    const ROLE_COUNT = 7;

    const councilPanel = AQ.panel(null, 'Research Council', {provenance: 'SYNTHETIC'});
    const usagePanel = AQ.panel(null, 'AI token consumption');
    const limitsPanel = AQ.panel(null, 'Configured provider limits');
    const experimentsPanel = AQ.panel(null, 'Research memory and experiments', {provenance: 'SYNTHETIC'});
    const decisionsPanel = AQ.panel(null, 'Decision history');
    const forecastPanel = AQ.panel(null, 'Matched-origin forecast comparison', {provenance: 'SYNTHETIC'});
    const summary = el('div', null, 'intelligence-summary');
    summary.append(councilPanel, decisionsPanel, forecastPanel, experimentsPanel);
    const diagnostics = el('details', null, 'technical-details');
    diagnostics.append(el('summary', 'Gateway usage and limits'), usagePanel, limitsPanel);
    parent.append(summary, diagnostics);

    // A stored read thunk drives the Retry button in the error state (Req 4.3).
    const withLoad = (targets, thunk, render) => {
      const run = async () => {
        for (const node of targets) AQ.panelState(node, 'loading');
        try {
          const data = await thunk();
          if (!parent.isConnected) return;
          for (const node of targets) AQ.panelState(node, 'success');
          render(data);
        } catch (err) {
          if (!parent.isConnected) return;
          for (const node of targets) AQ.panelState(node, 'error', {error: err, retry: run});
        }
      };
      return run();
    };

    // An execution mode decides its badge (Req 12.9). Deterministic (including
    // deterministic-fallback) and mock results are labelled as such; an external AI
    // result is labelled with its returned execution mode and model. Modes come from
    // the gateway (external-ai, mock-ai, deterministic-fallback, cached, failed) and
    // the runner (deterministic, external-ai, external-mock, ai-unavailable).
    const modeBadge = (mode, model) => {
      const value = String(mode == null ? '' : mode).toLowerCase();
      if (value.startsWith('deterministic')) return AQ.badge('Deterministic', 'info');
      if (value.includes('mock')) return AQ.badge('Mock', 'warning');
      if (value === 'failed') return AQ.badge('Failed', 'danger');
      if (value === 'cached') return AQ.badge('Cached result', 'neutral');
      if (value === '' || value === 'unavailable' || value === 'ai-unavailable') {
        return AQ.badge('Unavailable', 'neutral');
      }
      return AQ.badge('External AI · ' + String(mode) + ' · model ' + (model ? String(model) : 'Unavailable'), 'accent');
    };
    const timeOf = value => { const t = Date.parse(value || ''); return Number.isFinite(t) ? t : -Infinity; };
    const executionStatus = record => {
      const execution = record && record.execution;
      if (!execution || !execution.status) return null;
      return execution.status + (execution.reason ? ' · ' + (errors[execution.reason] || execution.reason) : '');
    };

    // Completed orchestrator sessions feed both research memory (reflection
    // episodes) and decision history (proposals). One shared read lists jobs and
    // loads at most the three newest completed session traces; a single trace that
    // fails verification is counted, never rendered as data.
    let sessionRead = null;
    const sessionTraces = () => {
      if (!sessionRead) {
        sessionRead = (async () => {
          const jobs = await api('/jobs');
          const sessions = (jobs || []).filter(job => job.spec && job.spec.kind === 'orchestrator');
          const completed = sessions.filter(job => job.state === 'completed').slice(0, 3);
          const settled = await Promise.allSettled(completed.map(job => api('/orchestrator/' + job.id)));
          const traces = [];
          let failed = 0;
          settled.forEach((outcome, index) => {
            if (outcome.status === 'fulfilled' && outcome.value && Array.isArray(outcome.value.trace)) {
              traces.push({job: completed[index], trace: outcome.value.trace});
            } else failed += 1;
          });
          return {sessions, traces, failed};
        })();
        sessionRead.catch(() => { sessionRead = null; });
      }
      return sessionRead;
    };
    const observationCell = opinion => {
      const detail = el('details', null, 'summary');
      detail.append(el('summary', opinion.error ? 'View error' : 'View observation'),
        el('p', opinion.summary || opinion.error || '—'));
      return detail;
    };

    const councilConclusion = (role, opinion) => {
      const summary = String(opinion.summary);
      if (!String(opinion.mode).startsWith('deterministic')) return summary.split(/(?<=[.!?])\s/)[0];
      if (role === 'ChallengerProposer') {
        const match = /^Strategy (\S+) proposed from dev observation /.exec(summary);
        return match ? `Strategy ${match[1]} proposed for evaluation.` : null;
      }
      if (role === 'Evaluator') {
        const match = /returned status=([a-z_-]+)/.exec(summary);
        return match ? `Evaluation status: ${match[1].replace(/[-_]/g, ' ')}.` : null;
      }
      const match = /^Rejections=(\d+), limits_mutable=(True|False)/.exec(summary);
      if (!match) return null;
      const count = Number(match[1]);
      const limits = match[2] === 'False' ? 'Risk limits remained fixed.' : 'Risk limits were adjustable.';
      return `${count} risk ${count === 1 ? 'rejection' : 'rejections'}. ${limits}`;
    };

    // Council roles (Req 12.2): the latest verified run's role opinions, or an
    // empty state that links to the AI Research Council page.
    withLoad([councilPanel], () => api('/evidence/council'), payload => {
      const runs = (payload && payload.data) || [];
      if (!runs.length) {
        AQ.emptyState(councilPanel.body, {icon: 'council',
          message: 'No verified Council runs yet. Run a research cycle to record the role opinions.',
          action: ['Open AI Research Council', () => go('council')]});
        return;
      }
      const latest = [...runs].sort((a, b) =>
        String(b.created_utc || '').localeCompare(String(a.created_utc || '')))[0];
      const opinions = latest.opinions || [];
      const highlights = el('div', null, 'research-highlights');
      for (const role of ['ChallengerProposer', 'Evaluator', 'RiskReviewer']) {
        const finding = opinions.find(opinion => opinion.role === role && opinion.summary);
        const conclusion = finding && councilConclusion(role, finding);
        if (!conclusion) continue;
        const label = {ChallengerProposer: 'Proposal', Evaluator: 'Evaluation', RiskReviewer: 'Risk review'}[role];
        const row = el('div');
        row.append(el('h3', label), el('p', conclusion));
        highlights.append(row);
      }
      if (highlights.childElementCount) councilPanel.body.append(highlights);
      const details = el('details', null, 'technical-details');
      details.append(el('summary', 'Council evidence · ' + opinions.length + ' of ' + ROLE_COUNT + ' roles'),
        el('p', 'Run ' + short(latest.id) + ' · ' + fmt(latest.created_utc) + ' · experiment ' +
          short(latest.experiment_id), 'muted'));
      councilPanel.body.append(details);
      AQ.table(details, ['Role', 'Mode', 'Model', 'Tokens', 'Observation'],
        opinions.map(o => [o.role, modeBadge(o.mode, o.model), fmt(o.model), o.tokens == null ? null : o.tokens,
          observationCell(o)]), {label: 'Latest Council role opinions'});
    });

    // Token consumption (Req 12.5): per-provider usage from the read-only ledger.
    withLoad([usagePanel], () => api('/providers/usage'), payload => {
      const rows = (payload && payload.providers) || [];
      if (!rows.length) {
        AQ.emptyState(usagePanel.body, {icon: 'providers',
          message: 'No AI usage recorded yet. Token consumption appears after AI research runs.'});
        return;
      }
      AQ.table(usagePanel.body, ['Provider', 'Requests', 'Reserved tokens', 'Charged tokens',
        'Reasoning tokens', 'Charged (nano-USD)'],
        rows.map(r => [fmt(r.provider), r.requests, r.reserved_tokens, r.charged_tokens,
          r.reasoning_tokens, r.charged_nano_usd]), {label: 'Per-provider token consumption'});
    });

    // Configured limits (Req 12.5): session mode, terminal inference posture, and
    // each profile's request/token/spend ceilings.
    withLoad([limitsPanel], () => api('/providers'), payload => {
      const data = (payload && payload.data) || {};
      const inference = data.terminal_inference;
      limitsPanel.body.append(el('p', 'Gateway mode: ' + fmt(data.mode) + ' · terminal inference: ' +
        fmt(inference) + (inference === 'offline-only' ? ' (offline only · no external AI calls)' :
          inference === 'configured-external' ? ' (external gateway configured)' : ''), 'muted'));
      const profiles = data.profiles || [];
      const session = data.session_limits;
      if (!profiles.length && !session) {
        AQ.emptyState(limitsPanel.body, {icon: 'providers', message: 'No provider profiles are configured.'});
        return;
      }
      // The session row is the gateway-wide ceiling; each profile row is that
      // provider's own request/token/spend ceiling.
      const rows = session ? [[el('strong', 'Session (all providers)'), session.requests, session.tokens,
        session.spend_nano_usd, null]] : [];
      for (const p of profiles) {
        rows.push([p.id, p.limits ? p.limits.requests : null, p.limits ? p.limits.tokens : null,
          p.limits ? p.limits.spend_nano_usd : null,
          AQ.badge(p.credential_configured ? 'Configured' : 'Unavailable',
            p.credential_configured ? 'positive' : 'neutral')]);
      }
      AQ.table(limitsPanel.body, ['Profile', 'Max requests', 'Max tokens', 'Max spend (nano-USD)', 'Credential'],
        rows, {label: 'Configured provider limits'});
    });

    // Research memory and experiments (Req 12.6): verified experiment records, with
    // a link to the Research Orchestrator where memory episodes are recorded.
    withLoad([experimentsPanel], () => Promise.all([api('/evidence/experiments'), sessionTraces()]),
      ([payload, sessions]) => {
        const records = (payload && payload.data) || [];
        const episodes = sessions.traces.flatMap(({job, trace}) => trace
          .filter(row => row.stage === 'reflection' && row.status === 'completed' && row.output)
          .map(row => ({job, row})));
        episodes.sort((a, b) => timeOf(b.row.ended) - timeOf(a.row.ended));
        if (!records.length && !episodes.length) {
          AQ.emptyState(experimentsPanel.body, {icon: 'history',
            message: 'No verified experiment records yet. Completed orchestrator sessions record memory episodes and experiments.',
            action: ['Open Research Orchestrator', () => go('orchestrator')]});
        }
        if (episodes.length) {
          AQ.table(experimentsPanel.body, ['Recorded', 'Session', 'Cycle', 'Episode', 'Graph links', 'Museum of Failures'],
            episodes.map(({job, row}) => [AQ.formatTime(row.ended), short(job.id), row.cycle,
              short(row.output.episode_id), row.output.graph_links, row.output.failure ? 'Recorded' : null]),
            {label: 'Research memory episodes from completed orchestrator sessions'});
        }
        if (records.length) {
          AQ.table(experimentsPanel.body, ['Run', 'Created UTC', 'Development observation', 'Strategy', 'Status',
            'Structures', 'Resolved forecasts'],
            records.map(r => [short(r.id), fmt(r.created_utc), short(r.observation_id), fmt(r.strategy),
              fmt(r.status), r.structures, r.resolved_forecasts]), {label: 'Verified research experiment records'});
        }
        if (sessions.failed) {
          experimentsPanel.body.append(el('p', sessions.failed + ' completed session trace(s) failed verification ' +
            'and are not shown.', 'muted'));
        }
      });

    // Decision history (Req 12.7): autonomous runner decisions, the latest AI
    // trading step, and the latest orchestrator session, merged newest-first.
    withLoad([decisionsPanel], () => Promise.all([
      AQ.api('/api/trading/autonomous/status'), AQ.api('/api/trading/ai-status'), sessionTraces(),
    ]), ([runner, ai, sessions]) => {
      // connected: false -> disconnected state with the reported reason and a link (Req 4.4).
      const reason = AQ.gatewayReason(ai);
      if (reason) {
        const link = el('a', 'AI gateway offline', 'inline-link');
        link.href = '#connections';
        link.title = reason;
        decisionsPanel.body.append(link);
      }
      const rows = [];
      const runnerKeys = new Set();
      for (const record of (runner.history || [])) {
        runnerKeys.add(String(record.utc) + '|' + String(record.symbol));
        rows.push({time: record.utc, source: 'Runner',
          decision: fmt(record.decision) + ' · ' + fmt(record.symbol),
          mode: modeBadge(record.decision_source, record.model), status: executionStatus(record)});
      }
      // The persisted latest AI trading step survives restarts; skip it only when
      // the in-memory runner history already lists the same step.
      const step = ai && ai.last_ai_step;
      if (step && !runnerKeys.has(String(step.utc) + '|' + String(step.symbol))) {
        rows.push({time: step.utc, source: 'AI trading step',
          decision: fmt(step.decision) + ' · ' + fmt(step.symbol),
          mode: modeBadge(step.decision_source, step.model), status: executionStatus(step)});
      }
      // Orchestrator proposals from verified completed session traces, each with
      // its cycle's validation status.
      const proposed = new Set();
      for (const {job, trace} of sessions.traces) {
        for (const row of trace) {
          if (row.stage !== 'proposal' || row.status !== 'completed' || !row.output) continue;
          proposed.add(job.id);
          const parameters = row.output.parameters || {};
          const validation = trace.find(v => v.cycle === row.cycle && v.stage === 'validation');
          rows.push({time: row.ended, source: 'Orchestrator proposal',
            decision: 'Session ' + short(job.id) + ' · cycle ' + fmt(row.cycle) + ' · lookback ' +
              fmt(parameters.lookback) + ' · dip ' + fmt(parameters.dip_cents) + ' cents',
            mode: modeBadge(row.output.proposal_source || 'deterministic', row.output.selection_provenance &&
              row.output.selection_provenance.model),
            status: validation ? 'Validation ' + validation.status : null});
        }
      }
      // Sessions without a verified proposal still appear with their job state.
      for (const job of sessions.sessions.slice(0, 3)) {
        if (proposed.has(job.id)) continue;
        rows.push({time: job.created, source: 'Orchestrator session', decision: 'Session ' + short(job.id),
          mode: modeBadge(job.spec.session && job.spec.session.mode),
          status: job.state + (job.error ? ' · ' + (errors[job.error] || job.error) : '')});
      }
      if (!rows.length) {
        AQ.emptyState(decisionsPanel.body, {icon: 'orchestrator',
          message: 'No decisions yet. Runner steps, AI trading steps and research sessions appear here.'});
        return;
      }
      rows.sort((a, b) => timeOf(b.time) - timeOf(a.time));
      const recent = el('ul', null, 'recent-decisions');
      for (const row of rows.slice(0, 3)) {
        const item = el('li');
        item.append(el('strong', row.decision), el('span', [row.source, row.status].filter(Boolean).join(' · '), 'muted'));
        recent.append(item);
      }
      const history = el('details', null, 'technical-details');
      history.append(el('summary', 'Full decision history'));
      decisionsPanel.body.append(recent, history);
      AQ.table(history, ['Time', 'Source', 'Decision', 'Mode', 'Validation / execution'],
        rows.map(r => [AQ.formatTime(r.time), AQ.badge(r.source, 'info'), r.decision, r.mode, fmt(r.status)]),
        {label: 'Combined decision history, newest first'});
    });

    // Matched-origin forecast comparison (Req 12.8). A 409 integrity error or an
    // absent benchmark surfaces as an error/empty state rather than a fabricated row.
    withLoad([forecastPanel], () => api('/forecasts/aligned-comparison'), aligned => {
      if (!aligned || !(aligned.models || []).length) {
        AQ.emptyState(forecastPanel.body, {icon: 'forecast',
          message: 'No matched-origin forecast comparison is available yet.'});
        return;
      }
      forecastPanel.body.append(el('p', SYNTHETIC_RESULT_CAPTION, 'synthetic-caption'),
        el('p', 'Matched-origin development · ' + fmt(aligned.matched_origins) + ' origins · ' +
          fmt(aligned.horizon_minutes) + ' minute horizon.', 'muted'));
      // Built-in statistical baselines are deterministic; any other available model
      // is a verified stored local model output (no request is made by this read).
      const DETERMINISTIC_BASELINES = new Set(['last-close', 'moving-average']);
      const executionBadge = m => {
        if (m.status !== 'available') return AQ.badge('Unavailable', 'neutral');
        if (DETERMINISTIC_BASELINES.has(m.model)) return AQ.badge('Deterministic', 'info');
        return AQ.badge('Stored local model' + (m.revision ? ' · revision ' + short(String(m.revision)) : ''), 'accent');
      };
      AQ.table(forecastPanel.body, ['Model', 'Execution', 'Status', 'MAE', 'RMSE', 'Direction', 'Coverage',
        'Interval coverage'],
        aligned.models.map(m => [fmt(m.model), executionBadge(m), fmt(m.status), m.scores ? m.scores.mae : null,
          m.scores ? m.scores.rmse : null, m.scores ? m.scores.direction_accuracy : null,
          m.coverage, m.interval_coverage]), {label: 'Matched-origin forecast model comparison'});
    });
  },
  portfolio: portfolioView,
  connections: connectionsView,
  settings: settingsView,
  async overview(parent) {
    const AQ = window.AQ;
    const [health, jobs, sec] = await Promise.all([api('/health'), api('/jobs'), api('/security')]);

    // --- Operational overview (new). Each async panel owns its loading/empty/
    // error state so a trading-backend hiccup never fabricates a value and never
    // breaks the research dashboard below. Trading routes live at /api/trading/*,
    // so they are read through AQ.api(), which passes /api/-prefixed paths as-is.
    const account = AQ.panel(null, 'Paper account', {provenance: 'PAPER'});
    const equityPanel = AQ.panel(null, 'Paper equity (USD)', {provenance: 'PAPER'});
    const market = AQ.panel(null, 'Market watch');
    const activity = AQ.panel(null, 'Activity and status');
    const orders = AQ.panel(null, 'Recent paper orders', {provenance: 'PAPER'});
    parent.append(account, equityPanel, market);

    const numberOf = value => { const n = Number(value); return Number.isFinite(n) ? n : 0; };
    const pnlTone = value => { const n = numberOf(value); return n > 0 ? 'positive' : n < 0 ? 'negative' : 'neutral'; };
    const statusTone = status => ({FILLED: 'positive', PENDING_APPROVAL: 'warning', REJECTED: 'danger',
      CANCELLED: 'neutral'}[String(status)] || 'info');

    const withLoad = (targets, thunk, render) => {
      const run = async () => {
        for (const node of targets) AQ.panelState(node, 'loading');
        try {
          const data = await thunk();
          if (!parent.isConnected) return;
          for (const node of targets) AQ.panelState(node, 'success');
          render(data);
        } catch (err) {
          if (!parent.isConnected) return;
          for (const node of targets) AQ.panelState(node, 'error', {error: err, retry: run});
        }
      };
      return run();
    };

    const renderSummary = summary => {
      // Exact decimal sum; null ('—') when any open position lacks a valid value (Req 3.3).
      const unrealized = AQ.portfolio.sumDecimal((summary.open_positions || [])
        .map(position => position && position.unrealized_pnl));
      AQ.cards(account.body, [
        ['Equity', AQ.money(summary.equity), {provenance: 'PAPER'}],
        ['Cash balance', AQ.money(summary.cash_balance), {provenance: 'PAPER'}],
        ['Realized PnL', AQ.money(summary.realized_pnl), {provenance: 'PAPER', tone: pnlTone(summary.realized_pnl)}],
        ['Unrealized PnL', AQ.money(unrealized), {provenance: 'PAPER', tone: pnlTone(unrealized)}],
        ['Drawdown', summary.drawdown_pct == null ? '—' : fmt(summary.drawdown_pct) + '%', {provenance: 'PAPER'}],
        ['Operating mode', summary.operating_mode, {provenance: 'PAPER'}],
      ]);

      const curve = summary.equity_curve || [];
      if (curve.length < 2) {
        AQ.emptyState(equityPanel.body, {icon: 'forecast',
          message: 'Not enough equity points yet. Paper activity builds the curve.'});
      } else {
        const latest = curve[curve.length - 1];
        const latestText = 'Latest paper equity ' + AQ.money(latest.equity) + ' at ' + AQ.formatTime(latest.utc) + '.';
        // The chart helper links the latest-value summary to the chart (Requirement 18.8);
        // without the bundle it shows a notice, so the summary is appended here instead.
        const area = chart(equityPanel.body, [{label: 'Paper equity (USD)', color: '#6ce2ca',
          points: curve.map(point => ({x: point.utc, y: point.equity}))}], null,
          {name: 'Paper equity curve in US dollars', summary: latestText});
        if (!area) equityPanel.body.append(el('p', latestText, 'muted'));
      }

      const rows = (summary.orders || []).slice(0, 5);
      if (!rows.length) {
        AQ.emptyState(orders.body, {icon: 'portfolio', message: 'No paper orders yet.'});
      } else {
        AQ.table(orders.body, ['Time', 'Symbol', 'Side', 'Quantity', 'Price', 'Status'], rows.map(order => [
          AQ.formatTime(order.created_utc), order.symbol,
          el('span', order.side, order.side === 'BUY' ? 'side-buy' : 'side-sell'),
          order.qty, AQ.money(order.price), AQ.badge(order.status, statusTone(order.status)),
        ]), {label: 'Five most recent paper orders'});
      }
    };

    const renderMarket = data => {
      const instruments = data.instruments || [];
      if (!instruments.length) {
        AQ.emptyState(market.body, {message: 'No watchlist instruments are configured.'});
        return;
      }
      AQ.table(market.body, ['Instrument', 'Price', 'Source', 'Observed (UTC)'], instruments.map(entry => {
        if (entry.status !== 'ok') {
          return [entry.symbol, '—', AQ.provenanceBadge('UNAVAILABLE'), AQ.errorMessage(entry.error).message];
        }
        return [entry.symbol, AQ.money(entry.price), AQ.provenanceBadge(AQ.provenance(entry)),
          AQ.formatTime(entry.timestamp_utc)];
      }), {label: 'Market overview quotes'});
    };

    const renderActivity = ([runner, ai]) => {
      const session = jobs.find(job => job.spec.kind === 'orchestrator');
      const decision = runner.last_decision;
      AQ.cards(activity.body, [
        ['Autonomous runner', runner.state, {hint: 'Synthetic feed · ' + fmt(runner.symbol) + ' · ' + fmt(runner.strategy)}],
        ['Latest runner decision', decision ? fmt(decision.decision) : 'No decisions yet',
          {hint: decision ? fmt(decision.reason) : 'Runner idle'}],
        ['AI gateway', ai.connected ? 'Connected · ' + fmt(ai.combo) : 'Disconnected',
          {hint: ai.attempt_available ? 'AI decision step available' : 'Deterministic S2 only'}],
        ['Latest research session', session ? session.state : 'No sessions yet',
          {hint: session ? 'Session ' + short(session.id) : 'Run a research preview below'}],
      ]);
      // connected: false -> disconnected state with the reported reason and a link (Req 4.4).
      const reason = AQ.gatewayReason(ai);
      if (reason) {
        const note = el('div', null, 'gateway-disconnected');
        activity.body.append(note);
        AQ.panelState(note, 'disconnected', {message: 'AI gateway not connected. ' + reason});
      }
    };

    // Kick the operational loads off concurrently; none is awaited so the
    // research dashboard renders immediately and a slow quote never blocks it.
    withLoad([account, equityPanel, orders], () => AQ.api('/api/trading/summary'), renderSummary);
    withLoad([market], () => AQ.api('/api/trading/watchlist'), renderMarket);
    withLoad([activity], () => Promise.all([
      AQ.api('/api/trading/autonomous/status'), AQ.api('/api/trading/ai-status'),
    ]), renderActivity);

    // --- Existing research dashboard (preserved verbatim): research stat cards,
    // one-click preview, Observed market data, Recent jobs and admission gates.
    const stats = el('div');
    const recent = el('div');
    parent.append(stats);
    function displayJobs(rows) {
      stats.replaceChildren();
      cards(stats, [['Application', health.status], ['Research engines', health.engines.nautilus ? '2 available' : '1 available'],
        ['Completed jobs', rows.filter(j => j.state === 'completed').length],
        ['Historical access', sec.data.historical_execution ? 'Enabled' : 'Closed']]);
      recent.replaceChildren();
      jobTable(panel(recent, 'Recent jobs'), rows.slice(0, 6));
    }
    displayJobs(jobs);
    await researchOverview(parent, jobs, sec.data, async () => {
      const latest = await api('/jobs');
      if (parent.isConnected) displayJobs(latest);
    });
    if (!parent.isConnected) return;
    parent.append(activity, orders);
    const readiness = panel(parent, 'System readiness');
    table(readiness, ['Dependency', 'Installed version'], Object.entries(health.dependencies));
    parent.append(recent);
    const gate = panel(parent, 'Historical admission');
    table(gate, ['Gate', 'State'], sec.data.gates.map(g => [g.gate, stateLabel(g.status)]));
  },
  async workspace(parent) {
    const datasets = (await api('/datasets')).data;
    const provenance = panel(parent, 'Verified dataset');
    table(provenance, ['Dataset', 'Rows', 'Visible partition', 'SHA-256'],
      datasets.map(d => [d.symbol + ' · ' + d.scope, d.rows, d.visible_partition, el('code', d.sha256, 'mono')]));
    notice(provenance, 'The terminal displays synthetic development results. Holdout remains separate.');
    jobForm(parent, 'backtest');
  },
  async backtesting(parent) {
    jobForm(parent, 'backtest');
    const results = await evidence('simulations', parent, selectedJob);
    if (!results?.length) { if (results) notice(parent, 'No verified development simulations yet.'); return; }
    const AQ = window.AQ;
    // Provenance comes only from the verified record's execution mode (Requirement 14.3).
    const simulationLabel = r => AQ.provenance({source: r.execution_mode});
    const labels = new Set(results.map(simulationLabel));
    const label = labels.size === 1 ? [...labels][0] : 'UNAVAILABLE';
    const compare = researchPanel(parent, 'Development strategy comparison', label, labels.has('SYNTHETIC'));
    const finite = key => results.filter(r => r.metrics[key] != null && Number.isFinite(Number(r.metrics[key])));
    const best = finite('net_pnl_usd').reduce((a, r) =>
      a && Number(a.metrics.net_pnl_usd) >= Number(r.metrics.net_pnl_usd) ? a : r, null);
    const calm = finite('drawdown_usd').reduce((a, r) =>
      a && Math.abs(Number(a.metrics.drawdown_usd)) <= Math.abs(Number(r.metrics.drawdown_usd)) ? a : r, null);
    AQ.cards(compare.body, [
      ['Verified simulations', results.length],
      ['Strategies compared', new Set(results.map(r => r.strategy)).size],
      ['Best net PnL', best ? AQ.money(best.metrics.net_pnl_usd) : null,
        {hint: best ? best.strategy + ' · ' + best.split : 'Unavailable'}],
      ['Smallest drawdown', calm ? AQ.money(calm.metrics.drawdown_usd) : null,
        {hint: calm ? calm.strategy + ' · ' + calm.split : 'Unavailable'}],
    ]);
    // Benchmark comparison of every verified simulation (Requirement 14.4).
    AQ.table(compare.body, ['Simulation', 'Strategy', 'Split', 'Engine', 'Provenance', 'Net PnL (USD)',
      'Drawdown (USD)', 'Closed trades', 'Denials'],
    results.map(r => [short(r.id), r.strategy, r.split, r.engine, AQ.provenanceBadge(simulationLabel(r)),
      r.metrics.net_pnl_usd, r.metrics.drawdown_usd, r.metrics.closed_trades, r.metrics.rejections]),
    {caption: 'Benchmark comparison', label: 'Benchmark comparison of verified simulations'});
    const view = researchPanel(parent, 'Equity and drawdown', label, labels.has('SYNTHETIC')).body;
    const picker = options('Simulation', results.map(r => [r.id, r.strategy + ' · ' + r.split + ' · ' + short(r.id)]));
    view.append(picker.wrapper);
    const detail = el('div');
    view.append(detail);
    let localChart = [];
    function draw() {
      for (const handle of localChart) { handle.remove(); chartHandles = chartHandles.filter(h => h !== handle); }
      detail.replaceChildren();
      const before = chartHandles.length;
      const r = results.find(row => row.id === picker.select.value);
      chart(detail, [{label: 'Equity', color: '#6ce2ca', points: r.equity.map(p => ({x: p.utc,y: p.equity}))},
        {label: 'Drawdown', color: '#6c9cff', points: r.equity.map(p => ({x: p.utc,y: p.drawdown}))}]);
      localChart = chartHandles.slice(before);
      AQ.table(detail, ['Fill UTC', 'Side', 'Price'], r.fills.map(f => [f.utc, f.side, f.price]),
        {label: 'Simulated fills'});
      if (!r.fills.length) detail.append(el('p', 'No fills in this development run.', 'muted'));
      if (r.denials.length) {
        AQ.table(detail, ['Denied UTC', 'Reason'], r.denials.map(d => [d.utc, d.reason]), {label: 'Risk denials'});
      }
    }
    picker.select.addEventListener('change', draw);
    draw();
  },
  async council(parent) {
    jobForm(parent, 'council');
    const data = await evidence('council', parent, selectedJob);
    if (!data?.length) { if (data) notice(parent, 'No verified council runs for synthetic development yet.'); return; }
    for (const run of data) {
      // Council evidence is recorded only for synthetic development observations.
      const view = panel(parent, 'Council run ' + short(run.id), 'SYNTHETIC');
      view.append(el('p', run.created_utc + ' · experiment ' + short(run.experiment_id), 'muted'));
      table(view, ['Role', 'Mode', 'Latency ms', 'Tokens', 'Model', 'Observation / status'],
        run.opinions.map(o => [o.role, o.mode, o.latency_ms, o.tokens, o.model,
          el('span', o.summary || o.error || '—', 'summary')]));
    }
  },
  async forecasting(parent) {
    jobForm(parent, 'forecast');
    const aligned = await withNotice(parent, () => api('/forecasts/aligned-comparison'), true);
    if (!parent.isConnected) return;
    if (aligned) {
      // Forecast benchmarks run on the synthetic aligned development fixture (documented scope).
      const view = panel(parent, 'Matched-origin CPU forecast comparison', 'SYNTHETIC', true);
      notice(view, `Synthetic aligned development · ${aligned.matched_origins} origins · ${aligned.horizon_minutes} minute horizon`);
      table(view, ['Model', 'Status', 'MAE', 'RMSE', 'Direction', 'Forecast coverage', 'Interval coverage', 'Mean latency (ms)'],
        aligned.models.map(m => [m.model, m.status, m.scores?.mae, m.scores?.rmse,
          m.scores?.direction_accuracy, m.coverage, m.interval_coverage, m.mean_latency_ms]));
      const available = aligned.models.filter(m => m.rows.length);
      const target = available[0]?.rows || [];
      chart(view, [{label: 'Actual', color: '#d6e4f5', points: target.map(r => ({x: r.resolved_at, y: r.actual}))},
        ...available.map((m, i) => ({label: m.model, color: ['#55d4c4', '#f5b971', '#a5a9ff'][i],
          points: m.rows.map(r => ({x: r.resolved_at, y: r.prediction}))}))]);
    }
    const data = await evidence('forecasts', parent, selectedJob);
    if (!data?.length) { if (data) notice(parent, 'No verified forecast benchmark yet.'); return; }
    for (const record of data.slice(0, 5)) {
      const view = panel(parent, 'Benchmark ' + short(record.id), 'SYNTHETIC', true);
      view.append(el('p', `${record.matched}/${record.eligible} matched origins · ${record.horizon}m · ${record.statistic}`, 'muted'));
      table(view, ['Model', 'Mode', 'Matched', 'MAE', 'RMSE', 'Direction', 'Interval coverage', 'Latency ms'],
        record.models.map(m => [m.model, m.unavailable ? 'Unavailable' : m.mode, m.matched,
          m.metrics.mae,m.metrics.rmse,m.metrics.direction_accuracy,m.coverage,m.latency_ms]));
      const factorRows = record.models.flatMap(model => Object.entries(model.factor_diagnostics || {})
        .map(([scenario, value]) => [model.model, scenario, value]));
      if (factorRows.length) {
        const diagnostics = el('details');
        diagnostics.append(el('summary', 'Rank correlation by scenario'));
        table(diagnostics, ['Model', 'Scenario', 'Rank correlation'], factorRows);
        view.append(diagnostics);
      }
      const grouped = new Map();
      for (const point of record.points) {
        const key = point.model + ' · ' + point.scenario;
        if (!grouped.has(key)) grouped.set(key, []);
        grouped.get(key).push(point);
      }
      const selector = options('Forecast series', [...grouped.keys()].map(k => [k, k]));
      view.append(selector.wrapper);
      const target = el('div');
      view.append(target);
      let localChart = [];
      function draw() {
        for (const handle of localChart) { handle.remove(); chartHandles = chartHandles.filter(h => h !== handle); }
        target.replaceChildren();
        const before = chartHandles.length;
        const points = grouped.get(selector.select.value) || [];
        chart(target, [{label: 'Forecast', color: '#6c9cff', points: points.map(p => ({x:p.target,y:p.point}))},
          {label: 'Outcome', color: '#6ce2ca', points: points.map(p => ({x:p.target,y:p.actual}))}]);
        localChart = chartHandles.slice(before);
      }
      selector.select.addEventListener('change', draw);
      draw();
    }
  },
  async 'data-engine'(parent) {
    const data = await evidence('analytics', parent);
    if (!data?.length) { if (data) notice(parent, 'Data Engine Lab is unavailable. Supply an approved benchmark directory and checksum at launch.'); return; }
    const view = panel(parent, 'Verified benchmark comparisons');
    table(view, ['Rows', 'Backend', 'Aggregation s', 'Count query s', 'Rows/sec', 'Peak RSS MiB', 'Compression', 'Parity'],
      data.flatMap(d => d.backends.map(b => [d.rows, b.backend, b.aggregation_s,b.query_s,b.throughput,
        b.rss_bytes == null ? null : b.rss_bytes / 1048576, d.compression,d.parity ? 'Verified' : 'Failed'])));
    const throughput = panel(parent, 'Warm aggregation throughput');
    chart(throughput, ['reference','polars','duckdb'].map((name, index) => ({
      label: name, color: ['#adb6ba','#6c9cff','#6ce2ca'][index],
      points: [...data].sort((a,b) => a.rows - b.rows).map((d, i) => ({
        x: i + 1, y: d.backends.find(b => b.backend === name)?.throughput
      })),
    })), [...data].sort((a,b) => a.rows - b.rows).map(d => fmt(d.rows)));
    const integrity = panel(parent, 'Dataset manifests');
    table(integrity, ['Rows', 'Manifest', 'Duplicates', 'Missing minutes', 'Parquet bytes'],
      data.map(d => [d.rows, el('code', d.manifest,'mono'), d.quality.exact_duplicates,d.quality.missing_minutes,d.bytes]));
  },
  async history(parent) {
    const results = await api('/jobs');
    const jobs = panel(parent, 'Job history');
    const label = el('label', 'Search jobs');
    const field = el('input');
    field.type = 'search';
    label.append(field);
    jobs.append(label);
    const listing = el('div');
    jobs.append(listing);
    function filter() {
      listing.replaceChildren();
      jobTable(listing, results.filter(j => [j.id,j.spec.kind,j.spec.strategy,j.spec.engine,j.state,j.created]
        .join(' ').toLowerCase().includes(field.value.trim().toLowerCase())));
    }
    field.addEventListener('input', filter);
    filter();
    const runs = await evidence('experiments', parent);
    const records = panel(parent, 'Verified research experiments');
    if (!runs?.length) { if (runs) notice(records, 'No verified experiment records yet.'); return; }
    const experimentLabel = el('label', 'Search experiments');
    const experimentQuery = el('input');
    experimentQuery.type = 'search';
    experimentLabel.append(experimentQuery);
    const matches = el('div');
    records.append(experimentLabel, matches);
    function filterExperiments() {
      matches.replaceChildren();
      const visible = runs.filter(r => [r.id,r.observation_id,r.strategy,r.status,r.created_utc]
        .join(' ').toLowerCase().includes(experimentQuery.value.trim().toLowerCase()));
      if (!visible.length) { notice(matches, 'No matching experiments.'); return; }
      table(matches, ['Run', 'Created UTC', 'Development observation', 'Strategy', 'Status', 'Structures', 'Resolved forecasts'],
        visible.map(r => [short(r.id), r.created_utc, short(r.observation_id), r.strategy,
          r.status,r.structures,r.resolved_forecasts]));
    }
    experimentQuery.addEventListener('input', filterExperiments);
    filterExperiments();
  },
  async providers(parent) {
    const gatewayPanel = panel(parent, 'Gateway Connection (Automatic Routing)');
    const form = el('div', null, 'controls');
    const urlWrap = el('label', 'API Base URL');
    const urlInput = el('input');
    urlInput.type = 'url';
    urlInput.value = 'http://127.0.0.1:20128/v1';
    urlInput.placeholder = 'http://127.0.0.1:20128/v1';
    urlInput.required = true;
    urlWrap.append(urlInput);

    const keyWrap = el('label', 'API Key (session-only)');
    const keyInput = el('input');
    keyInput.type = 'password';
    keyInput.placeholder = 'Enter gateway API key';
    keyInput.autocomplete = 'off';
    keyWrap.append(keyInput);

    const routingNote = el('p', 'Routing: Automatic gateway-managed routing (9Router or OpenAI-compatible gateway).', 'muted');
    const adv = el('details');
    adv.append(el('summary', 'Advanced Settings'));
    const tierSelect = options('Billing tier', [['free', 'Free'], ['subscription', 'Subscription'], ['paid', 'Paid (budget-controlled)']]);
    const budgetWrap = el('label', 'Spending budget (nano-USD)');
    const budgetInput = el('input');
    budgetInput.type = 'number';
    budgetInput.min = '0';
    budgetInput.value = '0';
    budgetWrap.append(budgetInput);
    const modelWrap = el('label', 'Route / Model override (optional)');
    const modelInput = el('input');
    modelInput.type = 'text';
    modelInput.placeholder = 'Leave blank for gateway-managed routing';
    modelWrap.append(modelInput);
    const aliasesWrap = el('label', 'Allowed response model IDs for local combos (optional)');
    const aliasesInput = el('input');
    aliasesInput.type = 'text';
    aliasesInput.placeholder = 'Comma-separated upstream model IDs';
    aliasesWrap.append(aliasesInput);
    const headroomWrap = el('label', 'Additional token capacity per request');
    const headroomInput = el('input');
    headroomInput.type = 'number';
    headroomInput.min = '0'; headroomInput.max = '16384'; headroomInput.value = '512';
    headroomWrap.append(headroomInput);
    const timeoutWrap = el('label', 'Gateway timeout (seconds)');
    const timeoutInput = el('input');
    timeoutInput.type = 'number';
    timeoutInput.min = '1'; timeoutInput.max = '60';
    timeoutInput.placeholder = '60 local / 10 remote';
    timeoutWrap.append(timeoutInput);
    const outputField = (label, defaultValue) => {
      const wrapper = el('label', label);
      const input = el('input');
      input.type = 'number';
      input.min = '1'; input.max = '16384'; input.value = defaultValue;
      wrapper.append(input);
      return {wrapper, input};
    };
    const councilOutput = outputField('Council output tokens', '1024');
    const proposalOutput = outputField('Proposal output tokens', '2048');
    const outputParameter = options('Gateway output limit parameter', [
      ['max_tokens', 'max_tokens'], ['max_completion_tokens', 'max_completion_tokens'],
    ]);
    const reasoningEffort = options('Gateway reasoning effort', [
      ['', 'Gateway default'], ['low', 'Low'], ['medium', 'Medium'], ['high', 'High'],
    ]);
    const costReceipt = el('label', 'Require provider cost receipt');
    const costReceiptInput = el('input');
    costReceiptInput.type = 'checkbox';
    costReceipt.append(costReceiptInput);
    adv.append(tierSelect.wrapper, budgetWrap, modelWrap, aliasesWrap, headroomWrap, timeoutWrap,
      councilOutput.wrapper, proposalOutput.wrapper, outputParameter.wrapper, reasoningEffort.wrapper, costReceipt);

    const statusBox = el('div');
    const btnRow = el('div', null, 'controls');

    // The control that started the request stays disabled while it is pending (Req 4.7);
    // a failure shows the plain-language cause, then the code and the gateway's detail.
    const runAction = (control, path, payload, onOk) => pending(control, async () => {
      statusBox.replaceChildren();
      try {
        const result = await api(path, payload);
        onOk(result);
      } catch (err) {
        const alert = failure(statusBox, err);
        if (typeof err.detail === 'string' && err.detail) alert.append(el('span', err.detail, 'error-detail muted'));
      }
    });

    const testBtn = button('Test Connection', () => runAction(testBtn, '/providers/test', {
      base_url: urlInput.value.trim(),
      secret: keyInput.value,
      model: modelInput.value.trim(),
    }, (result) => {
      const d = result.data;
      const routeInfo = d.resolved_model ? `route: ${d.resolved_model}` : `${d.model_count} model(s) available`;
      notice(statusBox, `Connection OK (${routeInfo}) · Model discovery only`);
    }));

    const saveBtn = button('Save & Connect', () => runAction(saveBtn, '/providers/connect', {
      base_url: urlInput.value.trim(),
      secret: keyInput.value,
      tier: tierSelect.select.value,
      cost_nano_usd: Number(budgetInput.value || 0),
      reservation_headroom_tokens: Number(headroomInput.value || 0),
      timeout_seconds: timeoutInput.value ? Number(timeoutInput.value) : null,
      max_output_tokens: Number(councilOutput.input.value),
      proposal_max_output_tokens: Number(proposalOutput.input.value),
      output_token_parameter: outputParameter.select.value,
      reasoning_effort: reasoningEffort.select.value || null,
      require_cost_receipt: costReceiptInput.checked,
      model: modelInput.value.trim(),
      response_models: aliasesInput.value.split(',').map(value => value.trim()).filter(Boolean),
    }, (result) => {
      keyInput.value = '';
      show(result.data);
      notice(statusBox, 'Gateway connected and active for AI research features (session-only).');
    }));

    btnRow.append(testBtn, saveBtn);
    form.append(urlWrap, keyWrap);
    gatewayPanel.append(routingNote, form, adv, btnRow, statusBox);

    const target = panel(parent, 'Server-side profiles');
    const controls = el('div', null, 'controls');
    const output = el('div');
    target.append(controls, output);
    function show(data) {
      output.replaceChildren();
      output.append(el('p', `Configured mode: ${data.mode} · terminal execution: ${data.terminal_inference}`, 'muted'));
      table(output, ['Profile', 'Protocol', 'Endpoint', 'Credential', 'Limits R/T/nano-USD', 'Models', 'Aliases', 'Fallback'],
        data.profiles.map(p => [p.id,p.protocol,p.endpoint,p.credential_configured ? 'Configured' : 'Unavailable',
          [p.limits.requests,p.limits.tokens,p.limits.spend_nano_usd].join(' / '),
          p.models.join(', '), Object.entries(p.aliases).map(v => v.join(' → ')).join(', '),p.fallback]));
      const routes = panel(output, 'Role routing');
      table(routes, ['Role', 'Ordered candidates'], Object.entries(data.routes).map(([role, chain]) => [
        role, chain.map(r => r.provider + '/' + r.model).join(' → '),
      ]));
    }
    const validate = button('Validate saved configuration', async () => {
      const result = await pending(validate, () => withNotice(output, () => api('/providers/validate', {})));
      if (result) { show(result.data); notice(output, 'Configuration verified locally.'); }
    });
    controls.append(validate);
    const result = await withNotice(output, () => api('/providers'), true);
    if (result) {
      show(result.data);
      const saved = result.data.saved_gateway;
      if (saved) {
        urlInput.value = saved.base_url;
        modelInput.value = saved.model;
        const profile = result.data.profiles.find(profile => profile.id === 'gateway');
        aliasesInput.value = [profile.aliases[saved.model] || []].flat().join(', ');
        headroomInput.value = String(profile.reservation_headroom_tokens);
        timeoutInput.value = String(profile.timeout_seconds);
        councilOutput.input.value = String(profile.max_output_tokens);
        proposalOutput.input.value = String(profile.proposal_max_output_tokens);
        outputParameter.select.value = profile.output_token_parameter;
        reasoningEffort.select.value = profile.reasoning_effort || "";
        costReceiptInput.checked = profile.require_cost_receipt;
      }
    }
  },
  async orchestrator(parent) {
    const setup = panel(parent, 'Start a research session');
    const form = el('form', null, 'controls');
    const input = (label, value, type, min, max) => {
      const wrapper = el('label', label);
      const field = el('input');
      field.type = type; field.value = value; field.required = true;
      if (type === 'number') { field.min = min; field.max = max; }
      else field.maxLength = 160;
      wrapper.append(field); form.append(wrapper);
      return field;
    };
    const objective = input('Research objective', 'Compare causal S3 parameters with matched synthetic baselines', 'text');
    const dataset = options('Evidence dataset', [['strategy-lab-v1', 'Mission 21 fixture'],
      ['strategy-lab-aligned-v2', 'Aligned market, macro and forecasts']]);
    const mode = options('Council mode', [['deterministic', 'Deterministic'], ['mock', 'Two mock providers'],
      ['configured-mock', 'Configured Gateway mock'], ['configured-external', 'Authorized external AI']]);
    const prior = options('Reuse verified source session', [['', 'None']]);
    const required = options('Required evidence', [['core', 'Market and structure'], ['macro', 'Include macro'],
      ['forecast', 'Include same-session forecasts'], ['chronos', 'Require Chronos-Bolt']]);
    function updateAligned() {
      const aligned = dataset.select.value === 'strategy-lab-aligned-v2';
      prior.select.disabled = !aligned;
      mode.select.options[2].disabled = !aligned;
      mode.select.options[3].disabled = !aligned;
      required.select.options[3].disabled = !aligned;
      if (!aligned) {
        if (mode.select.value === 'configured-mock' || mode.select.value === 'configured-external') mode.select.value = 'deterministic';
        if (required.select.value === 'chronos') required.select.value = 'core';
        prior.select.value = '';
      }
    }
    dataset.select.addEventListener('change', updateAligned);
    updateAligned();
    form.append(dataset.wrapper, mode.wrapper, required.wrapper, prior.wrapper);
    const cycles = input('Maximum cycles', 3, 'number', 1, 9);
    const experiments = input('Experiment budget', 3, 'number', 0, 9);
    const requests = input('Request budget', 21, 'number', 0, 63);
    const tokens = input('Token budget', 16384, 'number', 0, 100000);
    const costBudget = input('Cost budget (nano-USD)', 0, 'number', 0, 1000000000);
    const runtime = input('Runtime limit (seconds)', 25, 'number', 1, 30);
    function updateRuntimeLimit() {
      const maximum = mode.select.value === 'configured-external' ? 120 : 30;
      runtime.max = maximum;
      if (Number(runtime.value) > maximum) runtime.value = maximum;
    }
    dataset.select.addEventListener('change', updateRuntimeLimit);
    mode.select.addEventListener('change', updateRuntimeLimit);
    const memory = input('Memory limit (MiB)', 256, 'number', 128, 512);
    const launch = el('button', 'Start synthetic session', 'primary');
    launch.disabled = true;
    launch.type = 'submit'; form.append(launch);
    setup.append(form);
    notice(setup, 'Fixed risk policy · One worker · Zero spending · Synthetic observations');
    const status = panel(parent, 'Session progress');
    status.classList.add('session-progress');
    const output = el('div');
    const history = panel(parent, 'Research session history');
    parent.append(output);
    const id = selectedJob;
    const admission = panel(parent, 'Historical admission');
    const security = await api('/security');
    table(admission, ['Gate', 'Status'], security.data.gates.map(gate => [gate.gate, stateLabel(gate.status)]));

    async function list() {
      const jobs = (await api('/jobs')).filter(j => j.spec.kind === 'orchestrator');
      history.replaceChildren(el('h2', 'Research session history'));
      jobTable(history, jobs);
      const previous = prior.select.value;
      prior.select.replaceChildren(new Option('None', ''));
      for (const job of jobs.filter(j => j.state === 'completed' && j.spec.dataset === 'strategy-lab-aligned-v2')) {
        prior.select.add(new Option(short(job.id), job.id));
      }
      if ([...prior.select.options].some(option => option.value === previous)) prior.select.value = previous;
      return jobs;
    }
    async function follow(jobId) {
      if (!parent.isConnected) return;
      const data = await withNotice(status, () => readOrchestrator(jobId), () => follow(jobId));
      if (!data || !parent.isConnected || selectedJob !== jobId) return;
      const {job, trace} = data;
      const terminal = trace.find(r => r.stage === 'terminal')?.output;
      const active = ['running', 'queued'].includes(job.state);
      status.replaceChildren(el('h2', 'Session progress'));
      cards(status, [['Session', short(jobId)], ['Workflow stage', job.stage],
        ['Cycles completed', terminal?.completed_cycles ?? trace.filter(r => r.stage === 'reflection' && r.status === 'completed').length],
        ['Stop reason', terminal?.stop || job.error || (job.state === 'cancelled' ? 'operator_cancelled' : '—')]]);
      if (active) {
        const cancelSession = button('Cancel session', () => pending(cancelSession,
          () => withNotice(status, () => api('/jobs/' + jobId + '/cancel', {}))));
        status.append(cancelSession);
      }
      if (['interrupted_by_restart', 'terminal_stopped'].includes(job.error)) {
        const resume = button('Resume session', async () => {
          const resumed = await pending(resume,
            () => withNotice(status, () => api('/orchestrator/' + jobId + '/resume', {})));
          if (resumed) await follow(jobId);
        });
        status.append(resume);
      }
      drawOrchestration(output, trace, !active);
      if (data.broker_accounting?.length) {
        const diagnostics = panel(output, 'Gateway accounting');
        const rows = data.broker_accounting;
        const charged = rows.reduce((sum, row) => sum + (row.charged_tokens ?? row.reserved_tokens), 0);
        notice(diagnostics, `${rows.length} broker reservations · ${Math.max(0, job.spec.session.token_budget - charged)} session tokens remaining`);
        const details = el('details');
        details.append(el('summary', 'Advanced request diagnostics'));
        table(details, ['Provider', 'Requested route', 'Returned model', 'Estimated', 'Reserved', 'Reported',
          'Reasoning', 'Reconciled charge', 'Reported cost (nano-USD)', 'Latency (ms)', 'Usage status'],
          rows.map(row => [row.provider, row.requested_model, row.returned_model, row.estimated_tokens,
            row.reserved_tokens, row.reported_tokens, row.reasoning_tokens, row.charged_tokens ?? row.reserved_tokens,
            row.reported_cost_nano_usd ?? 'Unavailable', row.latency_ms, row.usage_state || 'legacy']));
        diagnostics.append(details);
      }
      if (active) refreshTimer = setTimeout(() => follow(jobId), 450);
      else await list();
    }
    form.addEventListener('submit', async event => {
      event.preventDefault();
      launch.disabled = true;
      try {
        const sources = ['market', 'structure'];
        if (required.select.value !== 'core') sources.push(required.select.value);
        const external = mode.select.value === 'configured-external';
        const costNano = Number(costBudget.value || 0);
        const job = await withNotice(status, () => api('/orchestrator', {
          dataset: dataset.select.value, objective: objective.value, mode: mode.select.value, required_evidence: sources,
          external_authorized: external,
          paid_authorized: external && costNano > 0,
          enabled_evidence: ['market', 'structure', 'macro', 'forecast', 'memory',
            ...(dataset.select.value === 'strategy-lab-aligned-v2' ? ['chronos'] : [])],
          memory_sessions: prior.select.value ? [prior.select.value] : [],
          max_cycles: Number(cycles.value), experiment_budget: Number(experiments.value),
          request_budget: Number(requests.value), token_budget: Number(tokens.value),
          cost_budget: costNano,
          wall_seconds: Number(runtime.value), memory_mib: Number(memory.value),
        }));
        if (job) { selectedJob = job.id; clearTimeout(refreshTimer); await list(); await follow(job.id); }
      } finally { launch.disabled = false; }
    });
    const jobs = await list();
    selectedJob = jobs.some(j => j.id === id) ? id : jobs[0]?.id;
    launch.disabled = false;
    if (selectedJob) await follow(selectedJob);
  },
  async 'strategy-lab'(parent) {
    const registry = await api('/strategy-lab');
    const setup = panel(parent, 'Synthetic XAU/USD experiment');
    notice(setup, 'Research-only · Reference simulation · Reserved holdout excluded');
    const form = el('form', null, 'controls');
    function group(title, values, defaults) {
      const fields = el('fieldset');
      fields.className = 'research-options';
      fields.append(el('legend', title));
      const boxes = values.map(value => {
        const label = el('label');
        const box = el('input');
        box.type = 'checkbox';
        box.checked = defaults.includes(value);
        label.append(box, document.createTextNode(' ' + value));
        fields.append(label);
        return {box, value};
      });
      form.append(fields);
      return () => boxes.filter(item => item.box.checked).map(item => item.value);
    }
    const candidate = registry.strategies.find(item => item.id === 'S3');
    const lookbacks = group('Lookback bars', candidate.parameters.lookback, registry.defaults.lookbacks);
    const dips = group('Entry dip (cents)', candidate.parameters.dip_cents, registry.defaults.dip_cents);
    const features = group('Optional features', registry.optional_features, registry.defaults.features);
    const gridSize = el('p', '', 'muted');
    gridSize.setAttribute('aria-live', 'polite');
    function gridSummary() {
      const combinations = lookbacks().length * dips().length;
      gridSize.textContent = combinations + ' of 3 parameter combinations selected.';
      launch.disabled = combinations < 1 || combinations > 3;
    }
    const launch = el('button', 'Run synthetic batch', 'primary');
    launch.type = 'submit';
    form.append(launch);
    setup.append(form, gridSize);
    form.addEventListener('change', gridSummary);
    gridSummary();
    const progress = el('div');
    setup.append(progress);
    form.addEventListener('submit', async event => {
      event.preventDefault();
      launch.disabled = true;
      progress.replaceChildren();
      try {
        const {job, reused} = await api('/strategy-lab/jobs', {...registry.defaults,
          lookbacks: lookbacks(), dip_cents: dips(), features: features()});
        notice(progress, reused ? 'Existing batch reused.' : 'Batch queued.');
        track(job.id, progress);
      } catch (err) { failure(progress, err); }
      finally { gridSummary(); }
    });

    const jobs = (await api('/jobs')).filter(j => j.spec.kind === 'strategy-lab');
    const picked = selectedJob || jobs.find(j => j.state === 'completed')?.id;
    if (picked) {
      const data = await withNotice(parent, () => api('/strategy-lab/jobs/' + picked), true);
      if (data) drawStrategyBatch(parent, data);
    }
    const history = panel(parent, 'Strategy lab history');
    jobTable(history, jobs);
    const catalog = window.AQ.panel(parent, 'Strategy and feature registry').body;
    window.AQ.table(catalog, ['ID', 'Name', 'Required features', 'Status'], registry.strategies.map(s =>
      [s.id, s.name, s.features.join(', '), stateLabel(s.status)]), {label: 'Strategy registry'});
    window.AQ.table(catalog, ['Feature', 'Inputs', 'Window', 'Warm-up', 'Missing', 'Units'],
      registry.features.map(f => [f.id, f.inputs, f.window, f.warmup, f.missing, f.unit]), {label: 'Feature registry'});
  },
  async 'market-data'(parent) {
    const control = panel(parent, 'Capture controls');
    const source = options('Market data source', [['synthetic', 'Synthetic fixture'],
      ['binance_vision', 'Binance Vision BTC/USDT spot archive']]);
    const month = options('Fixture month', [['2025-01', 'January 2025'], ['2025-02', 'February 2025', true],
      ['2025-03', 'March 2025']]);
    const display = panel(parent, 'BTC/USDT hourly candles');
    const metadataResult = await withNotice(parent, () => api('/market/spot-metadata'), true);
    if (metadataResult?.spot_metadata) {
      const meta = metadataResult.spot_metadata;
      const details = panel(parent, 'Imported BTC/USDT spot metadata');
      table(details, ['Price tick', 'Quantity step', 'Minimum quantity', 'Minimum notional (USDT)',
        'Imported UTC', 'Snapshot SHA-256'],
      [[meta.price_tick, meta.quantity_step, meta.minimum_quantity, meta.minimum_notional,
        meta.imported_at, meta.source_sha256]]);
    }
    let chartHandle;
    let request = 0;
    const refresh = async () => {
      const current = ++request;
      const data = await api('/market/captures?source=' + source.select.value);
      if (!parent.isConnected || current !== request) return;
      if (chartHandle) {
        chartHandle.remove();
        chartHandles = chartHandles.filter(view => view !== chartHandle);
        chartHandle = undefined;
      }
      display.replaceChildren(el('h2', 'BTC/USDT hourly candles'));
      // The capture snapshot's status/source decide the label (UNAVAILABLE until captured).
      labelPanel(display, window.AQ.provenance(data.latest ? data : {status: 'unavailable'}));
      notice(display, data.kind === 'synthetic' ? 'Synthetic fixture · Read-only' :
        'Binance Spot archive · Historical candles · Manual capture');
      if (!data.latest) {
        notice(display, data.kind === 'synthetic' ? 'No fixture captured.' : 'No authorized external capture in this workspace.');
        return;
      }
      const candle = data.latest;
      const local = at => new Intl.DateTimeFormat('en-GB', {
        dateStyle: 'short', timeStyle: 'short', timeZone: 'Asia/Jakarta',
      }).format(new Date(at));
      table(display, ['Venue', 'Latest closed price', 'Volume (BTC)', 'Close UTC', 'Close Asia/Jakarta',
        'Acquired UTC', 'Bid/ask spread', 'Quality'], [[data.venue, candle.close, candle.volume, candle.close_time,
        local(candle.close_time), data.acquired, 'Unavailable', data.quality]]);
      const area = el('div', null, 'chart');
      if (window.LightweightCharts) {
        display.append(area);
        chartHandle = LightweightCharts.createChart(area, {height: 240, autoSize: true,
          layout: {background: {color: '#181a1d'}, textColor: '#adb6ba'},
          grid: {vertLines: {color: '#243249'}, horzLines: {color: '#243249'}},
          timeScale: {timeVisible: true}});
        chartHandles.push(chartHandle);
        chartHandle.addSeries(LightweightCharts.CandlestickSeries).setData(data.candles.map(c => ({
          time: Date.parse(c.open_time) / 1000, open: Number(c.open), high: Number(c.high),
          low: Number(c.low), close: Number(c.close),
        })));
        chartHandle.timeScale().fitContent();
        const kind = data.kind === 'synthetic' ? 'synthetic fixture' : 'historical archive';
        describeChart(area, `BTC/USDT hourly candlestick chart, ${kind}`,
          `Latest close ${fmt(candle.close)} at ${chartTime(candle.close_time)} · ${fmt(data.candles.length)} candles.`);
      }
      table(display, ['Capture month', 'Received UTC', 'Receipt'], data.history.map(row =>
        [row.month, row.acquired, short(row.receipt)]));
      notice(display, 'Raw archive SHA-256: ' + short(data.payload_sha256));
    };
    const capture = button('Capture synthetic month', () => withNotice(control, async () => {
      capture.disabled = true;
      try {
        await api('/market/fixture-capture', {month: month.select.value});
        source.select.value = 'synthetic';
        await refresh();
      } finally {
        capture.disabled = false;
      }
    }), 'primary');
    control.append(source.wrapper, month.wrapper, capture,
      button('Refresh captures', () => withNotice(control, refresh, refresh)));
    notice(control, 'External capture requires existing access approval. Streaming, latest tick quotes and spread are unavailable.');
    source.select.addEventListener('change', () => withNotice(control, refresh, refresh));
    await refresh();
  },
  async 'economic-events'(parent) {
    const data = await api('/macro/events');
    if (!parent.isConnected) return;
    const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    const zones = [...new Set(['UTC', 'Asia/Jakarta', zone])];
    const display = (at, tz) => new Intl.DateTimeFormat('en-GB', {
      dateStyle: 'medium', timeStyle: 'short', timeZone: tz,
    }).format(new Date(at));
    const upcoming = panel(parent, 'Upcoming releases');
    if (data.next) {
      const event = data.next;
      const countdown = el('p');
      upcoming.append(countdown);
      const refresh = () => {
        if (!parent.isConnected) return;
        const minutes = Math.ceil((Date.parse(event.scheduled) - Date.now()) / 60000);
        countdown.textContent = minutes <= 0 ? 'Scheduled time reached. Refresh the calendar for updated evidence.' :
          'Scheduled in ' + Math.floor(minutes / 60) + ' h ' + minutes % 60 + ' min';
        if (minutes > 0) setTimeout(refresh, 30000);
      };
      refresh();
      table(upcoming, ['CPI reference month', ...zones, 'Acquired UTC', 'Source hash'],
        [[event.period, ...zones.map(tz => display(event.scheduled, tz)), display(event.acquired, 'UTC'), short(event.source_sha256)]]);
    } else notice(upcoming, 'No upcoming release in the local BLS capture.');
    const timeline = panel(parent, 'Economic event timeline');
    notice(timeline, 'Observed CPI freshness: ' + data.freshness);
    const filter = options('Filter by state', [['all', 'All states'], ...[
      'scheduled', 'published', 'revised', 'delayed', 'cancelled', 'unavailable'].map(s => [s, s])]);
    const scope = options('Filter by evidence', [['all', 'All evidence'], ['observed', 'Observed CPI'],
      ['schedule', 'Official schedule']]);
    const timelineRows = el('div');
    timeline.append(filter.wrapper, scope.wrapper, timelineRows);
    const renderTimeline = () => {
      timelineRows.replaceChildren();
      const matches = data.events.filter(row => (filter.select.value === 'all' || row.state === filter.select.value)
        && (scope.select.value === 'all' || row.type === scope.select.value));
      if (!matches.length) notice(timelineRows, 'No events match the selected filters.');
      else table(timelineRows, ['Type', 'Period', 'State', ...zones, 'Actual', 'Previous month', 'Prior vintage', 'Official revised vintage', 'Source hash', 'Historical eligibility'],
        matches.map(row => [row.type, row.period, stateLabel(row.state), ...zones.map(tz => display(row.at, tz)),
          row.actual, row.previous, row.previous_vintage, row.revision_match?.publication_date, short(row.sha256), 'Ineligible']));
    };
    filter.select.addEventListener('change', renderTimeline);
    scope.select.addEventListener('change', renderTimeline);
    renderTimeline();
    // Event-window metrics are computed on the synthetic midpoint fixture (documented scope).
    const lab = panel(parent, 'Synthetic event research', 'SYNTHETIC', true);
    notice(lab, 'Real historical market-event analysis is unavailable. Surprise unavailable without independent consensus.');
    const windows = [-5, 0, 5, 15, 30, 60];
    const selection = options('Research windows', [['all', 'All windows'], ...windows.map(w => [String(w), w + ' minutes'])]);
    const research = el('div');
    lab.append(selection.wrapper, research);
    let active = 0;
    let eventPlot;
    const renderResearch = async () => {
      const id = ++active;
      const value = selection.select.value;
      const report = await api('/macro/event-research' + (value === 'all' ? '' : '?windows=' + value));
      if (!parent.isConnected || id !== active) return;
      if (eventPlot) {
        eventPlot.remove();
        chartHandles = chartHandles.filter(handle => handle !== eventPlot);
      }
      research.replaceChildren();
      notice(research, report.indicator + ' · ' + report.classification + ' · ' + report.event +
        ' · Vintage history: ' + (report.vintages || []).join(', '));
      const metrics = report.windows;
      table(research, ['Window (min)', 'Status', 'Coverage', 'Return (%)', 'Volatility (%)',
        'Positive excursion (USD)', 'Negative excursion (USD)', 'Spread change (USD)'],
        metrics.map(r => [r.minutes, r.status, r.samples + '/' + r.expected, r.return_pct, r.volatility_pct,
          r.favorable_usd, r.adverse_usd, r.spread_change_usd]));
      chart(research, [{label: 'Synthetic midpoint return (%)', color: '#55d4c4',
        points: metrics.flatMap((r, i) => r.return_pct == null ? [] : [{x: i + 1, y: r.return_pct}])}],
        metrics.map(r => r.minutes + ' min'));
      eventPlot = research.querySelector('.chart') ? chartHandles.at(-1) : undefined;
    };
    selection.select.addEventListener('change', () => withNotice(lab, renderResearch, renderResearch));
    await renderResearch();
  },
  async macro(parent) {
    const [cap, registry] = await Promise.all([api('/macro/capabilities'), api('/macro/indicators')]);
    const metadata = new Map(registry.map(item => [item.id, item]));
    const localTime = stamp => stamp ? new Date(stamp).toLocaleString() : null;
    const zone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    const overview = panel(parent, 'Macroeconomic overview');
    notice(overview, 'Synthetic development evidence · Offline · Live acquisition unavailable');
    const form = el('form', null, 'controls');
    const label = el('label', 'Research timestamp (ISO 8601 with offset)');
    const input = el('input');
    input.value = cap.demo_as_of;
    input.required = true;
    label.append(input);
    const apply = el('button', 'Apply as-of timestamp', 'primary');
    apply.type = 'submit';
    form.append(label, apply);
    overview.append(form);
    const publicView = panel(parent, 'Official U.S. Bureau of Labor Statistics CPI');
    const observed = await withNotice(publicView, () => api('/macro/public'), true);
    if (observed) {
      const zoned = (stamp, timeZone) => stamp ? new Intl.DateTimeFormat('en-GB', {
        dateStyle: 'medium', timeStyle: 'short', timeZone,
      }).format(new Date(stamp)) : 'Unavailable';
      notice(publicView, 'Observed public data · Descriptive only · Exact release vintage unverified');
      const latest = observed.latest;
      if (!latest) notice(publicView, 'No local BLS capture is available.');
      table(publicView, ['Series', 'Period', 'Latest', 'Previous', 'Change', 'Unit', 'Freshness'],
        [[observed.series, latest?.period, latest?.actual, observed.previous?.actual,
          observed.change, observed.unit, observed.freshness]]);
      table(publicView, ['Event', 'UTC', 'Asia/Jakarta', ...(zone !== 'Asia/Jakarta' ? [zone] : [])],
        [['Documented publication for this value', latest?.published], ['Scheduled release for period', latest?.scheduled],
          ['Acquisition', latest?.acquired],
          ['Next scheduled release', observed.next_scheduled?.scheduled]].map(([label, stamp]) =>
          [label, zoned(stamp, 'UTC'), zoned(stamp, 'Asia/Jakarta'),
            ...(zone !== 'Asia/Jakarta' ? [zoned(stamp, zone)] : [])]));
      if (latest) {
        const details = el('details');
        details.append(el('summary', 'BLS observation and revision history'));
        table(details, ['Period', 'Value', 'Previous vintage', 'Status', 'Acquired UTC', 'Source hash'],
          [...observed.history].reverse().map(row =>
            [row.period, row.actual, row.previous_vintage_value, row.status, zoned(row.acquired, 'UTC'),
              short(row.source_sha256)]));
        publicView.append(details);
      }
      const source = el('a', 'BLS series catalog and provenance');
      source.href = observed.catalog;
      source.rel = 'noopener noreferrer';
      publicView.append(source);
    }
    const result = el('div');
    parent.append(result);
    let active = 0;
    async function load() {
      const request = ++active;
      const data = await api('/macro/summary?as_of=' + encodeURIComponent(input.value));
      if (!parent.isConnected || request !== active) return;
      for (const handle of chartHandles) handle.remove();
      chartHandles = [];
      result.replaceChildren();
      cards(result, [['Evidence', data.status], ['Eligible indicators',
        data.completeness.eligible + '/' + data.completeness.registered], ['Stale indicators', data.stale.length]]);
      const indicators = panel(result, 'Indicator categories and freshness');
      table(indicators, ['Indicator', 'Category', 'Latest', 'Unit', 'Published (' + zone + ')', 'Evidence'],
        registry.map(i => {
          const row = data.observations[i.id];
          return [i.title, i.category, row?.actual, i.unit, localTime(row?.published),
            stateLabel(row ? row.kind + (row.stale ? ' · stale' : '') : 'unavailable')];
        }));
      const policy = panel(result, 'Monetary-policy context');
      table(policy, ['Measure', 'Synthetic rate (%)', 'Period'], ['DFEDTARL', 'DFEDTARU', 'EFFR'].map(id =>
        [metadata.get(id).title, data.observations[id]?.actual, data.observations[id]?.period]));
      const curves = [
        ['Synthetic inflation history · index 1982–84=100', ['CPIAUCSL', 'CPILFESL']],
        ['Synthetic nominal and real yields · %', ['DGS2', 'DGS10', 'DFII10']],
      ];
      for (const [title, ids] of curves) {
        const plot = panel(result, title);
        chart(plot, ids.map((id, n) => ({
          label: id, color: ['#55d4c4', '#f5b971', '#a5a9ff'][n],
          points: data.history.filter(row => row.indicator === id && row.point_in_time)
            .map(row => ({x: row.period, y: row.actual})),
        })));
      }
      const releases = panel(result, 'Economic release calendar');
      table(releases, ['Indicator', 'Period', 'Scheduled (' + zone + ')', 'Published (' + zone + ')', 'State', 'Type'],
        [...data.calendar].reverse().map(r => [r.indicator, r.period, localTime(r.scheduled), localTime(r.published),
          stateLabel(r.status + (r.delayed ? ' · delayed' : '')), stateLabel(r.kind)]));
      const analyst = panel(result, 'MacroAnalyst evidence preview');
      notice(analyst, data.analyst_summary);
      if (data.mock_interpretation) notice(analyst, data.mock_interpretation);
      table(analyst, ['Derived feature', 'Value', 'Unit', 'Formula', 'Input vintages'],
        data.features.map(f => [f.indicator + ' · ' + f.name, f.value, f.unit, f.formula, f.inputs.join(', ')]));
      const history = panel(result, 'Observation and revision history');
      table(history, ['Indicator', 'Reference period', 'Vintage', 'Actual', 'Previous', 'Revised previous',
        'Acquired (' + zone + ')', 'Source', 'Type'],
        [...data.history].reverse().map(r => [r.indicator, r.period, r.vintage, r.actual, r.previous,
          r.revised_previous, localTime(r.acquired), r.source, stateLabel(r.kind)]));
      const sources = panel(result, 'Source and provenance');
      notice(sources, 'Fixture SHA-256 · ' + cap.fixture_sha256);
      table(sources, ['Series', 'Candidate source', 'Frequency', 'Adjustment', 'Publication', 'Revisions', 'Rights'],
        registry.map(i => [i.id, i.source, i.frequency, i.adjustment, i.publication, i.revisions, i.access]));
      const providers = panel(result, 'Macro provider availability');
      table(providers, ['Provider', 'Availability', 'Network budget', 'Credentials'], cap.providers.map(p =>
        [p.id, stateLabel(p.availability), p.request_budget, p.credential_reference_configured ? 'Server reference configured' : '—']));
    }
    form.addEventListener('submit', async event => {
      event.preventDefault();
      await pending(apply, () => withNotice(overview, load, load));
    });
    await load();
  },
  async security(parent) {
    const {data} = await api('/security');
    const gate = panel(parent, 'Independent admission gates');
    table(gate, ['Gate', 'Status', 'Evidence'], data.gates.map(g => [g.gate,stateLabel(g.status),g.detail]));
    notice(gate, 'Historical execution is blocked. The publication deadline does not grant admission.');
    const controls = panel(parent, 'Local controls');
    table(controls, ['Control', 'Status'], [['Network binding',data.network_mode], ['Inference',data.provider_inference],
      ['Evidence scope',data.partitions], ['Dependency review',data.dependency_review], ['Publication deadline',data.admission_deadline]]);
  },
};
function drawOrchestration(output, trace, finished) {
  for (const handle of chartHandles) handle.remove();
  chartHandles = [];
  output.replaceChildren();
  if (!trace.length) return;
  const stage = panel(output, 'Workflow timeline');
  table(stage, ['Cycle', 'Stage', 'Status', 'Mode', 'Seconds', 'Evidence', 'Error'], trace.map(r =>
    [r.cycle, r.stage, stateLabel(r.status), r.mode, r.seconds, short(r.output_sha256), r.error]));
  const evidence = panel(output, 'Evidence availability');
  table(evidence, ['Source', 'Status', 'Detail'], trace.filter(r =>
    ['observations', 'features', 'macro', 'forecast'].includes(r.stage)).map(r => {
      const data = r.output.payload || r.output;
      return [r.stage, data.available === false ? 'Unavailable' : data.status || r.status,
        data.reason || data.as_of || data.available_at];
    }));
  const macro = trace.find(r => r.stage === 'macro')?.output.payload;
  if (macro?.observations) {
    table(evidence, ['Macro series', 'Reading', 'Vintage', 'Available UTC', 'Status'],
      Object.entries(macro.observations).map(([name, row]) =>
        [name, row.actual, row.vintage, row.availability, row.stale ? 'Stale' : 'Available']));
  }
  const forecast = trace.find(r => r.stage === 'forecast')?.output.payload;
  if (forecast?.scores) {
    const models = Object.entries(forecast.scores).map(([name, score]) => [name, 'Resolved', score.mae]);
    models.push(['Chronos-Bolt Tiny', forecast.chronos.available ? 'Verified CPU artifact' : 'Unavailable',
      forecast.chronos.scores?.mae]);
    table(evidence, ['Forecast model', 'Status', 'MAE (USD)'], models);
  }
  const opinions = trace.filter(r => r.stage === 'council' && r.output.opinions);
  if (opinions.length) {
    const view = panel(output, 'Council opinions');
    table(view, ['Cycle', 'Role', 'Provider', 'Mode', 'Opinion'], opinions.flatMap(r =>
      r.output.opinions.map(o => [r.cycle, o.role, o.provider, o.mode, o.summary || o.error])));
    table(view, ['Cycle', 'Requests used', 'Tokens charged', 'Cost (nano USD)', 'Latency (ms)'], opinions.map(r =>
      [r.cycle, r.output.usage.attempts, r.output.usage.charged_tokens, r.output.usage.charged_nano_usd,
        r.output.usage.latency_ms]));
    const rejected = opinions.flatMap(r => (r.output.attempts || [])
      .filter(attempt => attempt.proposal_validation)
      .map(attempt => [r.cycle, attempt.role, attempt.proposal_validation.field, attempt.proposal_validation.issue]));
    if (rejected.length) table(panel(output, 'Proposal validation diagnostics'),
      ['Cycle', 'Role', 'Field', 'Issue'], rejected);
    const reused = opinions.flatMap(r => (r.output.reused_memory || []).map(memory => [r.cycle,
      short(memory.source_session), short(memory.episode), short(memory.experiment), short(memory.development.trial)]));
    if (reused.length) table(panel(output, 'Reused development memory'),
      ['Cycle', 'Source session', 'Episode', 'Experiment', 'Development trial'], reused);
  }
  const proposals = trace.filter(r => r.stage === 'proposal' && r.status === 'completed');
  if (proposals.length) {
    const view = panel(output, 'Hypotheses and validation');
    table(view, ['Cycle', 'Source', 'Research rationale', 'Lookback', 'Dip (cents)', 'Validation'], proposals.map(r =>
      [r.cycle, r.output.proposal_source || 'deterministic', r.output.advisory?.reasoning || r.output.advisory?.hypothesis || r.output.hypothesis,
        r.output.parameters.lookback, r.output.parameters.dip_cents,
        trace.find(v => v.cycle === r.cycle && v.stage === 'validation')?.status]));
  }
  const results = trace.filter(r => r.stage === 'evaluation' && r.status === 'completed');
  if (results.length) {
    const view = panel(output, 'Verified strategy comparisons', 'SYNTHETIC', true);
    const base = results.flatMap(r => r.output.comparison.filter(c => c.scenario === 'base').map(c => ({...c, cycle: r.cycle})));
    table(view, ['Cycle', 'Strategy', 'Net PnL (USD)', 'Max fold drawdown (USD)', 'Closed trades'], base.map(r =>
      [r.cycle, r.strategy, r.net_pnl_usd, r.drawdown_usd, r.closed_trades]));
    if (finished) chart(view, ['S0', 'S1', 'S2', 'S3'].map((label, index) => ({
      label, color: ['#a5a9ff', '#55d4c4', '#f5b971', '#ff7991'][index],
      points: base.filter(r => r.strategy === label).map(r => ({x: r.cycle, y: r.net_pnl_usd})),
    })), results.map(r => 'Cycle ' + r.cycle));
  }
  const episodes = trace.filter(r => r.stage === 'reflection' && r.status === 'completed');
  if (episodes.length) {
    table(panel(output, 'Research memory'), ['Cycle', 'Episode', 'Graph links', 'Museum of Failures'],
      episodes.map(r => [r.cycle, short(r.output.episode_id), r.output.graph_links, r.output.failure ? 'Recorded' : '—']));
  }
}
// Strategy & Backtesting result panels (Requirements 3.7, 14.3): a Design_System panel with the
// Provenance_Label in its header and, for synthetic evidence, the fixed synthetic-result caption.
function researchPanel(parent, title, label, synthetic = label === 'SYNTHETIC') {
  const section = window.AQ.panel(parent, title, {provenance: label});
  if (synthetic) section.body.append(el('p', SYNTHETIC_RESULT_CAPTION, 'synthetic-caption'));
  return section;
}
function drawStrategyBatch(parent, data) {
  const AQ = window.AQ;
  const {id, evidence, telemetry, review} = data;
  // The verified batch manifest carries the provenance (synthetic: true for the fixture).
  const label = AQ.provenance(evidence.manifest);
  const comparison = researchPanel(parent, 'Verified baseline comparison', label).body;
  AQ.cards(comparison, [['Batch', short(id)], ['Trials', evidence.rows.length],
    ['Validation folds', evidence.folds.length], ['Holdout trials', evidence.holdout_runs]]);
  const benchmark = data.quantitative;
  if (benchmark) {
    const ranking = researchPanel(parent, 'Walk-forward strategy rankings', label).body;
    const control = options('Ranking metric', [['net_pnl_usd', 'Net simulated PnL'],
      ['drawdown_usd', 'Worst fold drawdown'], ['closed_trades', 'Trade frequency']]);
    const results = el('div');
    ranking.append(control.wrapper, results);
    const renderRanking = () => {
      results.replaceChildren();
      AQ.table(results, ['Rank', 'Strategy', 'Net PnL (USD)', 'Drawdown (USD)', 'Trades', 'Quote exposure',
        'Turnover (USD)', 'Inactive folds'], benchmark.rankings[control.select.value].map(r =>
        [r.rank, r.strategy, r.net_pnl_usd, r.drawdown_usd, r.closed_trades,
          (Number(r.quote_exposure_fraction) * 100).toFixed(2) + '%', r.turnover_usd, r.inactive_folds]),
      {label: 'Walk-forward strategy rankings'});
    };
    renderRanking();
    control.select.addEventListener('change', renderRanking);
    notice(ranking, 'Synthetic exploratory folds. Inactive strategies can rank highly on drawdown.');
    const stability = researchPanel(parent, 'Frozen parameter stability', label).body;
    AQ.table(stability, ['Lookback', 'Dip (cents)', 'Selected folds'],
      benchmark.stability.map(r => [r.lookback, r.dip_cents, r.frozen_folds]), {label: 'Frozen parameter stability'});
    notice(stability, 'Changes between folds: ' + benchmark.frozen_parameter_changes);
    const slippage = researchPanel(parent, 'Fixed-fill slippage sensitivity', label).body;
    notice(slippage, 'Accounting sensitivity at an additional $' + benchmark.fixed_fill_slippage_per_side_usd +
      ' per side. Assumes the same fills and position path.');
    AQ.table(slippage, ['Strategy', 'Base PnL (USD)', 'Adjusted PnL (USD)'],
      benchmark.rankings.net_pnl_usd.map(r => [r.strategy, r.net_pnl_usd, r.extra_slippage_fixed_fills_usd]),
      {label: 'Fixed-fill slippage sensitivity'});
  }
  const validation = evidence.rows.filter(r => r.spec.partition === 'validation');
  const base = validation.filter(r => r.spec.scenario === 'base');
  AQ.table(comparison, ['Fold', 'Strategy', 'Net PnL (USD)', 'Gross closed PnL (USD)', 'Drawdown (USD)',
    'Closed trades', 'Fees (USD)'], base.map(r => [r.spec.fold, r.spec.strategy,
    r.outcome.metrics.net_pnl_usd, r.outcome.metrics.gross_closed_pnl_usd,
    r.outcome.metrics.drawdown_usd, r.outcome.metrics.closed_trades, r.outcome.metrics.fees_usd]),
  {label: 'Validation fold baseline comparison'});
  const charts = researchPanel(parent, 'Simulated equity and drawdown', label).body;
  const foldControl = options('Chart fold', evidence.folds.map(f => [String(f.fold), 'Fold ' + f.fold, f.fold === 2]));
  charts.append(foldControl.wrapper);
  const plot = el('div');
  charts.append(plot);
  function draw() {
    for (const handle of chartHandles) handle.remove();
    chartHandles = [];
    plot.replaceChildren();
    const subset = base.filter(r => String(r.spec.fold) === foldControl.select.value);
    const colors = ['#a5a9ff', '#55d4c4', '#f5b971', '#ff7991'];
    for (const [key, title] of [['equity', 'Equity (USD)'], ['drawdown', 'Drawdown (USD)']]) {
      plot.append(el('h3', title));
      chart(plot, subset.map((r, index) => ({label: r.spec.strategy, color: colors[index],
        points: r.outcome.equity.map(p => ({x: p.utc, y: p[key]}))})));
    }
  }
  foldControl.select.addEventListener('change', draw);
  draw();
  const inputs = researchPanel(parent, 'Causal feature observations', label, false).body;
  AQ.table(inputs, ['Validation fold', 'Feature', 'Latest value', 'Available UTC', 'Missing count'],
    base.filter(r => r.spec.strategy === 'S3' && r.outcome.latest_features).flatMap(({spec, outcome}) =>
      Object.entries(outcome.latest_features.values).map(([key, value]) =>
        [spec.fold, key, value, outcome.latest_features.available_at, outcome.missing_features[key] || 0])),
  {label: 'Causal feature observations'});
  const folds = researchPanel(parent, 'Chronological folds and parameter sensitivity', label).body;
  AQ.table(folds, ['Fold', 'Training through (UTC)', 'Validation from (UTC)', 'Lookback', 'Dip (cents)', 'Selection score (USD)'],
    evidence.folds.flatMap(f => f.selection_scores.map(s => [f.fold, f.training_end, f.validation_start,
      s.parameters.lookback, s.parameters.dip_cents, s.score_usd +
      (s.parameters.lookback === f.frozen_parameters.lookback && s.parameters.dip_cents === f.frozen_parameters.dip_cents
        ? ' · frozen' : '')])), {label: 'Chronological folds and parameter sensitivity'});
  const costs = researchPanel(parent, 'Execution-cost and latency sensitivity', label).body;
  const scenarioFold = options('Sensitivity fold', evidence.folds.map(f => [String(f.fold), 'Fold ' + f.fold, f.fold === 2]));
  costs.append(scenarioFold.wrapper);
  const stress = el('div');
  costs.append(stress);
  function drawStress() {
    stress.replaceChildren();
    AQ.table(stress, ['Scenario', 'Strategy', 'PnL (USD)', 'Fees (USD)', 'Half-spread cost (USD)',
      'Requested latency (ms)', 'Later fills', 'Risk denials'], validation
      .filter(r => String(r.spec.fold) === scenarioFold.select.value).map(({spec, outcome}) =>
        [spec.scenario, spec.strategy, outcome.metrics.net_pnl_usd, outcome.metrics.fees_usd,
          outcome.metrics.spread_half_cost_usd, outcome.assumptions.latency_ms, outcome.metrics.delayed_fills,
          Object.entries(outcome.metrics.risk_denials).map(([k, v]) => k + ' ' + v).join(', ')]),
    {label: 'Execution-cost and latency sensitivity'});
  }
  scenarioFold.select.addEventListener('change', drawStress);
  drawStress();
  const critique = researchPanel(parent, 'Research Council critique and failure analysis', label, false).body;
  notice(critique, 'Deterministic review · Development evidence only · Unvalidated');
  notice(critique, review.proposal.hypothesis);
  AQ.table(critique, ['Role', 'Evidence-linked critique'], review.opinions.map(op => [op.role, op.summary]),
    {label: 'Research Council critique'});
  AQ.table(critique, ['Failure classification', 'Development losses', 'Inactive', 'Graph links', 'Batch seconds'],
    [[review.development.failure_class, review.development.losses, review.development.inactive,
      review.graph_links, telemetry.elapsed_seconds]], {label: 'Failure analysis'});
  notice(critique, review.proposal.uncertainty);
}
// Move focus to the page heading once a navigated page has rendered (Requirement 1.7),
// unless the operator has already moved focus into the new page content.
function focusHeading(body) {
  const active = document.activeElement;
  if (active && active !== main && main.contains(active)) return;
  const heading = body.querySelector('h1');
  if (heading && heading.isConnected) heading.focus({preventScroll: false});
}
async function go(page, keepJob = false, {focus = true, replay = false, replace = false} = {}) {
  if (!byId(page)) page = 'trading';
  if (!keepJob) selectedJob = null;
  // Only a Retry of the same page replays its successful reads (see api()).
  replayReads = replay && page === current ? pageReads : new Map();
  pageReads = new Map();
  // Selecting a page closes the mobile overlay; focus then moves to the new heading.
  mobileNav.close({restoreFocus: false});
  current = page;
  const version = ++generation;
  clearTimeout(refreshTimer);
  for (const handle of chartHandles) handle.remove();
  chartHandles = [];
  if (location.hash !== '#' + page) {
    if (replace) history.replaceState(null, '', '#' + page);
    else history.pushState(null, '', '#' + page);
  }
  const [destination, label, entries] = destinationOf(page);
  document.documentElement.dataset.destination = destination;
  for (const a of navigation.querySelectorAll('a[data-page]')) {
    if (a.dataset.page === destination) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  }
  document.querySelector('#breadcrumb').textContent = label;
  const context = document.querySelector('#context-navigation');
  context.replaceChildren();
  context.hidden = entries.length < 2;
  if (!context.hidden) {
    context.setAttribute('aria-label', label + ' sections');
    for (const [id, name, icon, caption = name] of entries) {
      const link = navLink(id, caption, icon);
      link.title = name;
      if (id === page) link.setAttribute('aria-current', 'page');
      context.append(link);
    }
  }
  emergency.sync(); // keep the Emergency Stop banner current on every navigation (Req 10.4)
  const body = el('div', null, 'destination-page');
  body.dataset.view = page;
  header(body, page);
  main.replaceChildren(body);
  main.setAttribute('aria-busy', 'true');
  const loading = notice(body, 'Loading verified evidence…');
  try { await views[page](body); }
  catch (err) { if (version === generation) failure(body, err, retryPage); }
  finally {
    loading.remove();
    if (version === generation) {
      replayReads = new Map();
      main.setAttribute('aria-busy', 'false');
      if (focus) focusHeading(body);
    }
  }
}
function loginView(errorMessage) {
  mobileNav.disable();
  emergency.disable();
  navigation.replaceChildren();
  main.replaceChildren();
  main.setAttribute('aria-busy', 'false');
  const view = panel(main, 'Unlock local session');
  if (errorMessage) notice(view, errorMessage, true);
  const form = el('form', null, 'controls');
  const label = el('label','One-time launch token');
  const field = el('input');
  field.type = 'password';
  field.autocomplete = 'off';
  field.required = true;
  label.append(field);
  const unlock = el('button','Unlock terminal','primary');
  unlock.type = 'submit';
  form.append(label,unlock);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    try { await api('/session', {token:field.value}); field.value=''; initPages(true); }
    catch (err) { loginView(message(err)); }
  });
  view.append(form);
}
// Decorative SVG icon from the Design_System registry; aria-hidden because each
// link carries a visible text label (Requirement 1.2).
function navIcon(name) {
  if (window.AQ && typeof window.AQ.icon === 'function') return window.AQ.icon(name);
  const glyph = el('span', null, 'nav-icon');
  glyph.setAttribute('aria-hidden', 'true');
  return glyph;
}
function navLink(id, label, icon) {
  const link = el('a');
  link.href = '#' + id;
  link.dataset.page = id;
  link.title = label;
  link.append(navIcon(icon), el('span', label));
  link.addEventListener('click', event => {
    // Keep modified clicks (new tab or window) as native deep links.
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    go(id);
  });
  return link;
}
// Collapsible overlay navigation at viewport widths of 760 CSS pixels or less
// (Requirement 1.10). terminal.css shows the menu button, close button and scrim only
// while <html> has the nav-collapsible class; nav-open slides the sidebar in.
const mobileNav = (() => {
  const root = document.documentElement;
  const sidebar = document.getElementById('sidebar');
  const menuButton = document.querySelector('.menu-button');
  const closeButton = document.querySelector('.nav-close');
  const scrim = document.querySelector('.nav-scrim');
  const workspace = document.querySelector('.workspace');
  const narrow = window.matchMedia('(max-width: 760px)');
  for (const [button, name] of [[menuButton, 'menu'], [closeButton, 'close']]) {
    if (button && !button.querySelector('svg')) button.append(navIcon(name));
  }
  const isOpen = () => root.classList.contains('nav-open');
  const focusables = () => sidebar ? [...sidebar.querySelectorAll('a[href], button:not([disabled])')]
    .filter(node => node.getClientRects().length > 0) : [];
  function close({restoreFocus = true} = {}) {
    if (!isOpen()) return;
    root.classList.remove('nav-open');
    if (menuButton) menuButton.setAttribute('aria-expanded', 'false');
    if (workspace) workspace.inert = false;
    if (restoreFocus && menuButton && narrow.matches) menuButton.focus();
  }
  function open() {
    if (!root.classList.contains('nav-collapsible') || !narrow.matches || isOpen()) return;
    root.classList.add('nav-open');
    if (menuButton) menuButton.setAttribute('aria-expanded', 'true');
    // The scrim covers the workspace; inert keeps it out of focus and the accessibility tree.
    if (workspace) workspace.inert = true;
    const first = navigation.querySelector('a[aria-current="page"]') || navigation.querySelector('a[data-page]');
    (first || closeButton).focus();
  }
  if (menuButton) menuButton.addEventListener('click', () => (isOpen() ? close() : open()));
  if (closeButton) closeButton.addEventListener('click', () => close());
  if (scrim) scrim.addEventListener('click', () => close());
  document.addEventListener('keydown', event => {
    if (!isOpen()) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      close();
    } else if (event.key === 'Tab') {
      // Keep keyboard focus inside the open overlay.
      const items = focusables();
      if (!items.length) return;
      const first = items[0], last = items[items.length - 1];
      const inside = sidebar.contains(document.activeElement);
      if (event.shiftKey && (!inside || document.activeElement === first)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (!inside || document.activeElement === last)) {
        event.preventDefault();
        first.focus();
      }
    }
  });
  // Growing past the breakpoint resets the overlay so the desktop sidebar is never trapped.
  narrow.addEventListener('change', () => { if (!narrow.matches) close({restoreFocus: false}); });
  return {
    enable() { root.classList.add('nav-collapsible'); },
    disable() { close({restoreFocus: false}); root.classList.remove('nav-collapsible'); },
    close,
  };
})();
// Global Emergency Stop (Requirement 10). The top-bar control and the status banner
// exist only in an authenticated session. The banner shows the Paper_Engine latch
// read from GET /api/trading/summary; a failed read keeps the last confirmed state
// and says so, and no state is shown before the first successful read.
const emergency = (() => {
  const AQ = window.AQ;
  const POLL_MS = 10000;
  const actions = document.getElementById('top-actions');
  let region = document.getElementById('estop-status');
  if (!region) {
    region = el('div');
    region.id = 'estop-status';
    region.setAttribute('role', 'status');
    const top = document.querySelector('header.top');
    if (top) top.after(region);
  }
  let enabled = false, stopped = null, stale = false, timer = null, sequence = 0;
  let control = null, banner = null, staleNote = null, clearControl = null;

  function announce(summary) {
    window.dispatchEvent(new CustomEvent('aq:trading-changed', {detail: {summary, origin: 'shell'}}));
  }
  function apply(summary) {
    if (!summary || typeof summary.emergency_stopped !== 'boolean') return;
    stopped = summary.emergency_stopped;
    stale = false;
    draw();
  }
  function draw() {
    if (!enabled || stopped !== true) {
      const hadFocus = banner && banner.contains(document.activeElement);
      region.replaceChildren();
      banner = staleNote = clearControl = null;
      if (hadFocus && control) control.focus();
      return;
    }
    if (!banner) {
      banner = el('div', null, 'estop-banner');
      const text = el('span');
      text.append(el('strong', 'Emergency stop active'),
        document.createTextNode(' · Paper trading is halted until cleared.'));
      const buttons = el('div', null, 'estop-banner-actions');
      clearControl = AQ.button('Clear Emergency Stop', clear, {variant: 'secondary', icon: 'check'});
      buttons.append(clearControl);
      staleNote = el('span', 'Latest status check failed. Showing the last confirmed state.', 'muted');
      banner.append(AQ.icon('alert'), text, buttons);
      region.replaceChildren(banner);
    }
    if (stale && !staleNote.isConnected) banner.insertBefore(staleNote, banner.lastChild);
    else if (!stale && staleNote.isConnected) staleNote.remove();
  }
  async function sync() {
    if (!enabled) return;
    const version = ++sequence;
    try {
      const summary = await AQ.api('/api/trading/summary');
      if (enabled && version === sequence) apply(summary);
    } catch (_) {
      // Never claim stopped or not stopped without data: keep the last confirmed state.
      if (enabled && version === sequence && stopped !== null) { stale = true; draw(); }
    }
  }
  async function activate() {
    const confirmed = await AQ.dialog({
      title: 'Activate Emergency Stop?',
      body: 'This closes all open paper positions at their current paper price, cancels pending approvals, ' +
        'stops the autonomous runner, and switches to Manual mode. It stays active until you clear it.',
      confirmLabel: 'Activate Emergency Stop', cancelLabel: 'Cancel', danger: true, initialFocus: 'cancel',
    });
    if (!confirmed || !control) return;
    AQ.clearAlert(control);
    let summary;
    try {
      summary = await AQ.busy(control, () => AQ.api('/api/trading/emergency-stop', {}));
    } catch (err) {
      if (control.isConnected) AQ.alertNear(control, err);
      await sync();
      return;
    }
    ++sequence;
    apply(summary);
    AQ.toast('Emergency Stop activated. Paper positions closed, runner stopped, Manual mode set.');
    announce(summary);
  }
  async function clear() {
    const confirmed = await AQ.dialog({
      title: 'Clear Emergency Stop?',
      body: 'BUY and SELL paper signals and the runner controls become available again. ' +
        'The operating mode stays Manual and the autonomous runner stays stopped until you start it.',
      confirmLabel: 'Clear Emergency Stop', cancelLabel: 'Cancel', initialFocus: 'cancel',
    });
    const target = clearControl;
    if (!confirmed || !target || !target.isConnected) return;
    AQ.clearAlert(target);
    let summary;
    try {
      summary = await AQ.busy(target, () => AQ.api('/api/trading/emergency-stop/clear', {}));
    } catch (err) {
      if (target.isConnected) AQ.alertNear(target, err);
      await sync();
      return;
    }
    ++sequence;
    apply(summary);
    // busy() disabled the focused Clear button, so focus fell to <body>; keep it on a stable control.
    const active = document.activeElement;
    if (control && control.isConnected && (!active || active === document.body || !active.isConnected)) control.focus();
    AQ.toast('Emergency Stop cleared. Mode stays Manual.');
    announce(summary);
  }
  // Pages that change paper state announce it; the banner then re-reads the latch.
  window.addEventListener('aq:trading-changed', event => {
    if (!enabled || (event.detail && event.detail.origin === 'shell')) return;
    sync();
  });
  return {
    enable() {
      if (!AQ || !actions) return;
      enabled = true;
      if (!control) {
        control = AQ.button('Emergency Stop', activate, {icon: 'stop', className: 'estop'});
        actions.append(control);
      }
      clearInterval(timer);
      timer = setInterval(sync, POLL_MS);
    },
    disable() {
      enabled = false;
      ++sequence;
      clearInterval(timer);
      timer = null;
      stopped = null;
      stale = false;
      draw();
      if (control) { AQ.clearAlert(control); control.remove(); control = null; }
    },
    sync,
  };
})();
// Environment badges (Requirement 3.4). "Paper trading only" and "Live execution
// disabled" are static markup in index.html, so they show on every page and on the
// login view even before scripts run. The AI inference badge is data-derived: it is
// shown only after GET /api/v1/providers (terminal_inference) or, if that fails,
// GET /api/v1/security (provider_inference) returns a known value, and is removed
// when the state is unknown or the session is locked.
const collapseNavigation = document.querySelector('#collapse-navigation');
collapseNavigation.append(navIcon('menu'));
collapseNavigation.addEventListener('click', () => {
  const collapsed = document.documentElement.classList.toggle('sidebar-collapsed');
  collapseNavigation.setAttribute('aria-expanded', String(!collapsed));
  collapseNavigation.setAttribute('aria-label', collapsed ? 'Expand sidebar' : 'Collapse sidebar');
});
function initPages(focus = false) {
  mobileNav.enable();
  emergency.enable();
  navigation.replaceChildren();
  for (const [id, label] of destinations) navigation.append(navLink(id, label, byId(id)[2]));
  go(byId(location.hash.slice(1)) ? location.hash.slice(1) : current, false, {focus, replace: true});
}
// Hash routing for edited URLs and back/forward entries. Unknown fragments
// (including #content from the skip link) never change the page.
window.addEventListener('hashchange', () => {
  const id = location.hash.slice(1);
  if (!navigation.querySelector('a[data-page]') || !byId(id) || id === current) return;
  go(id);
});
const skipLink = document.querySelector('.skip-link');
if (skipLink) {
  skipLink.addEventListener('click', event => {
    event.preventDefault();
    main.focus();
  });
}
(async () => {
  const fragment = location.hash.slice(1);
  try {
    if (fragment && fragment !== 'content' && !byId(fragment)) {
      history.replaceState(null, '', '/');
      await api('/session', {token:fragment});
    } else await api('/health');
    initPages();
  } catch (err) { loginView(message(err)); }
})();
