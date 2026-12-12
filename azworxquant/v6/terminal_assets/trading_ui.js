'use strict';
/*
 * Trading Workstation view (trading_ui.js).
 *
 * Loaded with <script defer> after ui.js and terminal.js. The router in
 * terminal.js owns navigation (the "Trading Workstation" link, hash #trading)
 * and calls window.AQTradingView.render(parent) with the page body that
 * already holds the page heading. This file injects no navigation control.
 *
 * Rendering rules (CSP `script-src 'self'`, Requirements 2.6, 19.2, 19.4):
 *   - Every element is built with the window.AQ Design_System helpers and
 *     styled only through Design_System classes. No inline style attributes,
 *     no inline event handlers, no HTML string parsing.
 *   - Backend values reach the DOM only through text nodes and attribute
 *     setters (AQ.el, AQ.table, AQ.fmt, AQ.money).
 *
 * Layout: an account strip (PAPER stat tiles), a page toolbar (mode badge,
 * reset), then the .ws-grid areas in DOM order chart, ticket,
 * watchlist, positions, orders, runner, followed by the connectors panel.
 * Controls are built once; refresh() re-reads the backend and redraws only
 * the data-bearing parts, so typed ticket values survive a refresh.
 *
 * Emergency Stop and Clear Emergency Stop are global Application_Shell
 * controls (terminal.js). The shell dispatches a window `aq:trading-changed`
 * event after either changes the latch, and this view refreshes on it.
 */
