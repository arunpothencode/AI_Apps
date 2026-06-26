'use strict';

// ─── Credential management ─────────────────────────────────────────────────

async function checkConnectionStatus() {
  try {
    const res  = await fetch('/api/connection-status');
    const json = await res.json();
    updateNavConnectionUI(json.connected);
    // Pre-fill client ID in modal (token is never returned from server)
    if (json.client_id) document.getElementById('credClientId').value = json.client_id;
    if (json.connected) {
      loadFunds();
    } else {
      // Auto-open modal so the user can connect right away
      new bootstrap.Modal(document.getElementById('credModal')).show();
    }
  } catch (_) {}
}

function updateNavConnectionUI(connected) {
  document.getElementById('btnConnect').style.display       = connected ? 'none' : '';
  document.getElementById('connNavConnected').classList.toggle('d-none', !connected);
}

async function saveCredentials() {
  const clientId    = document.getElementById('credClientId').value.trim();
  const accessToken = document.getElementById('credToken').value.trim();
  const btn         = document.getElementById('credSaveBtn');

  if (!clientId || !accessToken) {
    showCredStatus('Both Client ID and Access Token are required.', 'error');
    return;
  }

  btn.disabled    = true;
  btn.innerHTML   = '<span class="spinner-border spinner-border-sm me-1"></span> Connecting…';
  clearCredStatus();

  try {
    const res  = await fetch('/api/credentials', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ client_id: clientId, access_token: accessToken }),
    });
    const json = await res.json();

    if (!res.ok || json.error) {
      showCredStatus(json.error || 'Connection failed.', 'error');
    } else {
      showCredStatus('Connected successfully!', 'success');
      updateNavConnectionUI(true);
      document.getElementById('credToken').value = '';   // clear token from DOM
      setTimeout(() => {
        bootstrap.Modal.getInstance(document.getElementById('credModal')).hide();
        clearCredStatus();
        loadFunds();
      }, 900);
    }
  } catch (e) {
    showCredStatus('Network error: ' + e.message, 'error');
  } finally {
    btn.disabled  = false;
    btn.innerHTML = '<i class="fa-solid fa-plug me-1"></i> Test & Connect';
  }
}

async function disconnectDhan() {
  await fetch('/api/disconnect', { method: 'POST' });
  updateNavConnectionUI(false);
  // Reset fund banner
  const dot = document.getElementById('connDot');
  if (dot) dot.className = 'conn-dot conn-error';
  const label = document.getElementById('connLabel');
  if (label) label.textContent = 'Disconnected — click Connect to re-enter token';
  const details = document.getElementById('fundDetails');
  if (details) details.classList.add('d-none');
  // Open the modal so user can reconnect immediately
  new bootstrap.Modal(document.getElementById('credModal')).show();
}

function toggleTokenVisibility() {
  const input = document.getElementById('credToken');
  const icon  = document.getElementById('tokenEyeIcon');
  if (input.type === 'password') {
    input.type = 'text';
    icon.className = 'fa-solid fa-eye-slash';
  } else {
    input.type = 'password';
    icon.className = 'fa-solid fa-eye';
  }
}

function showCredStatus(msg, type) {
  const el = document.getElementById('credStatus');
  el.textContent = msg;
  el.className   = `rounded p-2 small mt-2 ${type === 'error' ? 'cred-status-error' : 'cred-status-ok'}`;
}
function clearCredStatus() {
  const el = document.getElementById('credStatus');
  el.textContent = '';
  el.className   = 'd-none';
}

// Also allow Enter key inside token field to submit
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('credToken').addEventListener('keydown', e => {
    if (e.key === 'Enter') saveCredentials();
  });
  checkConnectionStatus();
});

