'use strict';
/*
 * AzworxQuant Design_System runtime (ui.js).
 *
 * Loaded with <script defer> before terminal.js. Everything is wrapped in an
 * IIFE and exported only as the frozen global `window.AQ`, so the classic
 * top-level functions in terminal.js (el, button, table, panel, cards, api)
 * are never clobbered.
 *
 * Rendering rules (CSP `script-src 'self'`, Requirement 19.2/19.4):
 *   - Values reach the DOM only through textContent, text nodes, or
 *     setAttribute. No HTML string parsing APIs are used anywhere in this file.
 *   - SVG is built with document.createElementNS.
 *   - Attribute names starting with "on" and javascript: URLs are rejected.
 *   - No eval and no Function constructor.
 */
(function () {
  const SVG_NS = 'http://www.w3.org/2000/svg';
  let sequence = 0;
  const uid = prefix => `aq-${prefix}-${++sequence}`;

  // ---------------------------------------------------------------------------
  // Icon registry: original 24x24 stroke icons (stroke=currentColor, 1.75,
  // round caps/joins, no fill). Each entry is a list of shapes: a string is a
  // path `d`; an array is [tagName, attributes].
  // ---------------------------------------------------------------------------
  const r = (x, y, w, h, rx = 1.5) => ['rect', {x, y, width: w, height: h, rx}];
  const c = (cx, cy, radius) => ['circle', {cx, cy, r: radius}];
  const ICONS = {
    overview: [r(3, 3, 7, 7), r(14, 3, 7, 7), r(3, 14, 7, 7), r(14, 14, 7, 7)],
    workspace: ['M12 3l9 5-9 5-9-5z', 'M3 13l9 5 9-5', 'M3 17.5l9 5 9-5'],
    trading: ['M7 3v4', r(5, 7, 4, 8, 1), 'M7 15v6', 'M17 3v6', r(15, 9, 4, 7, 1), 'M17 16v5'],
    intelligence: ['M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z',
      'M19 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z'],
    portfolio: [r(3, 7, 18, 13, 2), 'M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2', 'M3 13h18'],
    strategy: ['M9 3h6', 'M10 3v6l-5.5 9.5A1.7 1.7 0 0 0 6 21h12a1.7 1.7 0 0 0 1.5-2.5L14 9V3', 'M7.5 15h9'],
    backtest: ['M3 12a9 9 0 1 0 2.6-6.4', 'M3 4v5h5', 'M12 7v5l3 2'],
    data: [['ellipse', {cx: 12, cy: 5, rx: 8, ry: 3}], 'M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5',
      'M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3'],
    connections: ['M9 2v5', 'M15 2v5', 'M6 7h12v4a6 6 0 0 1-12 0z', 'M12 17v5'],
    settings: ['M4 6h9', 'M17 6h3', c(15, 6, 2), 'M4 12h3', 'M11 12h9', c(9, 12, 2),
      'M4 18h11', 'M19 18h1', c(17, 18, 2)],
    security: ['M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z', 'M9 12l2 2 4-4'],
    macro: [c(12, 12, 9), 'M3 12h18', 'M12 3a14 14 0 0 1 0 18', 'M12 3a14 14 0 0 0 0 18'],
    calendar: [r(3, 5, 18, 16, 2), 'M3 10h18', 'M8 3v4', 'M16 3v4'],
    forecast: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'],
    council: [c(9, 8, 3.5), 'M2.5 20a6.5 6.5 0 0 1 13 0', 'M16 4.5a3.5 3.5 0 0 1 0 7', 'M18 14a6.5 6.5 0 0 1 3.5 6'],
    orchestrator: [r(3, 3, 6, 6), r(15, 15, 6, 6), 'M9 6h6a3 3 0 0 1 3 3v6', 'M6 9v6a3 3 0 0 0 3 3h6'],
    market: ['M4 20h16', 'M7 16v-5', 'M12 16V6', 'M17 16V8'],
    history: [c(12, 12, 9), 'M12 7v5l3 2'],
    providers: [r(6, 6, 12, 12, 2), r(9.5, 9.5, 5, 5, 0.5), 'M9 2v4', 'M15 2v4', 'M9 18v4', 'M15 18v4',
      'M2 9h4', 'M2 15h4', 'M18 9h4', 'M18 15h4'],
    menu: ['M4 6h16', 'M4 12h16', 'M4 18h16'],
    close: ['M6 6l12 12', 'M18 6L6 18'],
    stop: ['M8.2 3h7.6L21 8.2v7.6L15.8 21H8.2L3 15.8V8.2z', r(9, 9, 6, 6, 0.5)],
    alert: ['M10.3 4.3a2 2 0 0 1 3.4 0l7.9 13.7A2 2 0 0 1 19.9 21H4.1a2 2 0 0 1-1.7-3z', 'M12 9v5', 'M12 17.5v.01'],
    check: ['M5 12.5l4.5 4.5L19 7.5'],
    info: [c(12, 12, 9), 'M12 11v5', 'M12 8v.01'],
    refresh: ['M20 11a8 8 0 0 0-14.3-4.9L4 8', 'M4 3v5h5', 'M4 13a8 8 0 0 0 14.3 4.9L20 16', 'M20 21v-5h-5'],
    play: ['M7 4.5v15l12-7.5z'],
    pause: ['M8 5v14', 'M16 5v14'],
    step: ['M6 5v14l10-7z', 'M18 5v14'],
    'chevron-down': ['M6 9l6 6 6-6'],
    'external-link': ['M14 4h6v6', 'M20 4l-9 9', 'M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5'],
    eye: ['M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z', c(12, 12, 3)],
    'eye-off': ['M3 3l18 18', 'M10.6 5.1A10 10 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3.1 3.9',
      'M6.6 6.6C3.9 8.3 2 12 2 12s3.6 7 10 7a9.7 9.7 0 0 0 5.4-1.6', 'M9.9 9.9a3 3 0 0 0 4.2 4.2'],
    download: ['M12 4v11', 'M7 10l5 5 5-5', 'M4 20h16'],
    plus: ['M12 5v14', 'M5 12h14'],
    minus: ['M5 12h14'],
    search: [c(11, 11, 7), 'M20 20l-4-4'],
    'arrow-up': ['M12 19V5', 'M6 11l6-6 6 6'],
    'arrow-down': ['M12 5v14', 'M18 13l-6 6-6-6'],
  };
  const ICON_FALLBACK = [r(4, 4, 16, 16, 3), 'M12 12v.01'];
  const ICON_ALIASES = {
    grid: 'overview', candles: 'trading', spark: 'intelligence', brain: 'intelligence',
    briefcase: 'portfolio', wallet: 'portfolio', flask: 'strategy', 'strategy-lab': 'strategy', layers: 'workspace',
    rewind: 'backtest', backtesting: 'backtest', database: 'data', 'data-engine': 'data',
    plug: 'connections', sliders: 'settings', shield: 'security', globe: 'macro',
    'economic-events': 'calendar', trend: 'forecast', forecasting: 'forecast', users: 'council',
    workflow: 'orchestrator', 'bar-chart': 'market', 'market-data': 'market', clock: 'history',
    cpu: 'providers', x: 'close', octagon: 'stop', emergency: 'stop', warning: 'alert',
    triangle: 'alert', skip: 'step',
  };
  const ICON_NAMES = Object.freeze(Object.keys(ICONS).concat(Object.keys(ICON_ALIASES)).sort());

  function icon(name, {size = 16, label} = {}) {
    const key = ICON_ALIASES[name] || name;
    const known = Object.prototype.hasOwnProperty.call(ICONS, key);
    const svg = document.createElementNS(SVG_NS, 'svg');
    const attrs = {
      viewBox: '0 0 24 24', width: size, height: size, fill: 'none', stroke: 'currentColor',
      'stroke-width': '1.75', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', focusable: 'false',
    };
    for (const [k, v] of Object.entries(attrs)) svg.setAttribute(k, String(v));
    svg.setAttribute('class', known ? `icon icon-${key}` : 'icon icon-fallback');
    if (label) {
      svg.setAttribute('role', 'img');
      svg.setAttribute('aria-label', String(label));
    } else {
      svg.setAttribute('aria-hidden', 'true');
    }
    for (const shape of known ? ICONS[key] : ICON_FALLBACK) {
      const [tag, shapeAttrs] = typeof shape === 'string' ? ['path', {d: shape}] : shape;
      const node = document.createElementNS(SVG_NS, tag);
      for (const [k, v] of Object.entries(shapeAttrs)) node.setAttribute(k, String(v));
      svg.append(node);
    }
    return svg;
  }

  // ---------------------------------------------------------------------------
  // Pure helpers (no DOM): provenance(), fmt(), money(), signed(),
  // isPositiveDecimal(), validTicketNumber(), errorMessage().
  // These are the only paths by which labels and values reach the DOM
  // (Requirements 3.2, 3.3, 4.8, 7.5).
  // ---------------------------------------------------------------------------
  const DASH = '—';
  const PROVENANCE_LABELS = Object.freeze(['SYNTHETIC', 'PAPER', 'DEMO', 'TESTNET', 'READ-ONLY MARKET', 'UNAVAILABLE']);
  const LABEL_SET = new Set(PROVENANCE_LABELS);
  const lower = value => (typeof value === 'string' ? value.trim().toLowerCase() : '');

  /**
   * provenance(record) -> exactly one PROVENANCE_LABELS entry. First match wins:
   *   1. record not a plain object (null, array, primitive)            -> UNAVAILABLE
   *   2. status === 'unavailable' or mode === 'unavailable'            -> UNAVAILABLE
   *   3. synthetic === true                                            -> SYNTHETIC
   *   4. source or provenance contains "synthetic" (case-insensitive)  -> SYNTHETIC,
   *      or UNAVAILABLE when synthetic === false (contradictory record)
   *   5. provenance is exactly one of the six labels                   -> that label
   *   6. scope, source, kind or mode === 'paper'                       -> PAPER
   *   7. mode === 'demo', or source/provenance starts "mt5:demo"/"mt5-demo" -> DEMO
   *   8. mode === 'testnet', or source/provenance contains "testnet"   -> TESTNET
   *   9. mode === 'read-only', scope === 'market', or source/provenance
   *      contains "ccxt", "binance", "mt5" or "public-readonly"        -> READ-ONLY MARKET
   *  10. otherwise                                                     -> UNAVAILABLE
   * Only string fields are inspected (trimmed, lower-cased); SYNTHETIC is never
   * returned when record.synthetic === false.
   */
  function provenance(record) {
    if (record == null || typeof record !== 'object' || Array.isArray(record)) return 'UNAVAILABLE';
    const status = lower(record.status);
    const mode = lower(record.mode);
    const scope = lower(record.scope);
    const kind = lower(record.kind);
    const source = lower(record.source);
    const tag = lower(record.provenance);
    if (status === 'unavailable' || mode === 'unavailable') return 'UNAVAILABLE';
    if (record.synthetic === true) return 'SYNTHETIC';
    if (source.includes('synthetic') || tag.includes('synthetic')) {
      return record.synthetic === false ? 'UNAVAILABLE' : 'SYNTHETIC';
    }
    if (typeof record.provenance === 'string' && LABEL_SET.has(record.provenance)) {
      return record.provenance === 'SYNTHETIC' && record.synthetic === false ? 'UNAVAILABLE' : record.provenance;
    }
    if (scope === 'paper' || source === 'paper' || kind === 'paper' || mode === 'paper') return 'PAPER';
    const tags = [source, tag];
    if (mode === 'demo' || tags.some(t => t.startsWith('mt5:demo') || t.startsWith('mt5-demo'))) return 'DEMO';
    if (mode === 'testnet' || tags.some(t => t.includes('testnet'))) return 'TESTNET';
    if (mode === 'read-only' || scope === 'market'
        || tags.some(t => ['ccxt', 'binance', 'mt5', 'public-readonly'].some(word => t.includes(word)))) {
      return 'READ-ONLY MARKET';
    }
    return 'UNAVAILABLE';
  }

  /** A plain decimal string (as produced by Python str(Decimal)): optional '-', digits, optional fraction. */
  const PLAIN_DECIMAL = /^([+-]?)(\d+)(?:\.(\d+))?$/;

  /**
   * fmt(value, {digits=4}) -> display string. Never fabricates a value:
   *   null / undefined / ''  -> '—'
   *   finite number          -> toLocaleString('en-US', {maximumFractionDigits: digits})
   *   non-finite number      -> '—'
   *   boolean                -> 'Yes' / 'No'
   *   string                 -> unchanged (Decimal strings are never re-rounded)
   *   anything else          -> String(value)
   */
  function fmt(value, opts = {}) {
    if (value === null || value === undefined || value === '') return DASH;
    if (typeof value === 'number') {
      if (!Number.isFinite(value)) return DASH;
      const raw = opts && opts.digits;
      const digits = Number.isInteger(raw) && raw >= 0 && raw <= 20 ? raw : 4;
      return value.toLocaleString('en-US', {maximumFractionDigits: digits});
    }
    if (typeof value === 'boolean') return value ? 'Yes' : 'No';
    if (typeof value === 'string') return value;
    return String(value);
  }

  /**
   * money(value, {currency='USD'}) -> '$1,234.50', '-$12.50', '12.50 USDT' or '—'.
   * String manipulation only (no float conversion): the integer part is
   * grouped with commas and the fraction is padded to at least 2 places,
   * never rounded or truncated. A leading '+' is dropped, '-' is kept in
   * front of the symbol. Values that are not plain decimal strings (after
   * String() for finite numbers) are returned through fmt() unchanged.
   */
  function money(value, opts = {}) {
    if (value === null || value === undefined || value === '') return DASH;
    if (typeof value === 'number' && !Number.isFinite(value)) return DASH;
    const text = typeof value === 'number' ? String(value) : value;
    const match = typeof text === 'string' ? PLAIN_DECIMAL.exec(text.trim()) : null;
    if (!match) return fmt(value);
    const [, sign, whole, fraction = ''] = match;
    const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    const amount = `${grouped}.${fraction.padEnd(2, '0')}`;
    const currency = String((opts && opts.currency) || 'USD').toUpperCase();
    const body = currency === 'USD' ? `$${amount}` : `${amount} ${currency}`;
    return (sign === '-' ? '-' : '') + body;
  }

  /** signed(value) -> '+12.5' for positive values, unchanged otherwise; '—' when absent. String-based. */
  function signed(value, opts) {
    const text = fmt(value, opts);
    if (text === DASH) return text;
    if (typeof value === 'number') return value > 0 ? `+${text}` : text;
    const match = typeof value === 'string' ? PLAIN_DECIMAL.exec(value.trim()) : null;
    if (!match || match[1] || /^0*$/.test(match[2] + (match[3] || ''))) return text;
    return `+${text}`;
  }

  // Python 3.13 `decimal.Decimal(str)` grammar (C _decimal / libmpdec), mirrored exactly:
  //   1. strip leading/trailing characters where str.isspace() is true (PY_SPACE);
  //   2. drop every '_' anywhere (so '_1', '1__0', '1e_5' are accepted);
  //   3. map each Unicode decimal digit (str.isdecimal(), Unicode 15.1) to ASCII;
  //      interior whitespace, NUL and any other non-ASCII character is rejected;
  //   4. parse [+-]?(digits[.digits?] | .digits)([eE][+-]?digits)? (specials such
  //      as Infinity/NaN/sNaN parse in Python but are non-finite, so rejected here);
  //   5. exact conversion in libmpdec's max context: rejected when the adjusted
  //      exponent exceeds EMAX or the exponent is below ETINY.
  const PY_SPACE = new Set([0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85, 0xa0, 0x1680,
    0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200a,
    0x2028, 0x2029, 0x202f, 0x205f, 0x3000]);
  // First code point (digit zero) of each contiguous Nd run of ten (68 runs, 680 digits).
  const ND_ZEROS = [0x30, 0x660, 0x6f0, 0x7c0, 0x966, 0x9e6, 0xa66, 0xae6, 0xb66, 0xbe6, 0xc66, 0xce6, 0xd66,
    0xde6, 0xe50, 0xed0, 0xf20, 0x1040, 0x1090, 0x17e0, 0x1810, 0x1946, 0x19d0, 0x1a80, 0x1a90, 0x1b50,
    0x1bb0, 0x1c40, 0x1c50, 0xa620, 0xa8d0, 0xa900, 0xa9d0, 0xa9f0, 0xaa50, 0xabf0, 0xff10, 0x104a0,
    0x10d30, 0x11066, 0x110f0, 0x11136, 0x111d0, 0x112f0, 0x11450, 0x114d0, 0x11650, 0x116c0, 0x11730,
    0x118e0, 0x11950, 0x11c50, 0x11d50, 0x11da0, 0x11f50, 0x16a60, 0x16ac0, 0x16b50, 0x1d7ce, 0x1d7d8,
    0x1d7e2, 0x1d7ec, 0x1d7f6, 0x1e140, 0x1e2f0, 0x1e4f0, 0x1e950, 0x1fbf0];
  const SSIZE_MAX = (1n << 63n) - 1n;
  const SSIZE_MIN = -(1n << 63n);
  const MPD_EMAX = 999999999999999999n;
  const MPD_ETINY = -1999999999999999997n; // MIN_EMIN - MAX_PREC + 1
  const MPD_EXP_INF = 2000000000000000001n;
  const PY_FINITE = /^([+-]?)(?:(\d+)(?:\.(\d*))?|\.(\d+))(?:[eE]([+-]?\d+))?$/;

  function decimalDigit(cp) {
    for (const zero of ND_ZEROS) {
      if (cp < zero) return -1;
      if (cp < zero + 10) return cp - zero;
    }
    return -1;
  }

  /** Python numeric_as_ascii(strip_ws=1, ignore_underscores=1); null when Python would reject. */
  function pythonDecimalAscii(text) {
    const cps = Array.from(text, ch => ch.codePointAt(0));
    let start = 0;
    let end = cps.length;
    while (start < end && PY_SPACE.has(cps[start])) start++;
    while (end > start && PY_SPACE.has(cps[end - 1])) end--;
    let out = '';
    for (let i = start; i < end; i++) {
      const cp = cps[i];
      if (cp === 0x5f) continue;
      if (cp > 0 && cp <= 0x7f) out += String.fromCharCode(cp);
      else if (PY_SPACE.has(cp)) out += ' ';
      else {
        const digit = decimalDigit(cp);
        if (digit < 0) return null;
        out += String(digit);
      }
    }
    return out;
  }

  /**
   * isPositiveDecimal(s) -> true iff Python `Decimal(s)` succeeds, is finite and > 0
   * (the Paper_Engine acceptance rule for price and quantity). Non-strings -> false.
   */
  function isPositiveDecimal(s) {
    if (typeof s !== 'string') return false;
    const ascii = pythonDecimalAscii(s);
    if (!ascii) return false;
    const match = PY_FINITE.exec(ascii);
    if (!match) return false;
    const [, sign, whole, fracAfterWhole, fracOnly, exponent] = match;
    if (sign === '-') return false;
    const fraction = fracOnly !== undefined ? fracOnly : (fracAfterWhole || '');
    const significant = ((whole || '') + fraction).replace(/^0+/, '');
    if (!significant) return false;
    let exp = exponent === undefined ? 0n : BigInt(exponent);
    if (exp > SSIZE_MAX) exp = SSIZE_MAX;
    if (exp < SSIZE_MIN) exp = SSIZE_MIN;
    const fracDigits = BigInt(fraction.length);
    exp = exp < SSIZE_MIN + fracDigits ? SSIZE_MIN : exp - fracDigits;
    if (exp > MPD_EXP_INF) exp = MPD_EXP_INF;
    if (exp === SSIZE_MIN) exp = SSIZE_MIN + 1n;
    const adjusted = exp + BigInt(significant.length) - 1n;
    return adjusted <= MPD_EMAX && exp >= MPD_ETINY;
  }

  /** validTicketNumber(s): isPositiveDecimal(s) plus the backend field bound of 1..32 code points. */
  function validTicketNumber(s) {
    if (typeof s !== 'string') return false;
    const length = Array.from(s).length;
    return length >= 1 && length <= 32 && isPositiveDecimal(s);
  }

  /** Backend error code -> plain-language sentence (Req 4.8). The raw code is shown only as secondary text. */
  const ERROR_MESSAGES = Object.freeze({
    // Codes shared with terminal.js research pages.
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
    job_not_found: 'The requested job was not found in this workspace.',
    invalid_event_windows: 'Choose event research windows from the supported list.',
    // Paper trading.
    invalid_price_or_quantity: 'Price and quantity must be positive numbers.',
    invalid_market_price: 'The market price must be a positive number.',
    invalid_quantity: 'The quantity must be a positive number.',
    invalid_starting_balance: 'The starting balance must be a positive number.',
    runner_busy: 'Stop the autonomous runner first.',
    runner_tick_budget_exhausted: 'Start blocked: the terminal process tick budget is exhausted.',
    emergency_stop_active: 'Emergency Stop is active. Clear it before trading.',
    ai_step_in_progress: 'An AI trading step is already running. Wait for it to finish.',
    request_budget_exhausted: 'The AI request budget for this session is used up.',
    free_gateway_not_ready: 'The free AI gateway is not connected and ready.',
    ai_requires_synthetic_xauusd: 'AI decisions are available only for the synthetic XAU/USD feed.',
    forward_paper_not_admitted: 'Forward paper trading on external feeds is not admitted.',
    synthetic_fixture_required: 'This action requires the verified synthetic fixture.',
    risk_limit_out_of_bounds: 'Each limit must be a positive number no higher than its shipped ceiling.',
    risk_persist_failed: 'The risk limits could not be saved to the workspace settings file.',
    // Market data and connectors.
    binance_public_quote_unavailable: 'The Binance public ticker could not be read.',
    binance_public_bar_unavailable: 'The Binance closed one-minute bar could not be read.',
    mt5_demo_quote_unavailable: 'The MT5 demo quote could not be read.',
    unsupported_candle_request: 'This source, symbol and timeframe combination is not supported.',
    candles_unavailable: 'Candles are unavailable from this source right now.',
    ccxt_unavailable: 'The CCXT market library is not available.',
    quote_unavailable: 'No quote is available for this instrument.',
    market_integrity_or_access_unavailable: 'Market data failed verification or is not accessible.',
    market_capture_unavailable: 'The market capture is unavailable.',
    market_capture_in_progress: 'A market capture is already running.',
    market_metadata_integrity_unavailable: 'The imported market metadata failed verification or is not accessible.',
    // AI gateway and providers.
    external_not_authorized: 'External AI calls are not authorized for this session.',
    paid_usage_blocked: 'Paid inference requires launch-time authorization.',
    invalid_gateway_budget: 'The gateway budget values are not valid.',
    invalid_base_url: 'The base URL is not valid. Use an http or https address.',
    invalid_secret_payload: 'The credential fields are not valid.',
    invalid_tier: 'Choose a supported billing tier.',
    unavailable_route: 'The selected AI route is unavailable.',
    authentication_failed: 'The AI gateway rejected the API key. Check the key and try again.',
    rate_limited: 'The AI gateway is rate limiting requests. Wait a moment and try again.',
    // Request guard.
    invalid_request: 'The request was not valid.',
    operation_failed: 'The workstation could not complete this operation.',
    method_rejected: 'This request method is not allowed.',
    local_request_required: 'This action must come from the local workstation.',
    origin_rejected: 'The request origin was rejected.',
    invalid_body: 'The request body was not valid.',
    invalid_host: 'The request host was rejected.',
  });
  const GENERIC_ERROR = 'The workstation could not complete this operation.';
  const NETWORK_ERROR = 'The local terminal could not be reached. Check that it is still running.';

  /**
   * errorMessage(errOrCode) -> {message, code}
   *   Accepts an Error from api() (code in .message), a code string, or an
   *   object with an `error` field. Unknown codes get a generic sentence; the
   *   raw code is returned separately for secondary display ('' when none).
   */
  function errorMessage(errOrCode) {
    let code = '';
    let status;
    if (typeof errOrCode === 'string') code = errOrCode;
    else if (errOrCode instanceof Error) { code = String(errOrCode.message || ''); status = errOrCode.status; }
    else if (errOrCode && typeof errOrCode === 'object') code = String(errOrCode.error || errOrCode.code || '');
    if (status === 0) return {message: NETWORK_ERROR, code: code || 'operation_failed'};
    const known = Object.prototype.hasOwnProperty.call(ERROR_MESSAGES, code);
    return {message: known ? ERROR_MESSAGES[code] : GENERIC_ERROR, code};
  }

  /**
   * gatewayReason(status) -> null when the AI gateway reports connected: true, else the
   * reported reason in plain language (Req 4.4). Derived only from the fields returned by
   * GET /api/trading/ai-status: external_authorized, has_gateway_secret, connected.
   */
  function gatewayReason(status) {
    const s = status !== null && typeof status === 'object' && !Array.isArray(status) ? status : {};
    if (s.connected === true) return null;
    if (s.external_authorized !== true) return 'External AI calls are not authorized for this terminal session.';
    if (s.has_gateway_secret !== true) return 'No gateway API key is held in session memory.';
    return 'No usable gateway route is configured.';
  }

  /** display(): kept as an alias of fmt() for callers written against the 7.1 runtime. */
  const display = value => fmt(value);
  const formatValue = value => fmt(value);

  // ---------------------------------------------------------------------------
  // DOM helpers
  // ---------------------------------------------------------------------------
  const UNSAFE_URL = /^\s*(javascript|data|vbscript):/i;
  const URL_ATTRS = new Set(['href', 'src', 'action', 'formaction', 'xlink:href']);

  function setAttr(node, name, value) {
    const key = String(name);
    if (/^on/i.test(key) || key.toLowerCase() === 'srcdoc') throw new TypeError(`unsafe_attribute:${key}`);
    if (value == null || value === false) return;
    const text = value === true ? '' : String(value);
    if (URL_ATTRS.has(key.toLowerCase()) && UNSAFE_URL.test(text)) throw new TypeError(`unsafe_url:${key}`);
    node.setAttribute(key, text);
  }

  function appendChildren(node, children) {
    for (const child of [].concat(children)) {
      if (child == null || child === false) continue;
      node.append(child instanceof Node ? child : document.createTextNode(String(child)));
    }
  }

  /**
   * el(tag, opts|text, className)
   *   el('p', 'Hello', 'message')                     -> <p class="message">Hello</p>
   *   el('a', {text, className, attrs: {href}, children: [...]})
   */
  function el(tag, opts, className) {
    const node = document.createElement(tag);
    if (opts != null && typeof opts === 'object' && !(opts instanceof Node)) {
      if (opts.text != null) node.textContent = String(opts.text);
      const cls = opts.className || opts.class;
      if (cls) node.className = cls;
      if (opts.attrs) for (const [k, v] of Object.entries(opts.attrs)) setAttr(node, k, v);
      if (opts.children != null) appendChildren(node, opts.children);
    } else if (opts instanceof Node) {
      node.append(opts);
    } else if (opts != null) {
      node.textContent = String(opts);
    }
    if (className) node.className = node.className ? `${node.className} ${className}` : className;
    return node;
  }

  function srOnly(text) { return el('span', text, 'sr-only'); }

  const VARIANTS = new Set(['primary', 'secondary', 'ghost', 'danger']);
  /**
   * button(label, handler, opts)
   *   opts: {variant, icon, ariaLabel, type, className} or a className string.
   *   Icon-only buttons (empty label) require ariaLabel.
   */
  function button(label, handler, opts = {}) {
    const o = typeof opts === 'string' ? {className: opts} : (opts || {});
    const hasLabel = label != null && label !== '';
    if (!hasLabel && !o.ariaLabel) throw new TypeError('icon_button_requires_aria_label');
    const node = document.createElement('button');
    node.type = o.type || 'button';
    const classes = [];
    if (o.variant) classes.push('btn', `btn-${VARIANTS.has(o.variant) ? o.variant : 'secondary'}`);
    if (!hasLabel) classes.push('btn-icon');
    if (o.className) classes.push(o.className);
    if (classes.length) node.className = classes.join(' ');
    if (o.icon) node.append(icon(o.icon, {size: o.iconSize || 16}));
    if (hasLabel) node.append(o.icon ? el('span', label, 'btn-label') : document.createTextNode(String(label)));
    if (o.ariaLabel) node.setAttribute('aria-label', String(o.ariaLabel));
    if (o.title) node.title = String(o.title);
    if (handler) node.addEventListener('click', handler);
    return node;
  }

  /**
   * table(parent, headers, rows, {caption, label}) -> <table>
   * Wrapped in a focusable, named, horizontally scrollable region (Req 18.4).
   */
  function table(parent, headers, rows, opts = {}) {
    const wrap = el('div', null, 'table-wrap');
    wrap.setAttribute('role', 'region');
    wrap.tabIndex = 0;
    wrap.setAttribute('aria-label', String(opts.label || opts.caption || 'Data table'));
    const t = document.createElement('table');
    if (opts.caption) t.createCaption().textContent = String(opts.caption);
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
        if (value instanceof Node) {
          td.append(value);
          if (value.classList && value.classList.contains('summary')) td.classList.add('summary');
        } else {
          td.textContent = formatValue(value);
          if (typeof value === 'number' || (typeof value === 'string' && PLAIN_DECIMAL.test(value))) {
            td.classList.add('num');
          }
        }
      }
    }
    wrap.append(t);
    if (parent) parent.append(wrap);
    return t;
  }

  /**
   * badge(text, tone) -> <span class="badge badge-<tone>">
   * Provenance tones render as `badge prov prov-<tone>`.
   */
  const TONES = new Set(['neutral', 'accent', 'positive', 'negative', 'warning', 'info', 'danger']);
  const PROVENANCE = Object.freeze({
    SYNTHETIC: 'synthetic', PAPER: 'paper', DEMO: 'demo', TESTNET: 'testnet',
    'READ-ONLY MARKET': 'market', UNAVAILABLE: 'unavailable',
  });
  const PROV_TONES = new Set(Object.values(PROVENANCE));
  function badge(text, tone = 'neutral') {
    const node = el('span', text);
    node.className = PROV_TONES.has(tone) ? `badge prov prov-${tone}`
      : `badge badge-${TONES.has(tone) ? tone : 'neutral'}`;
    return node;
  }

  /** provenanceBadge(label): text is exactly the label; unknown labels fail closed to UNAVAILABLE. */
  function provenanceBadge(label) {
    const text = Object.prototype.hasOwnProperty.call(PROVENANCE, label) ? label : 'UNAVAILABLE';
    const node = badge(text, PROVENANCE[text]);
    node.dataset.provenance = text;
    return node;
  }

  /**
   * panel(parent, title, {actions, provenance, id}) -> <section class="panel">
   * The returned section exposes `.header` and `.body` (an inner .panel-body
   * div). Append content to `.body`; appending to the section itself still
   * renders inside the panel. panelState(section, ...) targets `.body`.
   */
  function panel(parent, title, opts = {}) {
    const root = el('section', null, 'panel');
    const titleId = opts.id ? `${opts.id}-title` : uid('panel');
    if (opts.id) root.id = opts.id;
    const header = el('div', null, 'panel-header');
    const heading = el('h2', title, 'panel-title');
    heading.id = titleId;
    header.append(heading);
    if (opts.provenance) header.append(provenanceBadge(opts.provenance));
    if (opts.actions && opts.actions.length) {
      const actions = el('div', null, 'panel-actions');
      appendChildren(actions, opts.actions);
      header.append(actions);
    }
    const body = el('div', null, 'panel-body');
    root.setAttribute('aria-labelledby', titleId);
    root.append(header, body);
    root.header = header;
    root.body = body;
    if (parent) parent.append(root);
    return root;
  }

  /**
   * statTile(label, value, {tone, hint, provenance}) -> <section class="card stat-tile">
   * Positive/negative tones always add an arrow icon plus screen-reader text,
   * and a "+" sign for unsigned numeric positive values (Req 2.9).
   */
  const TONE_WORDS = {positive: ['arrow-up', 'Positive'], negative: ['arrow-down', 'Negative']};
  function statTile(label, value, opts = {}) {
    const tone = TONE_WORDS[opts.tone] ? opts.tone : 'neutral';
    const tile = el('section', null, `card stat-tile tone-${tone}`);
    const top = el('div', null, 'stat-header');
    top.append(el('h2', label, 'stat-label'));
    if (opts.provenance) top.append(provenanceBadge(opts.provenance));
    const strong = el('strong', null, 'stat-value');
    let text = value instanceof Node ? null : formatValue(value);
    if (tone !== 'neutral') {
      const [glyph, word] = TONE_WORDS[tone];
      const indicator = el('span', null, 'stat-tone');
      indicator.append(icon(glyph, {size: 14}), srOnly(word + ': '));
      strong.append(indicator);
      const numeric = typeof value === 'number' || (typeof value === 'string' && /^\d/.test(value.trim()));
      if (tone === 'positive' && numeric && text !== '—') text = '+' + text;
    }
    if (value instanceof Node) strong.append(value);
    else strong.append(document.createTextNode(text));
    tile.append(top, strong);
    if (opts.hint) tile.append(el('p', opts.hint, 'stat-hint'));
    return tile;
  }

  /** cards(parent, [[label, value, {tone, hint, provenance}], ...]) -> <div class="grid"> */
  function cards(parent, items) {
    const grid = el('div', null, 'grid');
    for (const [label, value, opts] of items) grid.append(statTile(label, value, opts || {}));
    if (parent) parent.append(grid);
    return grid;
  }

  /**
   * segmented(options, value, onChange, {label, name}) -> <div class="segmented-field">
   *   options: [[value, label, description, {disabled, reason}], ...]
   *   Radiogroup with roving tabindex and arrow/Home/End keys. The returned
   *   node exposes getValue(), setValue(v) (no onChange) and setDisabled(v, bool, reason).
   */
  function segmented(options, value, onChange, opts = {}) {
    const field = el('div', null, 'segmented-field');
    const group = el('div', null, 'segmented');
    group.setAttribute('role', 'radiogroup');
    if (opts.label) {
      const labelId = uid('seg-label');
      field.append(el('span', {text: opts.label, className: 'segmented-label', attrs: {id: labelId}}));
      group.setAttribute('aria-labelledby', labelId);
    }
    const description = el('p', null, 'segmented-description');
    description.id = uid('seg-desc');
    description.setAttribute('aria-live', 'polite');
    group.setAttribute('aria-describedby', description.id);
    const items = [];
    let current = value;
    const describe = () => {
      const match = items.find(i => i.value === current);
      const extra = match && match.reason && match.node.disabled ? ` (${match.reason})` : '';
      description.textContent = match && match.description ? match.description + extra : '';
    };
    const sync = () => {
      const enabled = items.filter(i => !i.node.disabled);
      const focusTarget = items.find(i => i.value === current && !i.node.disabled) || enabled[0];
      for (const i of items) {
        const checked = i.value === current;
        i.node.setAttribute('aria-checked', String(checked));
        i.node.tabIndex = i === focusTarget ? 0 : -1;
      }
      describe();
    };
    const select = (item, notify) => {
      if (!item || item.node.disabled) return;
      const changed = item.value !== current;
      current = item.value;
      sync();
      if (notify && changed && onChange) onChange(current, field);
    };
    for (const option of options) {
      const [optValue, optLabel, optDescription, extra = {}] = option;
      const node = el('button', optLabel, 'segmented-option');
      node.type = 'button';
      node.setAttribute('role', 'radio');
      node.dataset.value = String(optValue);
      node.disabled = !!extra.disabled;
      const item = {value: optValue, node, description: optDescription || '', reason: extra.reason || ''};
      node.addEventListener('click', () => select(item, true));
      items.push(item);
      group.append(node);
    }
    group.addEventListener('keydown', event => {
      const keys = ['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp', 'Home', 'End'];
      if (!keys.includes(event.key)) return;
      const enabled = items.filter(i => !i.node.disabled);
      if (!enabled.length) return;
      event.preventDefault();
      const index = enabled.findIndex(i => i.node === document.activeElement);
      let next;
      if (event.key === 'Home') next = enabled[0];
      else if (event.key === 'End') next = enabled[enabled.length - 1];
      else {
        const step = event.key === 'ArrowRight' || event.key === 'ArrowDown' ? 1 : -1;
        next = enabled[(Math.max(index, 0) + step + enabled.length) % enabled.length];
      }
      next.node.focus();
      select(next, true);
    });
    field.append(group, description);
    field.getValue = () => current;
    field.setValue = v => { current = v; sync(); };
    field.setDisabled = (v, disabled, reason) => {
      const item = items.find(i => i.value === v);
      if (!item) return;
      item.node.disabled = !!disabled;
      if (reason !== undefined) item.reason = reason || '';
      sync();
    };
    sync();
    return field;
  }

  /** emptyState(parent, {title, message, action: [label, handler], icon}) -> <div class="empty-state"> */
  function emptyState(parent, opts = {}) {
    const node = el('div', null, 'empty-state');
    node.append(icon(opts.icon || 'info', {size: 20}));
    if (opts.title) node.append(el('p', opts.title, 'empty-title'));
    node.append(el('p', opts.message || 'No records yet.', 'empty-message'));
    if (opts.action) node.append(button(opts.action[0], opts.action[1], {variant: 'secondary'}));
    if (parent) parent.append(node);
    return node;
  }

  // ---------------------------------------------------------------------------
  // Dialog (Req 10.2, 18.7)
  // ---------------------------------------------------------------------------
  const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), ' +
    'select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

  /**
   * dialog({title, body, confirmLabel, cancelLabel, danger, initialFocus, onConfirm}) -> Promise<boolean>
   *   initialFocus: 'cancel' (default) | 'confirm' | 'first' | Node
   *   onConfirm(): may return (or resolve to) false to keep the dialog open;
   *   a thrown error is shown as role="alert" inside the dialog.
   *   Escape, Cancel and backdrop click resolve false. Focus is trapped while
   *   open and returned to the previously focused element on close.
   */
  function dialog(opts = {}) {
    return new Promise(resolve => {
      const opener = document.activeElement;
      const backdrop = el('div', null, 'dialog-backdrop');
      const box = el('div', null, 'dialog' + (opts.danger ? ' dialog-danger' : ''));
      const titleId = uid('dialog-title');
      const bodyId = uid('dialog-body');
      box.setAttribute('role', opts.danger ? 'alertdialog' : 'dialog');
      box.setAttribute('aria-modal', 'true');
      box.setAttribute('aria-labelledby', titleId);
      const header = el('div', null, 'dialog-header');
      const heading = el('h2', opts.title || 'Confirm', 'dialog-title');
      heading.id = titleId;
      header.append(heading);
      const content = el('div', null, 'dialog-body');
      content.id = bodyId;
      if (opts.body instanceof Node) content.append(opts.body);
      else if (opts.body != null) content.append(el('p', opts.body));
      box.setAttribute('aria-describedby', bodyId);
      const footer = el('div', null, 'dialog-footer');
      let settled = false;
      const close = result => {
        if (settled) return;
        settled = true;
        document.removeEventListener('keydown', onKey, true);
        backdrop.remove();
        if (!document.querySelector('.dialog-backdrop')) document.documentElement.classList.remove('dialog-open');
        if (opener && opener.isConnected && typeof opener.focus === 'function') opener.focus();
        resolve(result);
      };
      const cancel = button(opts.cancelLabel || 'Cancel', () => close(false), {variant: 'secondary'});
      const confirm = button(opts.confirmLabel || 'Confirm', async () => {
        if (!opts.onConfirm) { close(true); return; }
        try {
          const outcome = await busy(confirm, () => opts.onConfirm());
          if (outcome !== false) close(true);
        } catch (err) {
          alertNear(footer, err instanceof Error ? err : 'The operation failed.');
        }
      }, {variant: opts.danger ? 'danger' : 'primary'});
      footer.append(cancel, confirm);
      box.append(header, content, footer);
      backdrop.append(box);
      backdrop.addEventListener('mousedown', event => { if (event.target === backdrop) close(false); });
      const onKey = event => {
        if (!backdrop.isConnected) return;
        if (event.key === 'Escape') {
          event.preventDefault();
          event.stopPropagation();
          close(false);
          return;
        }
        if (event.key !== 'Tab') return;
        const focusable = [...box.querySelectorAll(FOCUSABLE)].filter(n => n.getClientRects().length || n === document.activeElement);
        if (!focusable.length) { event.preventDefault(); return; }
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        const active = document.activeElement;
        if (!box.contains(active)) { event.preventDefault(); first.focus(); }
        else if (event.shiftKey && active === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && active === last) { event.preventDefault(); first.focus(); }
      };
      document.addEventListener('keydown', onKey, true);
      document.documentElement.classList.add('dialog-open');
      document.body.append(backdrop);
      let target = cancel;
      if (opts.initialFocus === 'confirm') target = confirm;
      else if (opts.initialFocus === 'first') target = content.querySelector(FOCUSABLE) || cancel;
      else if (opts.initialFocus instanceof Node) target = opts.initialFocus;
      target.focus();
    });
  }

  // ---------------------------------------------------------------------------
  // Feedback: toast, alertNear, panelState (Req 4.1-4.7)
  // ---------------------------------------------------------------------------
  let toastRegion = null;
  function ensureToastRegion() {
    if (toastRegion && toastRegion.isConnected) return toastRegion;
    if (!document.body) return null;
    toastRegion = el('div', null, 'toast-region');
    toastRegion.setAttribute('role', 'status');
    toastRegion.setAttribute('aria-live', 'polite');
    toastRegion.setAttribute('aria-atomic', 'false');
    document.body.append(toastRegion);
    return toastRegion;
  }
  const TOAST_ICONS = {success: 'check', info: 'info', warning: 'alert'};

  /** toast(message, {tone='success', timeout=4000}) -> toast node. Never moves focus. */
  function toast(message, opts = {}) {
    const tone = TOAST_ICONS[opts.tone] ? opts.tone : 'success';
    const region = ensureToastRegion();
    const node = el('div', null, `toast toast-${tone}`);
    node.append(icon(TOAST_ICONS[tone], {size: 16}), el('span', message, 'toast-message'));
    if (region) region.append(node);
    setTimeout(() => node.remove(), opts.timeout == null ? 4000 : opts.timeout);
    return node;
  }

  const alerts = new WeakMap();
  /** clearAlert(control): remove the alert previously placed by alertNear(control). */
  function clearAlert(control) {
    const existing = alerts.get(control);
    if (!existing) return;
    existing.remove();
    alerts.delete(control);
    const ids = (control.getAttribute && control.getAttribute('aria-describedby') || '')
      .split(/\s+/).filter(id => id && id !== existing.id);
    if (control.setAttribute) {
      if (ids.length) control.setAttribute('aria-describedby', ids.join(' '));
      else control.removeAttribute('aria-describedby');
    }
  }

  /**
   * alertNear(control, messageOrError, {code}) -> role="alert" node placed directly
   * after the control's field container (.field / label / .control-group) or
   * after the control itself. Repeated calls replace the message. When given
   * an Error (or {error} object) the text comes from errorMessage() and the
   * raw code is rendered as secondary "Code: x" text.
   */
  function alertNear(control, message, opts = {}) {
    clearAlert(control);
    let text = message;
    let code = opts.code;
    if (message instanceof Error || (message && typeof message === 'object')) {
      const mapped = errorMessage(message);
      text = mapped.message;
      code = code || mapped.code;
    }
    const node = el('p', null, 'message error field-error');
    node.id = uid('alert');
    node.setAttribute('role', 'alert');
    node.append(document.createTextNode(String(text)));
    if (code) node.append(el('span', `Code: ${code}`, 'error-code'));
    const anchor = (control.closest && control.closest('.field, .control-group, label')) || control;
    anchor.after(node);
    if (control.setAttribute) {
      const ids = (control.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
      control.setAttribute('aria-describedby', ids.concat(node.id).join(' '));
    }
    alerts.set(control, node);
    return node;
  }

  const STATES = new Set(['loading', 'empty', 'disconnected', 'error', 'success']);
  const stateBlocks = new WeakMap();
  /**
   * panelState(node, state, {message, code, retry, action, connectLink}) -> state block | null
   *   loading       aria-busy="true", spinner + message
   *   empty         message + optional action [label, handler] button
   *   disconnected  reported reason + link "Open Connections" (#connections) unless connectLink === false
   *   error         role="alert", plain message, secondary raw code, Retry button calling retry();
   *                 pass {error: err} (or the Error itself as opts) to map the code via errorMessage()
   *   success       removes the state block (or shows opts.message when given)
   * When `node.body` exists (panel()), the body's children are replaced by the
   * block. Otherwise a single managed block is placed as the node's last child.
   */
  function panelState(node, state, options = {}) {
    if (!STATES.has(state)) throw new TypeError(`unknown_panel_state:${state}`);
    let opts = options instanceof Error ? {error: options} : (options || {});
    if (state === 'error' && opts.error) {
      const mapped = errorMessage(opts.error);
      opts = Object.assign({}, opts, {message: opts.message || mapped.message, code: opts.code || mapped.code});
    }
    if (state === 'loading') node.setAttribute('aria-busy', 'true');
    else node.setAttribute('aria-busy', 'false');
    const previous = stateBlocks.get(node);
    if (previous) previous.remove();
    stateBlocks.delete(node);
    if (state === 'success' && !opts.message) return null;
    const block = el('div', null, `state-block state-${state}`);
    const glyph = {loading: null, empty: 'info', disconnected: 'connections', error: 'alert', success: 'check'}[state];
    if (state === 'loading') {
      const spinner = el('span', null, 'spinner');
      spinner.setAttribute('aria-hidden', 'true');
      block.append(spinner);
      block.setAttribute('role', 'status');
    } else {
      block.append(icon(glyph, {size: 18}));
    }
    const defaults = {
      loading: 'Loading…', empty: 'No records yet.', disconnected: 'Not connected.',
      error: 'The terminal could not load this data.', success: 'Done.',
    };
    block.append(el('p', opts.message || defaults[state], 'state-message'));
    if (state === 'error') {
      block.setAttribute('role', 'alert');
      if (opts.code) block.append(el('p', `Code: ${opts.code}`, 'state-code'));
    }
    const actions = el('div', null, 'state-actions');
    if (state === 'error' && typeof opts.retry === 'function') {
      const retry = button('Retry', () => busy(retry, () => opts.retry()).catch(() => {}),
        {variant: 'secondary', icon: 'refresh'});
      actions.append(retry);
    }
    if (state === 'empty' && opts.action) actions.append(button(opts.action[0], opts.action[1], {variant: 'secondary'}));
    if (state === 'disconnected' && opts.connectLink !== false) {
      actions.append(el('a', {text: 'Open Connections', className: 'link', attrs: {href: '#connections'}}));
    }
    if (actions.childNodes.length) block.append(actions);
    if (node.body instanceof Node) node.body.replaceChildren(block);
    else node.append(block);
    stateBlocks.set(node, block);
    return block;
  }

  // ---------------------------------------------------------------------------
  // Network and async helpers
  // ---------------------------------------------------------------------------
  /**
   * api(path, body, {method}) -> parsed JSON
   *   '/health' -> '/api/v1/health'; paths beginning '/api/' are used as-is.
   *   GET when body is undefined (unless method is given); every non-GET
   *   request carries Content-Type: application/json and X-AQ-Local: 1.
   *   Errors: Error.message = backend `error` code or 'operation_failed';
   *   .detail = backend `message`; .status = HTTP status (0 on network failure).
   */
  async function api(path, body, opts = {}) {
    const raw = String(path);
    if (!raw.startsWith('/') || raw.startsWith('//')) throw new TypeError('invalid_api_path');
    const url = raw.startsWith('/api/') ? raw : '/api/v1' + raw;
    const method = String(opts.method || (body === undefined ? 'GET' : 'POST')).toUpperCase();
    const init = {method, credentials: 'same-origin', headers: {}};
    if (method !== 'GET' && method !== 'HEAD') {
      init.headers = {'Content-Type': 'application/json', 'X-AQ-Local': '1'};
      init.body = JSON.stringify(body === undefined ? {} : body);
    }
    let response;
    try {
      response = await fetch(url, init);
    } catch (cause) {
      const error = new Error('operation_failed');
      error.detail = 'network';
      error.status = 0;
      throw error;
    }
    let value = null;
    try { value = JSON.parse(await response.text()); } catch (_) { value = null; }
    if (!response.ok || value === null || typeof value !== 'object') {
      const code = value && typeof value === 'object' && value.error ? String(value.error) : 'operation_failed';
      const error = new Error(code);
      error.detail = value && typeof value === 'object' && value.message != null ? String(value.message) : undefined;
      error.status = response.status;
      throw error;
    }
    return value;
  }

  /** busy(control, promiseFn): disable `control` (and set aria-busy) while promiseFn() is pending. */
  async function busy(control, promiseFn) {
    const wasDisabled = !!control.disabled;
    control.disabled = true;
    control.setAttribute('aria-busy', 'true');
    try {
      return await promiseFn();
    } finally {
      control.disabled = wasDisabled;
      control.removeAttribute('aria-busy');
    }
  }

  function clear(node) { node.replaceChildren(); return node; }

  // ---------------------------------------------------------------------------
  // Preference_Store (Req 17.2, 17.3, 17.6). localStorage key 'aq.prefs' holds
  // exactly three non-sensitive display preferences. Anything else is dropped.
  // ---------------------------------------------------------------------------
  const PREF_KEY = 'aq.prefs';
  const PREF_DEFAULTS = Object.freeze({timezone: 'UTC', density: 'comfortable', autoRefresh: true});
  const PREF_OPTIONS = Object.freeze({
    timezone: Object.freeze(['UTC', 'Asia/Jakarta', 'local']),
    density: Object.freeze(['comfortable', 'compact']),
    autoRefresh: Object.freeze([true, false]),
  });
  const PREF_NAMES = Object.freeze(Object.keys(PREF_DEFAULTS));
  const hasOwn = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
  const isPlainRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  // Strict membership: exact string match for timezone/density, strict booleans for autoRefresh.
  const validPref = (key, value) => PREF_OPTIONS[key].includes(value);

  /** Own, valid preference entries of `raw` (a plain object); unknown keys and __proto__ are ignored. */
  function validPrefEntries(raw) {
    const out = {};
    if (!isPlainRecord(raw)) return out;
    for (const key of PREF_NAMES) {
      if (!hasOwn(raw, key)) continue;
      let value;
      try { value = raw[key]; } catch (_) { continue; }
      if (validPref(key, value)) out[key] = value;
    }
    return out;
  }

  /**
   * normalizePrefs(raw) -> new frozen {timezone, density, autoRefresh}. Pure.
   *   string     -> JSON.parse (parse failure -> defaults)
   *   non-object -> defaults (null, numbers, booleans, arrays, ...)
   *   object     -> each of the three keys kept iff it is an own property with an
   *                 allowed value (exact string / strict boolean), else its default.
   */
  function normalizePrefs(raw) {
    let value = raw;
    if (typeof value === 'string') {
      try { value = JSON.parse(value); } catch (_) { value = null; }
    }
    const valid = validPrefEntries(value);
    const out = {};
    for (const key of PREF_NAMES) out[key] = hasOwn(valid, key) ? valid[key] : PREF_DEFAULTS[key];
    return Object.freeze(out);
  }

  function defaultStorage() { return window.localStorage; }

  /** loadPrefs(storage = localStorage) -> normalized prefs; storage errors fall back to defaults. */
  function loadPrefs(storage) {
    try {
      const store = storage === undefined ? defaultStorage() : storage;
      return normalizePrefs(store.getItem(PREF_KEY));
    } catch (_) {
      return normalizePrefs(null);
    }
  }

  let activeTimezone = PREF_DEFAULTS.timezone;

  /**
   * applyPrefs(prefs) -> normalized prefs. Sets <html data-density> (CSS uses
   * [data-density="compact"]) and the default zone used by formatTime().
   */
  function applyPrefs(prefs) {
    const applied = normalizePrefs(prefs);
    activeTimezone = applied.timezone;
    document.documentElement.dataset.density = applied.density;
    return applied;
  }

  /**
   * savePrefs(partial, storage = localStorage) -> new prefs.
   * Merges the valid entries of `partial` over the stored prefs, writes only the
   * three preference keys, applies them, and dispatches `aq:prefs` on window so
   * pages update without a reload. Invalid or unknown entries are ignored.
   */
  function savePrefs(partial, storage) {
    let store = null;
    try { store = storage === undefined ? defaultStorage() : storage; } catch (_) { store = null; }
    let current = null;
    try { current = store ? store.getItem(PREF_KEY) : null; } catch (_) { current = null; }
    const merged = Object.assign({}, normalizePrefs(current), validPrefEntries(partial));
    const prefs = normalizePrefs(merged);
    const payload = {};
    for (const key of PREF_NAMES) payload[key] = prefs[key];
    try { if (store) store.setItem(PREF_KEY, JSON.stringify(payload)); } catch (_) { /* storage unavailable */ }
    applyPrefs(prefs);
    window.dispatchEvent(new CustomEvent('aq:prefs', {detail: prefs}));
    return prefs;
  }

  /**
   * formatTime(iso, tz) -> 'YYYY-MM-DD HH:MM:SS <zone>' or '—'.
   * tz: an IANA zone, 'UTC', or 'local' (browser zone). When omitted, the
   * timezone preference applied by applyPrefs() is used (default UTC).
   * Invalid zones fall back to UTC.
   */
  function formatTime(iso, tz = activeTimezone) {
    if (iso == null || iso === '') return '—';
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return '—';
    const build = zone => new Intl.DateTimeFormat('en-GB', {
      timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit',
      minute: '2-digit', second: '2-digit', hourCycle: 'h23', timeZoneName: 'short',
    });
    let formatter;
    try { formatter = build(tz === 'local' ? undefined : tz); } catch (_) { formatter = build('UTC'); }
    const parts = Object.fromEntries(formatter.formatToParts(date).map(p => [p.type, p.value]));
    return `${parts.year}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute}:${parts.second} ${parts.timeZoneName}`;
  }

  function debounce(fn, wait = 250) {
    let timer;
    return function (...args) {
      clearTimeout(timer);
      timer = setTimeout(() => fn.apply(this, args), wait);
    };
  }

  // ---------------------------------------------------------------------------
  // Portfolio & History pure helpers (Requirements 3.5, 3.6, 13.3, 13.4, 13.7),
  // exported as AQ.portfolio. Money arithmetic is exact: decimal strings are
  // parsed into a BigInt coefficient `n` and a decimal scale `s` (value =
  // n / 10^s). No float conversion is used for money.
  // ---------------------------------------------------------------------------
  const DECIMAL_TEXT = /^([+-]?)(?:(\d+)(?:\.(\d*))?|\.(\d+))(?:[eE]([+-]?\d+))?$/;
  const MAX_DECIMAL_EXPONENT = 400; // bounds BigInt sizes; larger exponents fail closed (null)

  /**
   * parseDecimal(value) -> {n: BigInt, s: integer >= 0} or null.
   * Accepts finite numbers and trimmed decimal strings such as Python str(Decimal)
   * produces ('12.50', '-3', '1E+2', '0E-8'). Anything else (null, '', 'NaN',
   * 'Infinity', '1,000', objects) -> null.
   */
  function parseDecimal(value) {
    let text;
    if (typeof value === 'number') {
      if (!Number.isFinite(value)) return null;
      text = String(value);
    } else if (typeof value === 'string') {
      text = value.trim();
    } else {
      return null;
    }
    const match = DECIMAL_TEXT.exec(text);
    if (!match) return null;
    const [, sign, whole, fracAfterWhole, fracOnly, exponent] = match;
    const fraction = fracOnly !== undefined ? fracOnly : (fracAfterWhole || '');
    const exp = exponent === undefined ? 0 : Number(exponent);
    if (!Number.isSafeInteger(exp) || Math.abs(exp) > MAX_DECIMAL_EXPONENT) return null;
    let n = BigInt(((whole || '') + fraction) || '0');
    let s = fraction.length - exp;
    if (s < 0) {
      n *= 10n ** BigInt(-s);
      s = 0;
    }
    return {n: sign === '-' ? -n : n, s};
  }

  const DECIMAL_ZERO = Object.freeze({n: 0n, s: 0});
  const decRescale = (d, s) => (s > d.s ? {n: d.n * 10n ** BigInt(s - d.s), s} : d);
  function decAdd(a, b) {
    const s = Math.max(a.s, b.s);
    return {n: decRescale(a, s).n + decRescale(b, s).n, s};
  }
  const decAbs = d => ({n: d.n < 0n ? -d.n : d.n, s: d.s});
  const decMul = (a, b) => ({n: a.n * b.n, s: a.s + b.s});

  /** decString(d) -> plain decimal string with exactly d.s fraction digits ('-1.50', '0', '12.000'). */
  function decString(d) {
    const negative = d.n < 0n;
    let digits = (negative ? -d.n : d.n).toString();
    if (d.s > 0) {
      digits = digits.padStart(d.s + 1, '0');
      digits = `${digits.slice(0, -d.s)}.${digits.slice(-d.s)}`;
    }
    return (negative ? '-' : '') + digits;
  }

  /**
   * decDivide(a, b, places=2) -> a / b rounded ROUND_HALF_UP (ties away from zero,
   * the Paper_Engine `_q` rule) to `places` fraction digits, computed exactly from
   * the integer coefficients. null when b is zero.
   */
  function decDivide(a, b, places = 2) {
    if (b.n === 0n) return null;
    let num = a.n * 10n ** BigInt(b.s + places);
    let den = b.n * 10n ** BigInt(a.s);
    if (den < 0n) {
      num = -num;
      den = -den;
    }
    const negative = num < 0n;
    const magnitude = negative ? -num : num;
    let q = magnitude / den;
    if ((magnitude % den) * 2n >= den) q += 1n;
    return {n: negative ? -q : q, s: places};
  }

  /** sumDecimal(values) -> exact decimal-string sum, '0' for an empty list, null if any value is not a decimal. */
  function sumDecimal(values) {
    let total = DECIMAL_ZERO;
    for (const value of Array.isArray(values) ? values : []) {
      const parsed = parseDecimal(value);
      if (!parsed) return null;
      total = decAdd(total, parsed);
    }
    return decString(total);
  }

  /** multiplyDecimal(a, b) -> exact product string (e.g. notional = qty x fill price), null if either is invalid. */
  function multiplyDecimal(a, b) {
    const x = parseDecimal(a);
    const y = parseDecimal(b);
    return x && y ? decString(decMul(x, y)) : null;
  }

  /** decimalSign(value) -> 1, -1 or 0 (0 also for an absent or invalid value). */
  function decimalSign(value) {
    const parsed = parseDecimal(value);
    if (!parsed || parsed.n === 0n) return 0;
    return parsed.n > 0n ? 1 : -1;
  }

  const NO_CLOSED_TRADES = 'No closed trades';
  const NO_LOSING_TRADES = 'No losing trades';

  /**
   * portfolioMetrics(closedPositions) -> frozen performance metrics computed from
   * each closed position's `realized_pnl` (Req 13.3):
   *   total       = wins + losses + breakeven (positions with a valid realized_pnl)
   *   unavailable = positions whose realized_pnl is not a finite decimal (excluded)
   *   gross_profit = sum of positive PnL; gross_loss = sum of |negative PnL|;
   *   total_realized = sum of all valid PnL (exact decimal strings)
   *   win_rate_pct = wins / total * 100, avg_realized = total_realized / total,
   *   profit_factor = gross_profit / gross_loss, each rounded half-up to 2 places
   *   (null when undefined).
   * labels (display strings):
   *   win_rate:      'No closed trades' when total = 0 (Req 3.6), else '<pct>%'
   *   profit_factor: 'No closed trades' when total = 0; the ratio when gross_loss > 0;
   *                  'No losing trades' when gross_loss = 0 and gross_profit > 0 (Req 3.5);
   *                  '—' when every closed trade broke even
   *   avg_realized:  'No closed trades' when total = 0, else the decimal string
   */
  function portfolioMetrics(closedPositions) {
    const list = Array.isArray(closedPositions) ? closedPositions : [];
    let wins = 0;
    let losses = 0;
    let breakeven = 0;
    let unavailable = 0;
    let grossProfit = DECIMAL_ZERO;
    let grossLoss = DECIMAL_ZERO;
    let totalRealized = DECIMAL_ZERO;
    for (const position of list) {
      const pnl = isPlainRecord(position) ? parseDecimal(position.realized_pnl) : null;
      if (!pnl) {
        unavailable += 1;
        continue;
      }
      totalRealized = decAdd(totalRealized, pnl);
      if (pnl.n > 0n) {
        wins += 1;
        grossProfit = decAdd(grossProfit, pnl);
      } else if (pnl.n < 0n) {
        losses += 1;
        grossLoss = decAdd(grossLoss, decAbs(pnl));
      } else {
        breakeven += 1;
      }
    }
    const total = wins + losses + breakeven;
    const count = {n: BigInt(total), s: 0};
    const winRate = total > 0 ? decString(decDivide({n: BigInt(wins) * 100n, s: 0}, count, 2)) : null;
    const average = total > 0 ? decString(decDivide(totalRealized, count, 2)) : null;
    const factor = grossLoss.n > 0n ? decString(decDivide(grossProfit, grossLoss, 2)) : null;
    let profitFactorLabel;
    if (total === 0) profitFactorLabel = NO_CLOSED_TRADES;
    else if (factor !== null) profitFactorLabel = factor;
    else if (grossProfit.n > 0n) profitFactorLabel = NO_LOSING_TRADES;
    else profitFactorLabel = DASH;
    return Object.freeze({
      total, wins, losses, breakeven, unavailable,
      gross_profit: decString(grossProfit),
      gross_loss: decString(grossLoss),
      total_realized: decString(totalRealized),
      win_rate_pct: winRate,
      avg_realized: average,
      profit_factor: factor,
      labels: Object.freeze({
        win_rate: winRate === null ? NO_CLOSED_TRADES : `${winRate}%`,
        profit_factor: profitFactorLabel,
        avg_realized: average === null ? NO_CLOSED_TRADES : average,
      }),
    });
  }

  // Trading journal (Req 13.4). A journal row is a frozen record
  // {id, time, source, symbol, side, status, qty, price, fee, strategy, detail}.
  const JOURNAL_COLUMNS = Object.freeze(['Time', 'Source', 'Symbol', 'Side', 'Status', 'Quantity', 'Price',
    'Fee', 'Strategy', 'Detail']);
  const JOURNAL_FILTERS = Object.freeze(['symbol', 'side', 'status', 'source']);
  const JOURNAL_SOURCES = Object.freeze({order: 'Paper order', decision: 'Runner decision'});
  const textOf = value => (value == null ? '' : String(value));
  const upperText = value => textOf(value).trim().toUpperCase();
  const journalTime = row => {
    const t = Date.parse(row && row.time);
    return Number.isFinite(t) ? t : -Infinity;
  };

  /**
   * filterJournal(rows, filters) -> new array of the rows that match every active
   * filter, newest first. filters: {symbol, side, status, source}; a key is
   * active when its value is neither null/undefined nor ''. A row matches an
   * active filter when String(row[key]) === String(filters[key]) (a missing row
   * field never matches). Rows with an unparseable time sort last; equal times
   * keep their input order. Pure: the input array is not modified.
   */
  function filterJournal(rows, filters) {
    const list = Array.isArray(rows) ? rows : [];
    const chosen = isPlainRecord(filters) ? filters : {};
    const active = JOURNAL_FILTERS
      .filter(key => hasOwn(chosen, key) && chosen[key] != null && chosen[key] !== '')
      .map(key => [key, String(chosen[key])]);
    return list
      .map((row, index) => [row, index])
      .filter(([row]) => isPlainRecord(row) && active.every(([key, value]) =>
        row[key] != null && String(row[key]) === value))
      .sort(([a, i], [b, j]) => {
        const ta = journalTime(a);
        const tb = journalTime(b);
        if (ta === tb) return i - j;
        return tb > ta ? 1 : -1;
      })
      .map(([row]) => row);
  }

  /**
   * journalRows(summary, runnerStatus) -> journal rows, newest first: one per
   * Paper_Engine order (summary.orders) and one per Autonomous_Runner decision
   * (runnerStatus.history). Values are copied from the backend; absent values
   * stay absent (null/'') and are displayed as '—'.
   */
  function journalRows(summary, runner) {
    const rows = [];
    const orders = isPlainRecord(summary) && Array.isArray(summary.orders) ? summary.orders : [];
    orders.forEach((order, index) => {
      if (!isPlainRecord(order)) return;
      rows.push(Object.freeze({
        id: `order:${textOf(order.order_id) || index}`, time: textOf(order.created_utc),
        source: JOURNAL_SOURCES.order, symbol: textOf(order.symbol), side: upperText(order.side),
        status: upperText(order.status), qty: order.qty == null ? null : order.qty,
        price: order.price == null ? null : order.price, fee: order.fee == null ? null : order.fee,
        strategy: order.strategy == null ? null : order.strategy, detail: textOf(order.reason),
      }));
    });
    const history = isPlainRecord(runner) && Array.isArray(runner.history) ? runner.history : [];
    history.forEach((record, index) => {
      if (!isPlainRecord(record)) return;
      const execution = isPlainRecord(record.execution) ? record.execution : {};
      const detail = [record.decision_source, record.reason, execution.reason]
        .filter(value => value != null && value !== '').map(String).join(' · ');
      rows.push(Object.freeze({
        id: `decision:${index}`, time: textOf(record.utc), source: JOURNAL_SOURCES.decision,
        symbol: textOf(record.symbol), side: upperText(record.decision), status: upperText(execution.status),
        qty: null, price: record.price == null ? null : record.price, fee: null, strategy: null, detail,
      }));
    });
    return filterJournal(rows, {});
  }

  /** journalOptions(rows) -> {symbol, side, status, source}: sorted distinct non-empty values for the filter menus. */
  function journalOptions(rows) {
    const out = {};
    for (const key of JOURNAL_FILTERS) {
      const values = new Set();
      for (const row of Array.isArray(rows) ? rows : []) {
        if (isPlainRecord(row) && row[key] != null && row[key] !== '') values.add(String(row[key]));
      }
      out[key] = Object.freeze([...values].sort());
    }
    return Object.freeze(out);
  }

  /** journalCells(row, tz) -> the displayed cell strings, in JOURNAL_COLUMNS order. */
  function journalCells(row, tz) {
    const r = isPlainRecord(row) ? row : {};
    return Object.freeze([
      tz === undefined ? formatTime(r.time) : formatTime(r.time, tz), fmt(r.source), fmt(r.symbol), fmt(r.side),
      fmt(r.status), fmt(r.qty), money(r.price), money(r.fee), fmt(r.strategy), fmt(r.detail),
    ]);
  }

  // The journal rows exactly as last displayed (header + cell strings), so the
  // CSV export reuses the same rows and values (Req 13.7).
  let displayedJournal = Object.freeze({columns: JOURNAL_COLUMNS, rows: Object.freeze([])});
  function setDisplayedJournal(cellRows) {
    const rows = (Array.isArray(cellRows) ? cellRows : []).map(cells =>
      Object.freeze((Array.isArray(cells) ? cells : []).map(textOf)));
    displayedJournal = Object.freeze({columns: JOURNAL_COLUMNS, rows: Object.freeze(rows)});
    return displayedJournal;
  }

  // CSV export (Req 13.7). Every value is written exactly as displayed: cells are
  // NOT prefixed or otherwise altered to defuse spreadsheet formula injection,
  // because the export must equal the displayed values and round-trip through a
  // standard CSV reader (Property 14). Values come from the local paper engine;
  // an operator opening the file in a spreadsheet should treat it as data.
  const CSV_SPECIAL = /[",\r\n]/;
  function csvField(value) {
    const text = textOf(value);
    return CSV_SPECIAL.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  }
  function csvRecord(fields) {
    const list = Array.isArray(fields) ? fields : [];
    // A record holding one empty field is quoted so it is not read back as a blank line.
    if (list.length === 1 && textOf(list[0]) === '') return '""';
    return list.map(csvField).join(',');
  }
  /**
   * toCsv(columns, rows) -> RFC 4180 text: header record of `columns`, then one
   * record per row; comma separator, CRLF after every record; fields containing a
   * comma, double quote, CR or LF are quoted with embedded quotes doubled.
   * Null/undefined become ''. Pure.
   */
  function toCsv(columns, rows) {
    const records = [columns, ...(Array.isArray(rows) ? rows : [])];
    return records.map(record => csvRecord(record) + '\r\n').join('');
  }

  const portfolio = Object.freeze({
    metrics: portfolioMetrics, journalRows, filterJournal, journalOptions, journalCells,
    setDisplayedJournal, displayedJournal: () => displayedJournal, toCsv,
    JOURNAL_COLUMNS, JOURNAL_FILTERS, JOURNAL_SOURCES, NO_CLOSED_TRADES, NO_LOSING_TRADES,
    parseDecimal: value => {
      const parsed = parseDecimal(value);
      return parsed ? decString(parsed) : null;
    },
    sumDecimal, multiplyDecimal, decimalSign,
  });

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ensureToastRegion);
  else ensureToastRegion();

  // Req 17.3: apply stored preferences (or defaults) as soon as the runtime loads.
  try { applyPrefs(loadPrefs()); } catch (_) { /* document not ready for dataset; defaults remain */ }

  if (!Object.prototype.hasOwnProperty.call(window, 'AQ')) {
    Object.defineProperty(window, 'AQ', {
      value: Object.freeze({
        icon, ICON_NAMES, el, button, table, panel, cards, statTile, badge, provenanceBadge,
        PROVENANCE, segmented, emptyState, dialog, toast, alertNear, clearAlert, panelState,
        api, busy, clear, formatTime, debounce, display, srOnly,
        provenance, PROVENANCE_LABELS, fmt, money, signed, isPositiveDecimal, validTicketNumber,
        ERROR_MESSAGES, errorMessage, gatewayReason,
        PREF_KEY, PREF_DEFAULTS, PREF_OPTIONS, normalizePrefs, loadPrefs, savePrefs, applyPrefs,
        portfolio,
      }),
      writable: false, enumerable: true, configurable: false,
    });
  }
})();