(function () {
  const AQ = window.AQ;
  if (!AQ) return;
  const {el, button, table, panel, statTile, badge, api, busy, fmt, money} = AQ;

  const RUNNER_POLL_MS = 2000;
  const MODE_NOTES = {
    manual: 'Records a signal for review.',
    'semi-auto': 'Approve pending intents in Orders.',
    autonomous: 'Eligible orders fill on the paper account.',
  };
  const WATCH_POLL_MS = 5000;
  const DEFAULT_INSTRUMENTS = {
    'XAU/USD': {source: 'synthetic', timeframes: [1, 5, 15]},
    'BTC/USDT': {source: 'binance', timeframes: [1]},
  };
  let sequence = 0;
  let activeRoot = null;
  const nextId = prefix => `aq-tw-${prefix}-${++sequence}`;

  // ---------------------------------------------------------------------------
  // Order_Ticket bridge (the setTicket contract for task 9.3).
  //
  // The Order_Ticket builder registers an `apply({symbol, price, provenanceLabel})`
  // handler on this module-scope slot; the Watchlist calls setTicket() to prefill
  // the ticket when an instrument is selected. Until a ticket registers (or if its
  // handler throws), setTicket falls back to the stable input ids `aq-ticket-symbol`
  // and `aq-ticket-price`, so a Watchlist selection still updates the fields built
  // by task 9.1. `price`/`symbol` are left untouched when absent (never fabricated).
  let ticketBridge = null;
  function setTicket(detail) {
    const info = detail || {};
    if (ticketBridge && typeof ticketBridge.apply === 'function') {
      try { ticketBridge.apply(info); return; } catch (_) { /* fall through to id fallback */ }
    }
    const symbolEl = document.getElementById('aq-ticket-symbol');
    if (symbolEl && info.symbol != null) symbolEl.value = String(info.symbol);
    const priceEl = document.getElementById('aq-ticket-price');
    if (priceEl && info.price != null && info.price !== '') priceEl.value = String(info.price);
  }

  /** Resolve a Design_System CSS custom-property colour to a concrete rgb() string for canvas use. */
  function cssColor(name, fallback) {
    try {
      const probe = document.createElement('span');
      probe.style.color = `var(${name})`;
      probe.style.position = 'absolute';
      probe.style.visibility = 'hidden';
      probe.style.pointerEvents = 'none';
      document.body.appendChild(probe);
      const resolved = getComputedStyle(probe).color;
      probe.remove();
      if (resolved) return resolved;
    } catch (_) { /* fall back below */ }
    return fallback;
  }

  // ---------------------------------------------------------------------------
  // Small pure helpers
  // ---------------------------------------------------------------------------
  const PLAIN = /^([+-]?)(\d*)(?:\.(\d*))?$/;
  /** decSign(value) -> 1, -1 or 0 from a decimal string or finite number, without float conversion of strings. */
  function decSign(value) {
    if (typeof value === 'number') return Number.isFinite(value) ? Math.sign(value) : 0;
    const match = typeof value === 'string' ? PLAIN.exec(value.trim()) : null;
    if (!match || !/[1-9]/.test((match[2] || '') + (match[3] || ''))) return 0;
    return match[1] === '-' ? -1 : 1;
  }
  const tone = value => ({1: 'positive', '-1': 'negative'})[decSign(value)] || 'neutral';
  function field(labelText, control, help) {
    const wrap = el('div', null, 'field');
    if (!control.id) control.id = nextId('field');
    wrap.append(el('label', {text: labelText, attrs: {for: control.id}}), control);
    if (help) {
      const helper = el('p', {text: help, className: 'field-help', attrs: {id: `${control.id}-help`}});
      control.setAttribute('aria-describedby', helper.id);
      wrap.append(helper);
    }
    return wrap;
  }

  function textInput(value, attrs = {}) {
    return el('input', {attrs: Object.assign({type: 'text', autocomplete: 'off', spellcheck: 'false', value}, attrs)});
  }

  function select(options, attrs = {}) {
    const node = el('select', {attrs});
    for (const [value, label] of options) node.append(el('option', {text: label, attrs: {value}}));
    return node;
  }

  /** Replace a panel body with nodes and clear any loading/error state block. */
  function fill(section, ...nodes) {
    AQ.panelState(section, 'success');
    section.body.replaceChildren(...nodes.filter(Boolean));
  }

  function sideText(side) {
    const value = String(side || '').toUpperCase();
    const cls = value === 'BUY' ? 'side-buy' : value === 'SELL' ? 'side-sell' : '';
    const node = el('span', null, cls || null);
    if (cls) node.append(AQ.icon(value === 'BUY' ? 'arrow-up' : 'arrow-down', {size: 12}));
    node.append(document.createTextNode(fmt(side)));
    return node;
  }

  function pnlText(value) {
    const sign = decSign(value);
    const node = el('span', null, sign > 0 ? 'pnl-pos' : sign < 0 ? 'pnl-neg' : null);
    if (sign) {
      node.append(AQ.icon(sign > 0 ? 'arrow-up' : 'arrow-down', {size: 12}),
        AQ.srOnly(sign > 0 ? 'Profit: ' : 'Loss: '));
    }
    // Monetary magnitude (money keeps a leading '-'); add '+' for a positive PnL (Req 8.1).
    const text = money(value);
    node.append(document.createTextNode(sign > 0 && text !== '—' ? `+${text}` : text));
    return node;
  }

  // Order status -> Design_System badge tone. Colour is never the only signal: the
  // badge text is the status itself (Req 2.9). Unknown statuses fail to neutral.
  const ORDER_STATUS_TONE = {
    FILLED: 'positive', PENDING_APPROVAL: 'warning', REJECTED: 'danger',
    CANCELLED: 'neutral', EXPIRED: 'neutral', SIGNAL_ONLY: 'info',
  };
  function statusBadge(status) {
    const text = String(status || '').toUpperCase() || '—';
    return badge(text, ORDER_STATUS_TONE[text] || 'neutral');
  }

  // ---------------------------------------------------------------------------
  // View
  // ---------------------------------------------------------------------------
  async function render(parent) {
    const content = document.getElementById('content');
    const root = parent;
    activeRoot = root;
    if (content) content.classList.add('content-wide');
    let pollTimer = null;
    let generation = 0;
    const alive = () => root.isConnected;

    // terminal.js go() replaces #content children without touching its classes
    // and changes the hash through the History API (no hashchange event), so
    // the wide layout is removed when this view's root leaves the document.
    if (content && typeof MutationObserver === 'function') {
      const observer = new MutationObserver(() => {
        if (root.isConnected) return;
        observer.disconnect();
        clearTimeout(pollTimer);
        clearTimeout(watchTimer);
        chartGeneration += 1;
        watchGeneration += 1;
        disposeChart();
        if (ticketBridge === localTicketBridge) ticketBridge = null;
        window.removeEventListener('aq:trading-changed', onTradingChanged);
        if (activeRoot === root) {
          activeRoot = null;
          content.classList.remove('content-wide');
        }
      });
      observer.observe(content, {childList: true});
    }

    // Shared state between refreshes.
    const state = {summary: null, runner: null, ai: null};

    // --- Account strip ---------------------------------------------------------
    const account = el('div', null, 'account-strip');
    account.setAttribute('aria-label', 'Paper account summary');
    account.setAttribute('role', 'group');

    const resetBtn = button('Reset paper account…', () => resetAccount(), {variant: 'secondary', icon: 'refresh'});
    const riskLink = el('a', 'Risk limits', 'inline-link');
    riskLink.href = '#risk';

    // --- Grid areas ------------------------------------------------------------
    const grid = el('div', null, 'ws-grid');
    const chart = panel(grid, 'Price chart', {provenance: 'UNAVAILABLE', id: nextId('chart')});
    chart.classList.add('ws-chart');
    const ticket = panel(grid, 'Order ticket', {id: nextId('ticket')});
    ticket.classList.add('ws-ticket');
    // Watchlist rows carry their own per-instrument Provenance_Labels, so the
    // panel header does not claim a single provenance for the mixed list.
    const watch = panel(grid, 'Watchlist', {id: nextId('watch')});
    watch.classList.add('ws-watchlist');
    const positions = panel(null, 'Open positions', {id: nextId('positions')});
    positions.classList.add('ws-positions');
    const orders = panel(null, 'Orders & intents', {id: nextId('orders')});
    orders.classList.add('ws-orders');
    const runnerPanel = panel(grid, 'Bot controls', {provenance: 'SYNTHETIC', id: nextId('runner')});
    runnerPanel.classList.add('ws-runner');
    const connectors = panel(null, 'Broker & exchange connectors', {id: nextId('connectors')});

    orders.classList.add('ws-orders');
    positions.classList.add('ws-positions');
    const history = panel(null, 'Paper transactions', {id: nextId('transactions')});
    const ledger = el('section', null, 'trading-ledger');
    ledger.setAttribute('aria-label', 'Paper activity');
    const ledgerControls = el('div', null, 'ledger-tabs');
    ledgerControls.setAttribute('role', 'group');
    ledgerControls.setAttribute('aria-label', 'Paper activity views');
    const ledgerViews = [
      ['Positions', positions], ['Orders', orders], ['Transactions', history],
    ].map(([name, section]) => {
      const control = button(name, () => selectLedger(section), {variant: 'ghost'});
      control.setAttribute('aria-controls', section.id);
      ledgerControls.append(control);
      return [control, section];
    });
    function selectLedger(selected) {
      for (const [control, section] of ledgerViews) {
        section.hidden = section !== selected;
        control.setAttribute('aria-pressed', String(section === selected));
      }
    }
    selectLedger(positions);
    ledger.append(ledgerControls, positions, orders, history);
    const accountTools = el('details', null, 'technical-details');
    accountTools.append(el('summary', 'Account tools'), resetBtn, connectors);
    parent.append(account, grid, ledger, accountTools);

    // --- Price chart -----------------------------------------------------------
    // The canvas cannot read CSS variables, so Design_System colour tokens are
    // resolved once to rgb() for the verified chart bundle. Everything else is
    // built from Design_System classes and helpers (CSP `script-src 'self'`).
    const chartColors = {
      surface: cssColor('--surface-2', '#0e1726'),
      muted: cssColor('--text-muted', '#a6b4c9'),
      border: cssColor('--border', '#1f2d43'),
      up: cssColor('--candle-up', '#26a69a'),
      down: cssColor('--candle-down', '#ef5350'),
      positive: cssColor('--positive', '#45d483'),
      negative: cssColor('--negative', '#ff6b78'),
    };
    let chartSymbol = 'XAU/USD';
    let chartTimeframe = 1;
    let chartGeneration = 0;
    let chartHandle = null;
    let candleSeries = null;
    let markersPrimitive = null;
    let latestBar = null;
    let paperMarkers = [];

    const instruments = new Map(Object.entries(DEFAULT_INSTRUMENTS));
    const quotes = new Map();
    const instrumentSelect = select(
      [...instruments.keys()].map(sym => [sym, sym]), {id: nextId('instrument')});
    instrumentSelect.value = chartSymbol;
    const timeframeSelect = select([], {id: nextId('timeframe')});
    const chartSource = select([['market', 'Market candles'], ['paper', 'Paper fills']], {id: nextId('chart-source')});
    const resetRangeBtn = button('Reset range', () => { if (chartHandle) chartHandle.timeScale().fitContent(); },
      {variant: 'ghost', icon: 'refresh'});
    const chartToolbar = el('div', null, 'chart-toolbar');
    chartToolbar.append(field('Instrument', instrumentSelect), field('Series', chartSource), field('Timeframe', timeframeSelect),
      el('span', null, 'spacer'), resetRangeBtn);
    const chartReadout = el('div', null, 'chart-readout');
    const chartFrame = el('div', null, 'chart-frame');
    const chartSummary = el('p', null, 'chart-summary');
    chartSummary.id = nextId('chart-summary');
    chartSummary.setAttribute('role', 'status');
    chart.body.append(chartToolbar, chartReadout, chartFrame, chartSummary);

    /** Replace the chart panel header provenance badge with the loaded series label. */
    function setChartProvenance(label) {
      const fresh = AQ.provenanceBadge(label);
      const existing = chart.header.querySelector('[data-provenance]');
      if (existing) existing.replaceWith(fresh);
      else chart.header.append(fresh);
    }

    function currentProvenance() {
      const badge = chart.header.querySelector('[data-provenance]');
      return badge ? badge.dataset.provenance : 'UNAVAILABLE';
    }

    function syncTimeframeOptions() {
      const frames = instruments.get(chartSymbol).timeframes;
      if (!frames.includes(chartTimeframe)) chartTimeframe = frames[0];
      timeframeSelect.replaceChildren(...frames.map(m => el('option', {text: `${m}m`, attrs: {value: String(m)}})));
      timeframeSelect.value = String(chartTimeframe);
      timeframeSelect.disabled = frames.length <= 1;
    }

    function chartAccessibleName() {
      if (chartSource.value === 'paper') return `${chartSymbol} ${chartTimeframe}m paper execution candlestick chart`;
      const kind = instruments.get(chartSymbol).source === 'synthetic' ? 'synthetic' : 'read-only market';
      return `${chartSymbol} ${chartTimeframe}m candlestick chart, ${kind}`;
    }

    /** Crosshair readout; falls back to the latest bar when the pointer leaves the chart. */
    function renderReadout(bar) {
      chartReadout.replaceChildren();
      if (!bar) {
        chartReadout.append(el('span', 'Hover the chart for the O/H/L/C readout.', 'muted'));
        return;
      }
      for (const [key, value] of [['O', bar.open], ['H', bar.high], ['L', bar.low], ['C', bar.close]]) {
        const cell = el('span', null, 'readout-cell');
        cell.append(el('b', `${key} `), el('span', {text: fmt(value), className: 'readout-value'}));
        chartReadout.append(cell);
      }
      chartReadout.append(el('span', AQ.formatTime(bar.start_utc), 'muted'));
    }

    /** Req 18.8: a short text summary of the chart's latest value and provenance. */
    function renderChartSummary(bar, data) {
      const prov = currentProvenance();
      const latest = chartSource.value === 'paper' ? 'latest fill price' : 'latest close';
      const context = chartSource.value === 'paper' ? 'Paper fill ledger'
        : data?.source === 'synthetic' ? 'Historical synthetic Strategy Lab fixture · latest fixture session · not a live quote'
        : data?.source ? `Read-only candle source: ${data.source}` : 'Candle source unavailable';
      chartSummary.textContent = bar
        ? `${chartSymbol} ${chartTimeframe}m · ${latest} ${fmt(bar.close)} · bucket ${AQ.formatTime(bar.start_utc, 'UTC')} · ${prov} · ${context}.`
        : `${chartSymbol} ${chartTimeframe}m · no closed bars · ${prov} · ${context}.`;
    }

    /** Build both OHLC and markers from the same paper executions and UTC buckets. */
    function paperSeries() {
      const summary = state.summary;
      const orders = summary && Array.isArray(summary.orders) ? summary.orders : [];
      const fills = orders.filter(order => order && order.status === 'FILLED' && order.symbol === chartSymbol)
        .map(order => ({order, stamp: Date.parse(order.filled_utc)}))
        .filter(fill => Number.isFinite(fill.stamp))
        .sort((a, b) => a.stamp - b.stamp);
      const bars = new Map();
      const markers = [];
      const width = chartTimeframe * 60;
      for (const {order, stamp} of fills) {
        const side = String(order.side || '').toUpperCase();
        if (side !== 'BUY' && side !== 'SELL') continue;
        const price = Number(order.price);
        if (!Number.isFinite(price) || price <= 0) continue;
        const time = Math.floor(stamp / (width * 1000)) * width;
        const bar = bars.get(time);
        if (bar) {
          bar.close = order.price;
          if (price > Number(bar.high)) bar.high = order.price;
          if (price < Number(bar.low)) bar.low = order.price;
        } else {
          bars.set(time, {start_utc: new Date(time * 1000).toISOString(),
            open: order.price, high: order.price, low: order.price, close: order.price});
        }
        const buy = side === 'BUY';
        markers.push({time, price, position: 'atPriceMiddle',
          color: buy ? chartColors.positive : chartColors.negative,
          shape: buy ? 'arrowUp' : 'arrowDown', size: 0.7, text: side});
      }
      return {bars: [...bars.values()], markers, provenance: 'PAPER'};
    }

    /** Overlay fill markers (Req 6.8). Records the count on the frame for verification. */
    function syncFillMarkers() {
      const markers = paperMarkers;
      chartFrame.dataset.fillMarkers = String(markers.length);
      const LWC = window.LightweightCharts;
      if (!candleSeries || !LWC) return;
      try {
        if (markersPrimitive && typeof markersPrimitive.setMarkers === 'function') {
          markersPrimitive.setMarkers(markers);
        } else if (typeof LWC.createSeriesMarkers === 'function') {
          markersPrimitive = LWC.createSeriesMarkers(candleSeries, markers);
        } else if (typeof candleSeries.setMarkers === 'function') {
          candleSeries.setMarkers(markers);
        }
      } catch (_) { /* markers are decorative; never break the chart */ }
    }

    function disposeChart() {
      if (chartHandle) { try { chartHandle.remove(); } catch (_) { /* already gone */ } }
      chartHandle = null;
      candleSeries = null;
      markersPrimitive = null;
    }

    function clearFrame() {
      disposeChart();
      chartFrame.replaceChildren();
    }

    function drawCandleChart(bars) {
      // Req 18.8: the chart is an image named for the series and described by the summary.
      const area = el('div', null, 'chart');
      area.setAttribute('role', 'img');
      area.setAttribute('aria-label', chartAccessibleName());
      area.setAttribute('aria-describedby', chartSummary.id);
      chartFrame.append(area);
      const LWC = window.LightweightCharts;
      chartHandle = LWC.createChart(area, {
        autoSize: true,
        layout: {background: {color: chartColors.surface}, textColor: chartColors.muted},
        grid: {vertLines: {color: chartColors.border}, horzLines: {color: chartColors.border}},
        timeScale: {timeVisible: true, borderColor: chartColors.border},
        rightPriceScale: {borderColor: chartColors.border},
      });
      candleSeries = chartHandle.addSeries(LWC.CandlestickSeries, {
        upColor: chartColors.up, downColor: chartColors.down,
        borderUpColor: chartColors.up, borderDownColor: chartColors.down,
        wickUpColor: chartColors.up, wickDownColor: chartColors.down,
      });
      // Keep original Decimal-string bars keyed by time for a faithful crosshair readout.
      const barByTime = new Map();
      for (const bar of bars) {
        const stamp = Math.floor(Date.parse(bar.start_utc) / 1000);
        if (Number.isFinite(stamp)) barByTime.set(stamp, bar);
      }
      const points = [...barByTime.entries()].sort((a, b) => a[0] - b[0]).map(([time, bar]) => ({
        time, open: Number(bar.open), high: Number(bar.high), low: Number(bar.low), close: Number(bar.close),
      }));
      candleSeries.setData(points);
      markersPrimitive = null;
      syncFillMarkers();
      chartHandle.subscribeCrosshairMove(param => {
        const hovered = param && param.time != null ? barByTime.get(param.time) : null;
        renderReadout(hovered || latestBar);
      });
      chartHandle.timeScale().fitContent();
    }

    /** Req 6.7: when the verified bundle is absent, show the most recent bars as a table. */
    function drawCandleTable(bars) {
      const wrap = el('div');
      wrap.append(el('p', 'Interactive charts are unavailable. Showing the most recent closed bars.', 'field-help'));
      table(wrap, ['UTC', 'Open', 'High', 'Low', 'Close'],
        bars.slice(-20).map(bar => [AQ.formatTime(bar.start_utc), fmt(bar.open), fmt(bar.high),
          fmt(bar.low), fmt(bar.close)]),
        {label: `${chartSymbol} ${chartTimeframe}m recent closed bars`});
      chartFrame.append(wrap);
      syncFillMarkers();
    }

    function renderChart(data) {
      clearFrame();
      const bars = Array.isArray(data && data.bars) ? data.bars : [];
      paperMarkers = data.markers || [];
      latestBar = bars.length ? bars[bars.length - 1] : null;
      setChartProvenance(AQ.provenance(data));
      renderReadout(latestBar);
      renderChartSummary(latestBar, data);
      if (!bars.length) {
        const message = chartSource.value === 'paper'
          ? `No timestamped paper fills for ${chartSymbol}.`
          : `No closed bars are available for ${chartSymbol} right now.`;
        AQ.panelState(chartFrame, 'empty', {message});
        chartFrame.dataset.fillMarkers = '0';
        return;
      }
      AQ.panelState(chartFrame, 'success');
      const LWC = window.LightweightCharts;
      if (LWC && typeof LWC.createChart === 'function' && LWC.CandlestickSeries) drawCandleChart(bars);
      else drawCandleTable(bars);
    }

    async function loadChart() {
      const version = ++chartGeneration;
      paperMarkers = [];
      chartFrame.dataset.fillMarkers = '0';
      const cfg = instruments.get(chartSymbol);
      if (!cfg.timeframes.length) {
        clearFrame();
        setChartProvenance('UNAVAILABLE');
        renderReadout(null);
        chartSummary.textContent = '';
        AQ.panelState(chartFrame, 'empty', {message: 'Candles are unavailable for this instrument.'});
        return;
      }
      if (chartSource.value === 'paper') {
        renderChart(paperSeries());
        return;
      }
      clearFrame();
      AQ.panelState(chartFrame, 'loading', {message: `Loading ${chartSymbol} ${chartTimeframe}m candles…`});
      let data;
      try {
        data = await api(`/api/v1/market/candles?source=${encodeURIComponent(cfg.source)}`
          + `&symbol=${encodeURIComponent(chartSymbol)}&timeframe=${chartTimeframe}&limit=200`);
      } catch (err) {
        if (!alive() || version !== chartGeneration) return;
        clearFrame();
        setChartProvenance(cfg.source === 'synthetic' ? 'SYNTHETIC' : 'READ-ONLY MARKET');
        renderReadout(null);
        renderChartSummary(null);
        AQ.panelState(chartFrame, 'error', {error: err, retry: loadChart});
        return;
      }
      if (!alive() || version !== chartGeneration) return;
      renderChart(data);
    }

    chartSource.addEventListener('change', loadChart);
    instrumentSelect.addEventListener('change', () => selectInstrument(instrumentSelect.value));
    timeframeSelect.addEventListener('change', () => {
      const value = Number(timeframeSelect.value);
      chartTimeframe = Number.isFinite(value) ? value : instruments.get(chartSymbol).timeframes[0];
      loadChart();
    });
    syncTimeframeOptions();
    renderReadout(null);
    loadChart();

    // --- Order ticket (static controls) ----------------------------------------
    // Operating_Mode segmented control (Req 7.1, 7.2): a labelled radiogroup
    // followed by a one-line execution behaviour for every mode, visible before
    // the operator picks one (selecting a mode POSTs immediately). modeNote
    // restates the active server mode (Req 7.6, 7.7). Built once; refresh()
    // only updates its value and the BUY/SELL disabled state, so a part-typed
    // ticket is never rebuilt under the operator.
    const MODE_BEHAVIOUR = [
      ['manual', 'Manual', 'records a signal only, with no paper fill.'],
      ['semi-auto', 'Semi-auto', 'creates an order intent that needs your approval.'],
      ['autonomous', 'Autonomous', 'fills immediately on the paper account.'],
    ];
    const modeSegment = AQ.segmented(MODE_BEHAVIOUR.map(([value, label]) => [value, label]),
      'manual', mode => setMode(mode), {label: 'Operating mode'});
    const modeList = el('ul', null, 'mode-list');
    modeList.id = nextId('mode-list');
    for (const [, label, behaviour] of MODE_BEHAVIOUR) {
      const item = el('li');
      item.append(el('b', `${label}: `), document.createTextNode(behaviour));
      modeList.append(item);
    }
    const modeNote = el('p', null, 'field-help');
    modeNote.id = nextId('mode-note');
    modeNote.setAttribute('role', 'status');
    // The per-mode list replaces the segmented single-description region, so the
    // radiogroup is described by the list and the active-mode note instead.
    const modeDescription = modeSegment.querySelector('.segmented-description');
    if (modeDescription) modeDescription.hidden = true;
    const modeGroup = modeSegment.querySelector('[role="radiogroup"]');
    if (modeGroup) modeGroup.setAttribute('aria-describedby', `${modeList.id} ${modeNote.id}`);

    const symbolInput = textInput('XAU/USD', {maxlength: '32', readonly: ''});
    symbolInput.id = 'aq-ticket-symbol';
    const priceInput = textInput('2650.00', {inputmode: 'decimal', maxlength: '32'});
    priceInput.id = 'aq-ticket-price';
    const qtyInput = textInput('0.5', {inputmode: 'decimal', maxlength: '32'});
    qtyInput.id = 'aq-ticket-qty';
    const form = el('div', null, 'form-grid');
    form.append(
      field('Symbol', symbolInput),
      field('Price', priceInput, 'Paper order reference price; not the chart close or a guaranteed fill price.'),
      field('Quantity', qtyInput, 'Positive decimal, for example 0.5.'),
    );
    const buyBtn = button('BUY', event => submitSignal('BUY', event.currentTarget), {variant: 'primary', icon: 'arrow-up'});
    const sellBtn = button('SELL', event => submitSignal('SELL', event.currentTarget), {variant: 'secondary', icon: 'arrow-down'});
    // HOLD records a hold signal; it stays available while Emergency Stop is active.
    const holdBtn = button('HOLD', event => submitSignal('HOLD', event.currentTarget), {variant: 'ghost'});
    const actions = el('div', null, 'form-actions');
    actions.append(buyBtn, sellBtn, holdBtn);
    const stopNote = el('p', 'Emergency Stop is active. Clear Emergency Stop before submitting BUY or SELL.', 'message error');
    stopNote.id = nextId('stop-note');
    stopNote.hidden = true;
    for (const node of [buyBtn, sellBtn]) node.setAttribute('aria-describedby', stopNote.id);
    const resultLine = el('p', null, 'muted');
    resultLine.setAttribute('role', 'status');
    const shortNote = el('p', 'Short selling is disabled. SELL reduces or closes an existing long paper position.', 'field-help');
    const prefillNote = el('p', 'Default synthetic paper ticket reference; not a timestamped market quote.', 'field-help');
    prefillNote.setAttribute('role', 'status');
    const ticketHelp = el('details', null, 'ticket-help');
    ticketHelp.append(el('summary', 'Order rules'), modeList, shortNote);
    const ticketLinks = el('div', null, 'ticket-links');
    ticketLinks.append(ticketHelp, riskLink);
    ticket.body.append(modeSegment, modeNote, form, stopNote, actions, prefillNote, resultLine, ticketLinks);
    buyBtn.classList.add('ticket-buy');
    sellBtn.classList.add('ticket-sell');

    // A price typed by the operator no longer carries the prefilled quote's
    // Provenance_Label (Req 7.10).
    priceInput.addEventListener('input', () => {
      prefillNote.textContent = 'Operator-entered paper reference; no quote timestamp applies.';
    });

    // Register the setTicket bridge consumed by the Watchlist (task 9.2): a
    // Watchlist selection prefills the symbol and the quote price and shows the
    // quote's Provenance_Label next to the ticket (Req 7.10). Input ids stay
    // stable so the id fallback in setTicket() keeps working.
    const localTicketBridge = {
      apply(info) {
        if (info.symbol != null) symbolInput.value = String(info.symbol);
        const hasPrice = info.price != null && info.price !== '';
        if (hasPrice) {
          priceInput.value = String(info.price);
          AQ.clearAlert(priceInput);
          priceInput.removeAttribute('aria-invalid');
        }
        prefillNote.replaceChildren();
        if (info.symbol && info.provenanceLabel) {
          // Never claim a prefill that did not happen: an unavailable quote leaves
          // the price untouched and says so next to its label.
          const lead = hasPrice
            ? `Paper reference prefilled from the ${info.symbol} watchlist quote · source ${fmt(info.source)} · quote time ${info.timestamp ? AQ.formatTime(info.timestamp, 'UTC') : 'unavailable'} · `
            : `${info.symbol} quote unavailable; price not prefilled · `;
          prefillNote.append(document.createTextNode(lead), AQ.provenanceBadge(info.provenanceLabel));
        }
      },
    };
    ticketBridge = localTicketBridge;

    // --- Watchlist -------------------------------------------------------------
    let watchGeneration = 0;
    let watchTimer = null;
    let watchAuto = AQ.loadPrefs().autoRefresh === true;
    let watchObserved = null;
    let selectedSymbol = chartSymbol;

    const watchList = el('div', null, 'watchlist');
    watchList.setAttribute('role', 'group');
    watchList.setAttribute('aria-label', 'Watchlist instruments');
    const watchStatus = el('p', null, 'muted');
    watchStatus.setAttribute('role', 'status');
    const watchPauseBtn = button('Pause refresh', () => toggleWatchAuto(), {variant: 'ghost'});
    function renderWatchPauseButton() {
      watchPauseBtn.replaceChildren(AQ.icon(watchAuto ? 'pause' : 'play', {size: 16}),
        el('span', {text: watchAuto ? 'Pause refresh' : 'Resume refresh', className: 'btn-label'}));
    }
    renderWatchPauseButton();
    const watchControls = el('div', null, 'control-group');
    watchControls.append(watchPauseBtn);
    const search = textInput('', {maxlength: '32'});
    const matches = select([], {id: nextId('watch-matches')});
    const searchStatus = el('p', null, 'muted');
    searchStatus.setAttribute('role', 'status');
    let watchSymbols = null;
    let searchGeneration = 0;
    let catalogRows = [];
    const storageKey = 'aq-trading-watchlist-v1';
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey));
      if (Array.isArray(saved) && saved.length <= 6 && saved.every(s => typeof s === 'string')) watchSymbols = saved;
    } catch (_) { /* Browser storage is optional. */ }
    const currentWatch = () => watchSymbols || Object.keys(DEFAULT_INSTRUMENTS);
    function saveWatch(symbols) {
      watchSymbols = symbols;
      try { localStorage.setItem(storageKey, JSON.stringify(symbols)); } catch (_) { /* Optional storage. */ }
      loadWatchlist();
    }
    async function findInstruments() {
      const query = search.value.trim();
      if (!query) return;
      const generation = ++searchGeneration;
      matches.replaceChildren();
      catalogRows = [];
      searchStatus.textContent = 'Searching instrument catalogs…';
      try {
        const data = await api(`/api/trading/watchlist?q=${encodeURIComponent(query)}`);
        if (!alive() || generation !== searchGeneration) return;
        catalogRows = data.matches || [];
        matches.replaceChildren(...catalogRows.map(row => el('option', {
          text: `${row.symbol} · ${row.source_kind}`, attrs: {value: row.symbol},
        })));
        const unavailable = Object.entries(data.catalog_available || {}).filter(([, available]) => !available)
          .map(([source]) => source === 'mt5' ? 'MT5 demo' : 'Binance');
        searchStatus.textContent = [catalogRows.length ? '' : 'No matching instruments.',
          unavailable.length ? `Catalog unavailable: ${unavailable.join(', ')}.` : ''].filter(Boolean).join(' ');
      } catch (err) {
        if (alive() && generation === searchGeneration) searchStatus.textContent = AQ.errorMessage(err).message;
      }
    }
    function addInstrument() {
      const row = catalogRows.find(result => result.symbol === matches.value);
      if (!row) return;
      const symbols = currentWatch();
      if (!symbols.includes(row.symbol) && symbols.length >= 6) {
        searchStatus.textContent = 'Watchlist limit is six instruments.';
        return;
      }
      instruments.set(row.symbol, {source: row.source_kind, timeframes: row.timeframes});
      syncInstrumentOptions();
      selectInstrument(row.symbol);
      saveWatch(symbols.includes(row.symbol) ? symbols : [...symbols, row.symbol]);
    }
    function removeInstrument() {
      if (!currentWatch().includes(chartSymbol)) return;
      const remaining = currentWatch().filter(symbol => symbol !== chartSymbol);
      saveWatch(remaining);
    }
    search.addEventListener('keydown', event => {
      if (event.key === 'Enter') { event.preventDefault(); findInstruments(); }
    });
    const catalogControls = el('div', null, 'control-group');
    catalogControls.append(button('Search', findInstruments, {variant: 'ghost'}),
      button('Add to watchlist', addInstrument, {variant: 'ghost'}),
      button('Remove selected', removeInstrument, {variant: 'ghost'}));
    const catalog = el('details');
    catalog.append(el('summary', 'Find instruments'), field('Instrument search', search),
      field('Search results', matches), catalogControls, searchStatus);
    watch.body.append(catalog, watchList, watchControls, watchStatus);
    AQ.panelState(watchList, 'loading');

    function markSelectedRow() {
      for (const row of watchList.querySelectorAll('.watch-row')) {
        const label = row.querySelector('.watch-symbol');
        row.setAttribute('aria-pressed', String(!!label && label.textContent === selectedSymbol));
      }
    }

    function watchRow(entry) {
      const symbol = String((entry && entry.symbol) || '');
      const row = el('button', null, 'watch-row');
      row.type = 'button';
      const unavailable = !entry || entry.status === 'unavailable' || entry.price == null;
      const label = AQ.provenance(entry);
      const symbolCell = el('span', symbol, 'watch-symbol');
      const priceCell = el('span', null, 'price');
      const meta = el('span', null, 'watch-meta');
      if (unavailable) {
        priceCell.textContent = '—';
        const mapped = AQ.errorMessage(entry && entry.error);
        meta.append(AQ.provenanceBadge('UNAVAILABLE'), document.createTextNode(` ${mapped.message}`));
        row.setAttribute('aria-label', `${symbol}, unavailable`);
      } else {
        priceCell.textContent = money(entry.price);
        const bits = [entry.source_kind === 'synthetic' ? 'Synthetic quote · not live' : 'Read-only quote',
          `Source ${fmt(entry.source)}`];
        if (entry.bid != null) bits.push(`Bid ${fmt(entry.bid)}`);
        if (entry.ask != null) bits.push(`Ask ${fmt(entry.ask)}`);
        bits.push(`Quote time ${entry.timestamp_utc ? AQ.formatTime(entry.timestamp_utc, 'UTC') : 'unavailable'}`);
        meta.append(AQ.provenanceBadge(label), document.createTextNode(` ${bits.join(' · ')}`));
        row.setAttribute('aria-label', `${symbol}, ${money(entry.price)}, ${label}`);
      }
      row.append(symbolCell, priceCell, meta);
      row.setAttribute('aria-pressed', String(symbol === selectedSymbol));
      row.addEventListener('click', () => selectInstrument(symbol));
      return row;
    }

    function syncInstrumentOptions() {
      instrumentSelect.replaceChildren(...[...instruments.keys()].map(symbol => el('option', {
        text: symbol, attrs: {value: symbol},
      })));
      instrumentSelect.value = chartSymbol;
    }

    function selectInstrument(symbol) {
      if (!instruments.has(symbol)) return;
      const entry = quotes.get(symbol);
      const changed = chartSymbol !== symbol;
      selectedSymbol = symbol;
      markSelectedRow();
      if (changed) priceInput.value = '';
      const price = entry && entry.status !== 'unavailable' && entry.price != null ? String(entry.price) : undefined;
      setTicket({symbol, price, provenanceLabel: AQ.provenance(entry),
        source: entry?.source, timestamp: entry?.timestamp_utc});
      chartSymbol = symbol;
      instrumentSelect.value = symbol;
      syncTimeframeOptions();
      loadChart();
      syncSelectionControls();
    }

    function updateWatchStatus() {
      const when = watchObserved ? `Updated ${AQ.formatTime(watchObserved)}` : 'Not updated yet';
      watchStatus.textContent = `${when} · auto-refresh ${watchAuto ? 'on (every 5s)' : 'paused'}.`;
    }

    function renderWatchlist(data) {
      const rows = Array.isArray(data && data.instruments) ? data.instruments : [];
      watchObserved = data && data.observed_utc;
      quotes.clear();
      const previousFrames = instruments.get(chartSymbol).timeframes.join(',');
      for (const row of rows) {
        quotes.set(row.symbol, row);
        if (Array.isArray(row.timeframes)) {
          instruments.set(row.symbol, {source: row.source_kind, timeframes: row.timeframes});
        }
      }
      syncInstrumentOptions();
      if (instruments.get(chartSymbol).timeframes.join(',') !== previousFrames) {
        syncTimeframeOptions();
        loadChart();
      }
      if (!rows.length) {
        AQ.panelState(watchList, 'empty', {message: 'No instruments are configured.'});
        updateWatchStatus();
        return;
      }
      AQ.panelState(watchList, 'success');
      watchList.replaceChildren(...rows.map(watchRow));
      markSelectedRow();
      updateWatchStatus();
    }

    function scheduleWatch() {
      clearTimeout(watchTimer);
      if (!alive() || !watchAuto) return;
      watchTimer = setTimeout(() => { if (alive()) loadWatchlist().catch(() => {}); }, WATCH_POLL_MS);
    }

    async function loadWatchlist() {
      const version = ++watchGeneration;
      try {
        const query = watchSymbols === null ? '' : `?symbols=${encodeURIComponent(watchSymbols.join(','))}`;
        const data = await api('/api/trading/watchlist' + query);
        if (!alive() || version !== watchGeneration) return;
        renderWatchlist(data);
      } catch (err) {
        if (!alive() || version !== watchGeneration) return;
        AQ.panelState(watchList, 'error', {error: err, retry: loadWatchlist});
        updateWatchStatus();
      } finally {
        scheduleWatch();
      }
    }

    function toggleWatchAuto() {
      watchAuto = !watchAuto;
      renderWatchPauseButton();
      if (watchAuto) loadWatchlist().catch(() => {});
      else { clearTimeout(watchTimer); updateWatchStatus(); }
    }

    loadWatchlist();

    // --- Runner (static controls) ----------------------------------------------
    const feedSelect = select([['synthetic', 'Synthetic deterministic fixture']], {id: nextId('feed')});
    const decisionSelect = select([
      ['deterministic', 'Deterministic S2'],
      ['ai', 'AI proposal (one attempt)'],
    ], {id: nextId('decision')});
    const decisionField = field('Decision source', decisionSelect);
    const decisionNote = el('p', null, 'field-help');
    decisionNote.id = nextId('decision-note');
    decisionSelect.setAttribute('aria-describedby', decisionNote.id);
    decisionField.append(decisionNote);
    const runnerFields = el('div', null, 'form-grid');
    const runnerInstrument = el('p', null, 'field-help');
    runnerFields.append(
      field('Runner feed', feedSelect, 'SYNTHETIC feed only. Forward paper trading on external feeds is not admitted.'),
      decisionField,
      runnerInstrument,
    );
    const startBtn = button('Start Runner', event => startRunner(event.currentTarget), {variant: 'primary', icon: 'play'});
    startBtn.id = 'aq-auto-start';
    decisionSelect.addEventListener('change', syncSelectionControls);
    const stepBtn = button('Deterministic Step', event => stepRunner(event.currentTarget), {variant: 'secondary', icon: 'step'});
    stepBtn.id = 'aq-auto-step';
    const pauseBtn = button('Pause', event => runnerAction(event.currentTarget, 'pause', 'Runner paused.'),
      {variant: 'secondary', icon: 'pause'});
    pauseBtn.id = 'aq-auto-pause';
    const resumeBtn = button('Resume', event => runnerAction(event.currentTarget, 'resume', 'Runner resumed.'),
      {variant: 'secondary', icon: 'play'});
    resumeBtn.id = 'aq-auto-resume';
    const stopRunnerBtn = button('Stop Runner', event => runnerAction(event.currentTarget, 'stop', 'Runner stopped.'),
      {variant: 'secondary', icon: 'stop'});
    stopRunnerBtn.id = 'aq-auto-stop';
    const runnerControls = el('div', null, 'control-group');
    runnerControls.append(startBtn, stepBtn, pauseBtn, resumeBtn, stopRunnerBtn);
    const runnerStatus = el('div');
    runnerStatus.setAttribute('aria-live', 'polite');
    // Decision history (Req 9.5): a sub-section with its own `.body` so
    // AQ.panelState / fill() swap only the table, not the heading.
    const runnerHistory = el('div', null, 'ws-runner-history');
    runnerHistory.body = el('div');
    runnerHistory.append(el('h3', 'Runner decision history'), runnerHistory.body);
    const decisionPanel = panel(null, 'Decision', {id: nextId('decision-panel')});
    decisionPanel.body.setAttribute('aria-live', 'polite');
    watch.after(decisionPanel);
    decisionPanel.classList.add('ws-decision');
    const runnerDetails = el('details', null, 'runner-details');
    const runnerInfo = el('p', null, 'muted');
    runnerDetails.append(el('summary', 'Bot settings and history'), runnerFields, runnerInfo, runnerHistory);
    runnerPanel.body.append(runnerControls, runnerStatus, runnerDetails);

    // Loading states until the first refresh lands.
    for (const section of [positions, orders, history, connectors, runnerHistory, decisionPanel]) AQ.panelState(section, 'loading');
    AQ.panelState(runnerStatus, 'loading');

    // -------------------------------------------------------------------------
    // Data refresh
    // -------------------------------------------------------------------------
    async function refresh() {
      const version = ++generation;
      const [summary, conn, runner, ai] = await Promise.allSettled([
        api('/api/trading/summary'),
        api('/api/trading/connectors'),
        api('/api/trading/autonomous/status'),
        api('/api/trading/ai-status'),
      ]);
      if (!alive() || version !== generation) return;
      if (summary.status === 'fulfilled') drawSummary(summary.value);
      else drawSummaryError(summary.reason);
      if (conn.status === 'fulfilled') drawConnectors(conn.value);
      else AQ.panelState(connectors, 'error', {error: conn.reason, retry: refresh});
      if (runner.status === 'fulfilled' && ai.status === 'fulfilled') drawRunner(runner.value, ai.value);
      else {
        const error = runner.reason || ai.reason;
        AQ.panelState(runnerStatus, 'error', {error, retry: refresh});
        AQ.panelState(decisionPanel, 'error', {error, retry: refresh});
      }
      if (runner.status === 'fulfilled') {
        // Keep polling keyed to the runner state even when ai-status failed (Req 9.6).
        state.runner = runner.value;
        drawRunnerHistory(runner.value);
      } else AQ.panelState(runnerHistory, 'error', {error: runner.reason, retry: refresh});
      schedulePoll();
    }

    function schedulePoll() {
      clearTimeout(pollTimer);
      if (!alive() || !state.runner || !['running', 'stopping'].includes(state.runner.state)) return;
      pollTimer = setTimeout(() => { if (alive()) refresh().catch(() => {}); }, RUNNER_POLL_MS);
    }

    function drawSummary(summary) {
      state.summary = summary;
      const mode = String(summary.operating_mode || '');
      const stopped = summary.emergency_stopped === true;
      // Reflect the server mode without clobbering an in-progress keyboard
      // selection inside the segmented group.
      if (!modeSegment.contains(document.activeElement)) modeSegment.setValue(mode);
      modeNote.textContent = MODE_NOTES[mode] || 'The operating mode is unavailable.';
      stopNote.hidden = !stopped;
      syncSelectionControls();

      const open = Array.isArray(summary.open_positions) ? summary.open_positions : [];
      const orderRows = Array.isArray(summary.orders) ? summary.orders : [];
      const unrealized = AQ.portfolio.sumDecimal(open.map(position => position.unrealized_pnl));
      account.replaceChildren(
        statTile('Cash balance', money(summary.cash_balance)),
        statTile('Equity', money(summary.equity)),
        statTile('Realized PnL', money(summary.realized_pnl), {tone: tone(summary.realized_pnl)}),
        statTile('Unrealized PnL', money(unrealized), {tone: tone(unrealized)}),
      );
      drawPositions(open);
      drawOrders(orderRows);
      drawTransactions(orderRows);
      if (chartSource.value === 'paper') {
        const series = paperSeries();
        if (JSON.stringify(series.markers) !== JSON.stringify(paperMarkers)) renderChart(series);
      }
    }

    function drawSummaryError(error) {
      const {message} = AQ.errorMessage(error);
      // role="alert" error with the raw code as secondary text and a Retry (Req 4.3, 4.8).
      account.replaceChildren();
      AQ.panelState(account, 'error', {error, message: `Paper account unavailable. ${message}`, retry: refresh});
      AQ.panelState(positions, 'error', {error, retry: refresh});
      AQ.panelState(orders, 'error', {error, retry: refresh});
      AQ.panelState(history, 'error', {error, retry: refresh});
    }

    function drawPositions(rows) {
      if (!rows.length) {
        AQ.panelState(positions, 'empty', {message: 'No open positions'});
        return;
      }
      const wrap = el('div');
      table(wrap, ['Symbol', 'Side', 'Quantity', 'Entry price', 'Current price', 'Unrealized PnL', 'Stop loss',
        'Take profit', 'Strategy', 'Open time', 'Action'], rows.map(p => [
        fmt(p.symbol), sideText(p.side), fmt(p.qty), money(p.entry_price), money(p.current_price),
        pnlText(p.unrealized_pnl), fmt(p.stop_loss), fmt(p.take_profit), fmt(p.strategy),
        AQ.formatTime(p.opened_utc),
        button('Close Position', event => closePosition(event.currentTarget, p), {variant: 'secondary'}),
      ]), {label: 'Open paper positions'});
      fill(positions, wrap);
    }

    function drawOrders(rows) {
      if (!rows.length) {
        AQ.panelState(orders, 'empty', {message: 'No paper orders or intents yet.'});
        return;
      }
      const wrap = el('div');
      table(wrap, ['Time', 'Symbol', 'Side', 'Quantity', 'Price', 'Fee', 'Strategy', 'Status', 'Reason', 'Action'],
        rows.map(o => [
          AQ.formatTime(o.created_utc), fmt(o.symbol), sideText(o.side), fmt(o.qty), money(o.price), money(o.fee),
          fmt(o.strategy), statusBadge(o.status), fmt(o.reason),
          o.status === 'PENDING_APPROVAL'
            ? button('Approve', event => approveOrder(event.currentTarget, o.order_id), {variant: 'primary'})
            : '—',
        ]), {label: 'Paper orders and intents'});
      fill(orders, wrap);
    }

    function drawTransactions(rows) {
      const fills = rows.filter(order => order.status === 'FILLED');
      if (!fills.length) {
        AQ.panelState(history, 'empty', {message: 'No simulated fills yet.'});
        return;
      }
      fill(history);
      table(history.body, ['Time', 'Instrument', 'Side', 'Quantity', 'Fill price', 'Fee'],
        fills.map(order => [AQ.formatTime(order.created_utc), fmt(order.symbol), sideText(order.side),
          fmt(order.qty), money(order.price), money(order.fee)]), {label: 'Paper transactions'});
    }

    function drawConnectors(data) {
      const rows = Array.isArray(data && data.connectors) ? data.connectors : [];
      if (!rows.length) {
        AQ.panelState(connectors, 'empty', {message: 'No connectors are configured.'});
        return;
      }
      const wrap = el('div');
      wrap.append(el('p', 'Live execution is disabled for every connector. Configure connectors on the Connections page.',
        'field-help'));
      table(wrap, ['Connector', 'Mode', 'Provenance', 'Status', 'Detail'], rows.map(c => [
        fmt(c.name), fmt(c.mode), AQ.provenanceBadge(AQ.provenance({mode: c.mode, source: c.name})),
        c.connected === true ? 'Connected' : 'Not connected', fmt(c.status_text),
      ]), {label: 'Broker and exchange connectors'});
      fill(connectors, wrap);
      // Connectors reporting connected: false get a disconnected state that states each
      // reported reason and links to the Connections page (Req 4.4).
      const offline = rows.filter(c => c && c.connected !== true);
      if (offline.length) {
        const note = el('div', null, 'connectors-disconnected');
        wrap.append(note);
        const reasons = offline.map(c => `${fmt(c.name)}: ${fmt(c.status_text)}`).join(' · ');
        AQ.panelState(note, 'disconnected', {message: `Not connected · ${reasons}`});
      }
    }

    function syncSelectionControls() {
      const readOnly = instruments.get(chartSymbol).source === 'mt5';
      const latched = Boolean(state.summary && state.summary.emergency_stopped === true);
      buyBtn.disabled = readOnly || latched;
      sellBtn.disabled = readOnly || latched;
      holdBtn.disabled = readOnly;
      const eligible = chartSymbol === 'XAU/USD';
      const stopped = state.runner && state.runner.state === 'stopped';
      const aiSelected = decisionSelect.value === 'ai';
      const startUnavailable = aiSelected ? state.ai?.attempt_available !== true
        : state.runner?.tick_budget_exhausted === true;
      startBtn.disabled = !eligible || !stopped || latched || startUnavailable;
      stepBtn.disabled = !eligible || !stopped || latched;
      const active = state.runner && ['running', 'paused'].includes(state.runner.state);
      runnerInstrument.textContent = active ? `Runner instrument: ${state.runner.symbol || 'XAU/USD'} synthetic.`
        : eligible ? 'Runner instrument: XAU/USD synthetic.'
        : `${chartSymbol} is outside the synthetic runner scope. Select XAU/USD to start or step.`;
    }

    function drawRunner(runner, ai) {
      state.runner = runner;
      state.ai = ai;
      const runState = String(runner.state || '');
      // Enable only the controls the backend accepts in this state (Req 9.3):
      // start and step require `stopped` (both 409 runner_busy otherwise, and
      // start also refuses while the Emergency Stop latch is set); pause needs
      // `running`, resume needs `paused`, stop needs a running or paused runner.
      pauseBtn.disabled = runState !== 'running';
      resumeBtn.disabled = runState !== 'paused';
      stopRunnerBtn.disabled = runState !== 'running' && runState !== 'paused';

      const aiOption = decisionSelect.querySelector('option[value="ai"]');
      const available = ai.attempt_available === true;
      aiOption.disabled = !available;
      if (!available && decisionSelect.value === 'ai') decisionSelect.value = 'deterministic';
      syncSelectionControls();
      let reason = 'One external AI proposal is available for this session.';
      if (!available) {
        if (ai.connected !== true) reason = 'AI proposal unavailable: the AI gateway is not connected.';
        else if (ai.free_only !== true) reason = 'AI proposal unavailable: a free-tier gateway is required.';
        else reason = 'AI proposal unavailable: the one AI attempt for this session is used.';
      }
      decisionNote.textContent = reason;

      AQ.panelState(runnerStatus, 'success');
      runnerStatus.replaceChildren(el('p', runState ? runState[0].toUpperCase() + runState.slice(1) : 'Unavailable',
        'runner-state'));
      runnerInfo.textContent = [fmt(runner.symbol), fmt(runner.strategy), `Qty ${fmt(runner.qty)}`,
        `Interval ${fmt(runner.interval_seconds)} s`, `Ticks: ${fmt(runner.ticks_processed)} · Background cap: ${fmt(runner.max_ticks)}`].join(' · ');
      if (runner.tick_budget_exhausted === true) runnerStatus.append(el('p',
        'Deterministic runner tick budget exhausted. Single-step controls remain subject to their own limits.', 'message error'));
      if (runner.last_error) runnerStatus.append(el('p', runner.last_error, 'message error'));

      const last = ai.last_ai_step || runner.last_decision;
      fill(decisionPanel);
      if (!last) {
        decisionPanel.body.append(el('p', 'No decision yet.', 'muted'));
      } else {
        const execution = last.execution || {};
        decisionPanel.body.append(
          el('strong', `${fmt(last.decision)} · ${fmt(last.symbol)}`),
          el('p', [last.decision_source, last.model].filter(Boolean).join(' · '), 'muted'),
          el('p', last.reason || execution.reason || 'Reason unavailable.'),
        );
        if (Number.isFinite(last.confidence) && last.confidence >= 0 && last.confidence <= 1) {
          const confidence = new Intl.NumberFormat(undefined, {style: 'percent', maximumFractionDigits: 1});
          decisionPanel.body.append(el('p', `Confidence: ${confidence.format(last.confidence)}`));
        }
        if (execution.status) decisionPanel.body.append(el('p', `Paper outcome: ${fmt(execution.status)}`, 'muted'));
      }
      if (!ai.connected) {
        const link = el('a', 'AI gateway offline', 'inline-link');
        link.href = '#connections';
        decisionPanel.body.append(link);
      }
    }

    // Runner decision history (Req 9.5), newest first as the runner returns it.
    // Values reach the DOM only as text through AQ.table / statusBadge.
    function drawRunnerHistory(runner) {
      const rows = Array.isArray(runner && runner.history) ? runner.history : [];
      if (!rows.length) {
        AQ.panelState(runnerHistory, 'empty', {message: 'No runner decisions yet.'});
        return;
      }
      const wrap = el('div');
      table(wrap, ['Time', 'Symbol', 'Price', 'Source', 'Decision', 'Reason', 'Decision source', 'Execution status'],
        rows.map(r => {
          const exec = (r && r.execution) || {};
          const status = el('span');
          status.append(statusBadge(exec.status));
          if (exec.reason) status.append(document.createTextNode(` ${fmt(exec.reason)}`));
          return [AQ.formatTime(r.utc), fmt(r.symbol), money(r.price), fmt(r.source), sideText(r.decision),
            fmt(r.reason), fmt(r.decision_source), status];
        }), {label: 'Runner decision history'});
      fill(runnerHistory, wrap);
    }

    // -------------------------------------------------------------------------
    // Actions. Each disables its control while pending (AQ.busy), reports
    // failure next to the control (AQ.alertNear) and success through a toast,
    // then re-reads the backend.
    // -------------------------------------------------------------------------
    // `anchor` receives the failure alert; table-row buttons pass their panel
    // header because refresh() rebuilds the table rows.
    async function act(control, request, success, anchor = control) {
      AQ.clearAlert(anchor);
      let outcome;
      try {
        outcome = await busy(control, request);
      } catch (err) {
        if (anchor.isConnected) AQ.alertNear(anchor, err);
        await refresh();
        return undefined;
      }
      const text = typeof success === 'function' ? success(outcome) : success;
      if (text) AQ.toast(text);
      await refresh();
      return outcome;
    }

    // Operating_Mode change (Req 7.2): POST the new mode, disable the segmented
    // options while pending (Req 4.7), then reflect the mode the Paper_Engine
    // returns via refresh(). Failure is reported next to the control and the
    // selection reverts to the server mode on the following refresh.
    function setMode(mode) {
      AQ.clearAlert(modeSegment);
      const radios = [...modeSegment.querySelectorAll('.segmented-option')];
      const restore = radios.map(node => node.disabled);
      for (const node of radios) node.disabled = true;
      modeSegment.setAttribute('aria-busy', 'true');
      const done = () => {
        modeSegment.removeAttribute('aria-busy');
        radios.forEach((node, index) => { node.disabled = restore[index]; });
      };
      // After the POST settles the segmented value always mirrors the server
      // mode (the engine's returned mode, or the last read mode on failure),
      // even while focus is inside the group: drawSummary skips setValue then
      // to avoid fighting keyboard navigation.
      const revertToServer = () => {
        const serverMode = state.summary && state.summary.operating_mode;
        if (serverMode) modeSegment.setValue(String(serverMode));
      };
      return api('/api/trading/mode', {mode}).then(async result => {
        const applied = result && result.operating_mode ? String(result.operating_mode) : mode;
        AQ.toast(`Operating mode set to ${applied}.`);
        await refresh();
        modeSegment.setValue(applied);
      }, async err => {
        if (modeSegment.isConnected) AQ.alertNear(modeSegment, err);
        await refresh();
        revertToServer();
      }).finally(done);
    }

    function submitSignal(decision, control) {
      if (instruments.get(chartSymbol).source === 'mt5') return undefined;
      // Client decimal gate (Req 7.5): the same acceptance rule as the
      // Paper_Engine, checked before any request. Errors sit below each field.
      const checks = [
        [priceInput, 'Enter the price as a positive decimal, for example 2650.00.'],
        [qtyInput, 'Enter the quantity as a positive decimal, for example 0.5.'],
      ];
      let firstInvalid = null;
      for (const [input, message] of checks) {
        AQ.clearAlert(input);
        if (AQ.validTicketNumber(input.value)) {
          input.removeAttribute('aria-invalid');
          continue;
        }
        input.setAttribute('aria-invalid', 'true');
        AQ.alertNear(input, message);
        if (!firstInvalid) firstInvalid = input;
      }
      if (firstInvalid) {
        resultLine.textContent = `${decision} not sent: correct the field errors above.`;
        firstInvalid.focus();
        return undefined;
      }
      resultLine.textContent = '';
      return act(control, () => api('/api/trading/signal', {
        symbol: symbolInput.value,
        decision,
        price: priceInput.value,
        qty: qtyInput.value,
        strategy: 'S2',
        reason: 'Operator/Workstation signal',
      }), outcome => {
        const result = (outcome && outcome.result) || {};
        resultLine.textContent = `Last ${decision} result: ${fmt(result.status)}${result.reason ? ` · ${result.reason}` : ''}`;
        return `${decision} signal submitted: ${fmt(result.status)}.`;
      });
    }

    // Close is destructive, so it confirms in a danger dialog (default focus on
    // Cancel) before the POST (Req 8.2). The confirm button name "Close position"
    // differs in case from the row button "Close Position": Playwright exact
    // matches are case-sensitive, so the two are distinct controls. The failure
    // alert anchors on the panel header because refresh() rebuilds the row.
    async function closePosition(control, position) {
      const confirmed = await AQ.dialog({
        title: 'Close position?',
        body: `This closes ${fmt(position.symbol)} ${fmt(position.side)} ${fmt(position.qty)} on paper `
          + 'at the current paper price.',
        confirmLabel: 'Close position',
        cancelLabel: 'Cancel',
        danger: true,
        initialFocus: 'cancel',
      });
      if (!confirmed) return undefined;
      return act(control, () => api(`/api/trading/positions/${encodeURIComponent(position.position_id)}/close`, {}),
        outcome => `Close request: ${fmt(outcome && outcome.result && outcome.result.status)}.`, positions.header);
    }

    function approveOrder(control, orderId) {
      return act(control, () => api('/api/trading/approve', {order_id: orderId}),
        outcome => `Approval: ${fmt(outcome && outcome.result && outcome.result.status)}.`, orders.header);
    }

    // Reset confirms in a danger dialog that also lets the operator choose the
    // starting balance (Req 8.6). The balance is validated with the same client
    // decimal gate as the Order_Ticket; an invalid value keeps the dialog open
    // with an inline error. A `runner_busy` 409 is reported next to the reset
    // button through AQ.errorMessage ("Stop the autonomous runner first.", Req 8.7).
    async function resetAccount() {
      const balanceInput = textInput('10000.00', {inputmode: 'decimal', maxlength: '32'});
      balanceInput.id = nextId('reset-balance');
      const body = el('div');
      body.append(
        el('p', 'This closes the paper history and starts a new paper account with the balance below.'),
        field('Starting balance', balanceInput, 'Positive decimal, for example 10000.00.'),
      );
      const confirmed = await AQ.dialog({
        title: 'Reset paper account?',
        body,
        confirmLabel: 'Reset paper account',
        cancelLabel: 'Cancel',
        danger: true,
        initialFocus: 'cancel',
        onConfirm() {
          AQ.clearAlert(balanceInput);
          if (!AQ.validTicketNumber(balanceInput.value)) {
            AQ.alertNear(balanceInput, 'Enter the starting balance as a positive decimal, for example 10000.00.');
            return false;
          }
          return true;
        },
      });
      if (!confirmed) return undefined;
      const startingBalance = balanceInput.value;
      return act(resetBtn, () => api('/api/trading/reset', {starting_balance: startingBalance}),
        `Paper account reset to ${money(startingBalance)}.`);
    }

    function startRunner(control) {
      if (chartSymbol !== 'XAU/USD') return undefined;
      AQ.clearAlert(qtyInput);
      if (!AQ.validTicketNumber(qtyInput.value || '0.5')) {
        AQ.alertNear(qtyInput, 'Enter the quantity as a positive decimal, for example 0.5.');
        return undefined;
      }
      return act(control, () => api('/api/trading/autonomous/start', {
        symbol: chartSymbol,
        strategy: 'S2',
        qty: qtyInput.value || '0.5',
        feed_source: feedSelect.value,
        decision_mode: decisionSelect.value,
      }), outcome => {
        if (outcome && outcome.step) return 'AI proposal step completed.';
        return outcome && outcome.state === 'running' ? 'Runner started.' : '';
      });
    }

    // One deterministic S2 observation while the runner is stopped (Req 9.2);
    // the button is disabled in every other state (Req 9.3).
    function stepRunner(control) {
      if (chartSymbol !== 'XAU/USD') return undefined;
      return act(control, () => api('/api/trading/autonomous/step', {}), outcome => {
        const step = (outcome && outcome.step) || {};
        return `Deterministic step: ${fmt(step.decision)} · ${fmt(step.execution && step.execution.status)}.`;
      });
    }

    function runnerAction(control, action, success) {
      return act(control, () => api(`/api/trading/autonomous/${action}`, {}), success);
    }

    // The global Emergency Stop controls change the latch outside this view.
    function onTradingChanged() {
      if (!alive()) {
        window.removeEventListener('aq:trading-changed', onTradingChanged);
        return;
      }
      refresh().catch(() => {});
    }

    window.addEventListener('aq:trading-changed', onTradingChanged);
    await refresh();
  }

  if (!Object.prototype.hasOwnProperty.call(window, 'AQTradingView')) {
    Object.defineProperty(window, 'AQTradingView', {
      value: Object.freeze({render}),
      writable: false, enumerable: true, configurable: false,
    });
  }
})();
