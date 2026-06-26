'use strict';

// ─── Watchlist (in-memory) ─────────────────────────────────────────────────
let watchlist = [];          // [{ symbol, bias, name }]
let monitorTimer = null;
let alertedThisCycle = {};   // symbol → last alert time (ms), prevents repeated beeps

// ─── Scanner ───────────────────────────────────────────────────────────────
async function runScan() {
  const btn    = document.getElementById('scanBtn');
  const status = document.getElementById('scanStatus');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Scanning…';
  status.textContent = '';

  try {
    const res  = await fetch('/api/scan?top_n=10');
    const json = await res.json();
    if (!res.ok || json.error) { status.textContent = 'Error: ' + (json.error || 'Unknown'); return; }

    renderScanTable('bullishTable', json.bullish, 'BULLISH');
    renderScanTable('bearishTable', json.bearish, 'BEARISH');
    status.textContent = 'Last scanned: ' + new Date().toLocaleTimeString('en-IN', { hour12: false });
  } catch (e) {
    status.textContent = 'Network error: ' + e.message;
  } finally {
    btn.disabled = false;
    btn.innerHTML = '<i class="fa-solid fa-radar me-1"></i> Scan F&O Stocks';
  }
}

function renderScanTable(tableId, stocks, bias) {
  const tbody = document.getElementById(tableId);
  if (!stocks || !stocks.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-3">No data</td></tr>';
    return;
  }
  const isUp = bias === 'BULLISH';
  tbody.innerHTML = stocks.map(s => {
    const sign  = s.pct_change >= 0 ? '+' : '';
    const cls   = s.pct_change >= 0 ? 'td-up' : 'td-down';
    const arrow = s.pct_change >= 0 ? '▲' : '▼';
    const inWL  = watchlist.some(w => w.symbol === s.symbol);
    return `<tr class="${isUp ? 'row-bullish' : 'row-bearish'}">
      <td><strong>${s.symbol}</strong> <span class="${cls}">${arrow}</span></td>
      <td class="text-end">${s.ltp.toFixed(2)}</td>
      <td class="text-end ${cls} fw-bold">${sign}${s.pct_change.toFixed(2)}%</td>
      <td class="text-end text-muted">${s.prev_close.toFixed(2)}</td>
      <td class="text-end">
        <span class="bias-badge ${isUp ? 'badge-bull' : 'badge-bear'}">${bias}</span>
        <button class="btn btn-xs ms-1 ${inWL ? 'btn-secondary' : 'btn-outline-accent'}"
                onclick="toggleWatchlist('${s.symbol}','${bias}','${s.name}')"
                id="wl-btn-${s.symbol}">
          ${inWL ? '✓ In List' : '+ Watch'}
        </button>
      </td>
    </tr>`;
  }).join('');
}

// ─── Watchlist Management ──────────────────────────────────────────────────
function toggleWatchlist(symbol, bias, name) {
  const idx = watchlist.findIndex(w => w.symbol === symbol);
  if (idx >= 0) {
    watchlist.splice(idx, 1);
  } else {
    watchlist.push({ symbol, bias, name });
  }
  renderWatchlistChips();
  // update button in scanner table
  const btn = document.getElementById(`wl-btn-${symbol}`);
  if (btn) {
    const inWL = watchlist.some(w => w.symbol === symbol);
    btn.textContent  = inWL ? '✓ In List' : '+ Watch';
    btn.className    = `btn btn-xs ms-1 ${inWL ? 'btn-secondary' : 'btn-outline-accent'}`;
  }
}

function renderWatchlistChips() {
  const container = document.getElementById('watchlistChips');
  if (!watchlist.length) {
    container.innerHTML = '<span class="text-muted small">No stocks added yet. Go to Scanner and click "+ Watch".</span>';
    return;
  }
  container.innerHTML = watchlist.map(w => `
    <span class="wl-chip ${w.bias === 'BULLISH' ? 'chip-bull' : 'chip-bear'}">
      ${w.symbol} <span class="text-muted">(${w.bias === 'BULLISH' ? 'BULL' : 'BEAR'})</span>
      <button onclick="removeFromWatchlist('${w.symbol}')" title="Remove">×</button>
    </span>`).join('');
}

function removeFromWatchlist(symbol) {
  watchlist = watchlist.filter(w => w.symbol !== symbol);
  renderWatchlistChips();
}

function clearWatchlist() {
  watchlist = [];
  renderWatchlistChips();
}

// ─── Monitor ───────────────────────────────────────────────────────────────
function startMonitor() {
  if (!watchlist.length) { alert('Add stocks to watchlist first.'); return; }
  if (monitorTimer) return;

  document.getElementById('startMonBtn').classList.add('d-none');
  document.getElementById('stopMonBtn').classList.remove('d-none');
  document.getElementById('monitorStatus').textContent = 'Monitoring…';

  requestNotifPermission();
  pollMonitor();                              // immediate first poll
  monitorTimer = setInterval(pollMonitor, 5 * 60 * 1000);   // every 5 min
}