// ─── Fund Balance / Connection Check ──────────────────────────────────────
async function loadFunds() {
  const dot     = document.getElementById('connDot');
  const label   = document.getElementById('connLabel');
  const details = document.getElementById('fundDetails');
  const icon    = document.getElementById('refreshIcon');

  dot.className = 'conn-dot conn-checking';
  label.textContent = 'Checking connection…';
  icon.classList.add('fa-spin');

  try {
    const res  = await fetch('/api/funds');
    const json = await res.json();

    icon.classList.remove('fa-spin');

    if (!res.ok || json.error) {
      dot.className     = 'conn-dot conn-error';
      label.textContent = `Connection failed: ${json.error}`;
      details.classList.add('d-none');
      return;
    }

    dot.className     = 'conn-dot conn-ok';
    label.textContent = 'Connected to Dhan API';
    details.classList.remove('d-none');

    const d = json.data || {};
    const rupee = (v) => v != null ? `₹ ${Number(v).toLocaleString('en-IN', { minimumFractionDigits: 2 })}` : '—';

    document.getElementById('fAvailable').textContent  = rupee(d.availabelBalance ?? d.availableBalance);
    document.getElementById('fUsed').textContent       = rupee(d.utilizedAmount);
    document.getElementById('fOpening').textContent    = rupee(d.sodLimit);
    document.getElementById('fCollateral').textContent = rupee(d.collateralAmount);
    document.getElementById('fPayin').textContent      = rupee(d.receiveableAmount);
    document.getElementById('fWithdraw').textContent   = rupee(d.withdrawableBalance);

  } catch (err) {
    icon.classList.remove('fa-spin');
    dot.className     = 'conn-dot conn-error';
    label.textContent = `Network error: ${err.message}`;
    details.classList.add('d-none');
  }
}

// (connection check + auto-open modal is handled by checkConnectionStatus above)

// ─── Live Clock ────────────────────────────────────────────────────────────
(function clock() {
  const el = document.getElementById('clock');
  if (!el) return;
  const tick = () => {
    const now = new Date();
    el.textContent = now.toLocaleTimeString('en-IN', { hour12: false });
  };
  tick();
  setInterval(tick, 1000);
})();

// ─── Default dates (last 6 months) ────────────────────────────────────────
(function setDefaultDates() {
  const today = new Date();
  const sixMonthsAgo = new Date(today);
  sixMonthsAgo.setMonth(today.getMonth() - 6);

  document.getElementById('toDate').value   = formatDate(today);
  document.getElementById('fromDate').value = formatDate(sixMonthsAgo);
})();

function formatDate(d) {
  return d.toISOString().split('T')[0];
}

// ─── Toggle interval selector based on data type ───────────────────────────
document.getElementById('dataType').addEventListener('change', function () {
  const group = document.getElementById('intervalGroup');
  group.style.display = this.value === 'intraday' ? '' : 'none';
});
document.getElementById('intervalGroup').style.display = 'none';

// ─── Stock Autocomplete ────────────────────────────────────────────────────
let selectedStock = null;

const searchInput = document.getElementById('stockSearch');
const dropdown    = document.getElementById('stockDropdown');

searchInput.addEventListener('input', function () {
  const q = this.value.trim().toLowerCase();
  if (!q) { dropdown.classList.add('d-none'); return; }

  const matches = STOCKS.filter(s =>
    s.symbol.toLowerCase().includes(q) || s.name.toLowerCase().includes(q)
  ).slice(0, 10);

  if (!matches.length) { dropdown.classList.add('d-none'); return; }

  dropdown.innerHTML = matches.map((s, i) => `
    <div class="stock-dropdown-item" data-idx="${i}" onclick="selectStock(${STOCKS.indexOf(s)})">
      <span>
        <span class="symbol">${s.symbol}</span>
        ${s.instrument === 'INDEX' ? '<span class="badge-idx">IDX</span>' : ''}
        <br><span class="name">${s.name}</span>
      </span>
      <span class="text-muted" style="font-size:0.72rem;">${s.exchange}</span>
    </div>
  `).join('');

  dropdown.classList.remove('d-none');
});