function stopMonitor() {
  clearInterval(monitorTimer);
  monitorTimer = null;
  document.getElementById('startMonBtn').classList.remove('d-none');
  document.getElementById('stopMonBtn').classList.add('d-none');
  document.getElementById('monitorStatus').textContent = 'Stopped';
}

async function pollMonitor() {
  const symbols = watchlist.map(w => w.symbol).join(',');
  const biases  = watchlist.map(w => w.bias).join(',');
  document.getElementById('monitorStatus').textContent =
    'Polling… ' + new Date().toLocaleTimeString('en-IN', { hour12: false });

  try {
    const res  = await fetch(`/api/monitor?symbols=${encodeURIComponent(symbols)}&biases=${encodeURIComponent(biases)}`);
    const json = await res.json();
    if (!res.ok || json.error) {
      document.getElementById('monitorStatus').textContent = 'Error: ' + (json.error || 'Unknown');
      return;
    }
    json.results.forEach(item => {
      if (item.error) return;
      updateEmaStatusRow(item);
      if (item.alert) fireAlert(item);
    });
    document.getElementById('monitorStatus').textContent =
      'Last polled: ' + (json.scanned_at || new Date().toLocaleTimeString('en-IN', { hour12: false }));
  } catch (e) {
    document.getElementById('monitorStatus').textContent = 'Network error: ' + e.message;
  }
}

// ─── EMA status mini-table ─────────────────────────────────────────────────
function updateEmaStatusRow(item) {
  const tableBody = document.getElementById('emaStatusTable');
  const rowId     = `ema-row-${item.symbol}`;
  const touchCls  = item.alert ? (item.alert_type === 'CALL' ? 'td-up' : 'td-down') : '';
  const touchTxt  = item.alert ? `<strong class="${touchCls}">⚡ ${item.alert_type}</strong>` : '—';
  const html = `<tr id="${rowId}">
    <td><strong>${item.symbol}</strong></td>
    <td class="${item.bias === 'BULLISH' ? 'td-up' : 'td-down'}">${item.bias}</td>
    <td class="text-end">${item.last_close ?? '—'}</td>
    <td class="text-end">${item.ema_value ?? '—'}</td>
    <td class="text-end">${item.last_low ?? '—'} / ${item.last_high ?? '—'}</td>
    <td class="text-center">${touchTxt}</td>
  </tr>`;

  const existing = document.getElementById(rowId);
  if (existing) { existing.outerHTML = html; }
  else          { tableBody.insertAdjacentHTML('beforeend', html); }
}

// ─── Alert ─────────────────────────────────────────────────────────────────
function fireAlert(item) {
  const now   = Date.now();
  const last  = alertedThisCycle[item.symbol] || 0;
  if (now - last < 5 * 60 * 1000) return;   // debounce: once per 5 min per symbol
  alertedThisCycle[item.symbol] = now;

  const time = new Date().toLocaleTimeString('en-IN', { hour12: false });
  playBeep(item.alert_type === 'CALL');
  appendAlertLog(time, item.symbol, item.alert_type, item.last_close, item.ema_value);
  sendBrowserNotification(item.symbol, item.alert_type, item.last_close, item.ema_value);
  flashAlertBadge();
}

function appendAlertLog(time, symbol, type, price, ema) {
  const log  = document.getElementById('alertLog');
  const isCa = type === 'CALL';
  const row  = document.createElement('tr');
  row.className = 'alert-flash';
  row.innerHTML = `
    <td>${time}</td>
    <td><strong>${symbol}</strong></td>
    <td class="${isCa ? 'td-up' : 'td-down'} fw-bold">${isCa ? '🟢' : '🔴'} ${type}</td>
    <td class="text-end">${price}</td>
    <td class="text-end">${ema}</td>`;
  log.prepend(row);
  setTimeout(() => row.classList.remove('alert-flash'), 3000);
}

function flashAlertBadge() {
  const badge = document.getElementById('alertBadge');
  if (!badge) return;
  badge.classList.remove('d-none');
  const count = parseInt(badge.textContent || '0', 10) + 1;
  badge.textContent = count;
}

// ─── Audio beep via Web Audio API ─────────────────────────────────────────
function playBeep(isCall) {
  try {
    const ctx  = new (window.AudioContext || window.webkitAudioContext)();
    const osc  = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.frequency.value = isCall ? 880 : 440;   // high pitch = CALL, low = PUT
    osc.type = 'sine';
    gain.gain.setValueAtTime(0.4, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.6);
    osc.start();
    osc.stop(ctx.currentTime + 0.6);
  } catch (_) {}
}

// ─── Browser Notification ─────────────────────────────────────────────────
function requestNotifPermission() {
  if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission();
  }
}

function sendBrowserNotification(symbol, type, price, ema) {
  if (!('Notification' in window) || Notification.permission !== 'granted') return;
  new Notification(`⚡ EMA Touch: ${symbol}`, {
    body: `${type} Signal — LTP: ${price} | 20 EMA: ${ema}`,
    icon: '/static/favicon.ico',
    tag:  symbol,
  });
}