document.addEventListener('click', (e) => {
  if (!e.target.closest('#stockSearch') && !e.target.closest('#stockDropdown')) {
    dropdown.classList.add('d-none');
  }
});

function selectStock(idx) {
  const s = STOCKS[idx];
  selectedStock = s;
  searchInput.value = `${s.symbol} — ${s.name}`;
  document.getElementById('securityId').value    = s.security_id;
  document.getElementById('exchangeSeg').value   = s.exchange;
  document.getElementById('instrumentType').value = s.instrument;
  dropdown.classList.add('d-none');
}

// ─── Fetch & Render ────────────────────────────────────────────────────────
let chartData = null;   // store for CSV export

async function fetchData() {
  const secId      = document.getElementById('securityId').value;
  const exchange   = document.getElementById('exchangeSeg').value;
  const instrument = document.getElementById('instrumentType').value;
  const fromDate   = document.getElementById('fromDate').value;
  const toDate     = document.getElementById('toDate').value;
  const dataType   = document.getElementById('dataType').value;
  const interval   = document.getElementById('interval').value;

  if (!secId)    { alert('Please select a stock or index first.'); return; }
  if (!fromDate || !toDate) { alert('Please select date range.'); return; }

  showLoading();

  try {
    const params = new URLSearchParams({ security_id: secId, exchange, instrument,
      from_date: fromDate, to_date: toDate, data_type: dataType, interval });
    const res  = await fetch(`/api/historical?${params}`);
    const json = await res.json();

    if (!res.ok || json.error) {
      showError(json.error || 'Unknown error');
      return;
    }

    chartData = json;
    renderChart(json, selectedStock ? selectedStock.symbol : `#${secId}`);
    renderStats(json);
    renderTable(json);

  } catch (err) {
    showError('Network error: ' + err.message);
  }
}

// ─── Chart rendering ───────────────────────────────────────────────────────
function renderChart(data, title) {
  const candle = {
    type:        'candlestick',
    x:           data.timestamps,
    open:        data.open,
    high:        data.high,
    low:         data.low,
    close:       data.close,
    name:        title,
    increasing:  { line: { color: '#3fb950' }, fillcolor: '#3fb950' },
    decreasing:  { line: { color: '#f85149' }, fillcolor: '#f85149' },
    whiskerwidth: 0.2,
  };

  const layout = {
    title: {
      text:  title,
      font:  { color: '#e6edf3', size: 15 },
      x: 0.01,
    },
    paper_bgcolor: '#1c2128',
    plot_bgcolor:  '#1c2128',
    xaxis: {
      color:       '#8b949e',
      gridcolor:   '#21262d',
      rangeslider: { visible: false },
      type:        'category',
      tickfont:    { size: 10, color: '#8b949e' },
      nticks:      12,
    },
    yaxis: {
      color:     '#8b949e',
      gridcolor: '#21262d',
      tickfont:  { size: 10, color: '#8b949e' },
      side:      'right',
    },
    margin: { l: 10, r: 60, t: 40, b: 30 },
    showlegend: false,
    hovermode:  'x unified',
    hoverlabel: {
      bgcolor:   '#161b22',
      bordercolor: '#30363d',
      font:      { color: '#e6edf3', size: 11 },
    },
  };

  const config = {
    displayModeBar: true,
    modeBarButtonsToRemove: ['lasso2d', 'select2d', 'toImage'],
    displaylogo: false,
    responsive:  true,
  };

  document.getElementById('candleChart').style.display = 'block';
  Plotly.newPlot('candleChart', [candle], layout, config);

  // Volume bar chart
  const colors = data.close.map((c, i) => i === 0
    ? '#8b949e'
    : c >= data.open[i] ? '#3fb95080' : '#f8514980');

  const volBar = {
    type:    'bar',
    x:       data.timestamps,
    y:       data.volume,
    marker:  { color: colors },
    name:    'Volume',
    hovertemplate: '%{y:,.0f}<extra></extra>',
  };

  const volLayout = {
    paper_bgcolor: '#1c2128',
    plot_bgcolor:  '#1c2128',
    xaxis: {
      color:     '#8b949e',
      gridcolor: '#21262d',
      type:      'category',
      tickfont:  { size: 9, color: '#8b949e' },
      nticks:    12,
    },
    yaxis: {
      color:     '#8b949e',
      gridcolor: '#21262d',
      tickfont:  { size: 9, color: '#8b949e' },
      side:      'right',
    },
    margin:     { l: 10, r: 60, t: 5, b: 30 },
    showlegend: false,
    hovermode:  'x unified',
  };

  document.getElementById('volumeSection').style.display = '';
  Plotly.newPlot('volumeChart', [volBar], volLayout, { ...config, displayModeBar: false });
}

// ─── Stats ─────────────────────────────────────────────────────────────────
function renderStats(data) {
  const closes  = data.close;
  const highs   = data.high;
  const lows    = data.low;
  if (!closes.length) return;

  const last  = closes[closes.length - 1];
  const first = closes[0];
  const change     = last - first;
  const changePct  = ((change / first) * 100).toFixed(2);
  const periodHigh = Math.max(...highs).toFixed(2);
  const periodLow  = Math.min(...lows).toFixed(2);

  document.getElementById('statClose').textContent  = last.toFixed(2);
  const changeEl = document.getElementById('statChange');
  changeEl.textContent  = `${change >= 0 ? '+' : ''}${change.toFixed(2)} (${changePct}%)`;
  changeEl.className    = `stat-value ${change >= 0 ? 'stat-positive' : 'stat-negative'}`;
  document.getElementById('statHigh').textContent   = periodHigh;
  document.getElementById('statLow').textContent    = periodLow;

  document.getElementById('statsRow').style.display = '';
}

// ─── Table ─────────────────────────────────────────────────────────────────
function renderTable(data) {
  const tbody = document.getElementById('dataTable');
  const rows  = data.timestamps.map((ts, i) => {
    const isUp = data.close[i] >= data.open[i];
    const cls  = isUp ? 'td-up' : 'td-down';
    return `<tr>
      <td>${ts}</td>
      <td class="text-end">${fmt(data.open[i])}</td>
      <td class="text-end ${cls}">${fmt(data.high[i])}</td>
      <td class="text-end ${cls}">${fmt(data.low[i])}</td>
      <td class="text-end fw-semibold ${cls}">${fmt(data.close[i])}</td>
      <td class="text-end">${(data.volume[i] || 0).toLocaleString()}</td>
    </tr>`;
  });
  tbody.innerHTML = rows.reverse().join('');   // most recent first
  document.getElementById('tableSection').style.display = '';
}

function fmt(n) { return (n || 0).toFixed(2); }

// ─── CSV download ──────────────────────────────────────────────────────────
function downloadCSV() {
  if (!chartData) return;
  const rows = ['Date/Time,Open,High,Low,Close,Volume'];
  chartData.timestamps.forEach((ts, i) => {
    rows.push([ts, chartData.open[i], chartData.high[i],
               chartData.low[i], chartData.close[i], chartData.volume[i]].join(','));
  });
  const blob = new Blob([rows.join('\n')], { type: 'text/csv' });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url;
  a.download = `stock_data_${Date.now()}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

// ─── UI state helpers ──────────────────────────────────────────────────────
function showLoading() {
  document.getElementById('emptyState').classList.add('d-none');
  document.getElementById('loadingState').classList.remove('d-none');
  document.getElementById('errorState').classList.add('d-none');
  document.getElementById('candleChart').style.display = 'none';
  document.getElementById('statsRow').style.display    = 'none';
  document.getElementById('volumeSection').style.display = 'none';
  document.getElementById('tableSection').style.display  = 'none';
}

function showError(msg) {
  document.getElementById('loadingState').classList.add('d-none');
  document.getElementById('errorState').classList.remove('d-none');
  document.getElementById('errorMsg').textContent = msg;
}
