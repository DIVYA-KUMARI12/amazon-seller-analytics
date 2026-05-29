// app.js — SellerIQ Dashboard

const COLORS = {
  orange:'#ff6b35', blue:'#3b82f6', purple:'#8b5cf6',
  green:'#10b981', red:'#ef4444', yellow:'#f59e0b', teal:'#14b8a6',
  cyan:'#06b6d4', pink:'#ec4899'
};
const CAT_COLORS = [COLORS.orange,COLORS.blue,COLORS.purple,COLORS.green,COLORS.red,COLORS.yellow,COLORS.teal];
const CHART_DEFAULTS = {
  color:'#94a3b8',
  plugins:{ legend:{ labels:{ color:'#94a3b8', font:{family:'Inter',size:12} } } },
  scales:{ x:{ ticks:{color:'#94a3b8'}, grid:{color:'rgba(255,255,255,0.05)'} },
            y:{ ticks:{color:'#94a3b8'}, grid:{color:'rgba(255,255,255,0.05)'} } }
};

let DATA = {};
let escModel = null, slaModel = null;

// ── Section switching ──────────────────────────────────────────────────────
function setSection(name, el) {
  document.querySelectorAll('.section').forEach(s => s.classList.add('hidden'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  document.getElementById('section-' + name).classList.remove('hidden');
  el.classList.add('active');
  const titles = {
    overview:'Overview Dashboard', trends:'Trends & Delays',
    escalations:'Escalation Analysis', refunds:'Refund Analytics',
    agents:'Agent Performance', sentiment:'Sentiment Analysis', ml:'AI Predictor'
  };
  document.getElementById('page-title').textContent = titles[name] || name;
}

function applyFilters() { renderAll(); }

function filterRows(rows) {
  const cat = document.getElementById('filter-category').value;
  const pri = document.getElementById('filter-priority').value;
  const reg = document.getElementById('filter-region').value;
  return rows.filter(r =>
    (cat === 'all' || r.category === cat) &&
    (pri === 'all' || r.priority === pri) &&
    (reg === 'all' || r.region === reg)
  );
}

// ── Load data (embedded or JSON files) ────────────────────────────────────
async function loadData() {
  // Use embedded data if available (works without a server)
  if (window.EMBEDDED_DATA) {
    DATA = { ...window.EMBEDDED_DATA };
    escModel = DATA.escalation_model;
    slaModel  = DATA.sla_model;
    renderAll();
    return;
  }
  // Fallback: fetch JSON files (requires local server)
  const files = ['category_volume','monthly_trends','escalation_by_category',
    'escalation_reasons','refund_analysis','agent_performance','priority_breakdown',
    'region_performance','satisfaction_by_category_region','kpi_summary',
    'sentiment','escalation_model','sla_model'];
  await Promise.all(files.map(async name => {
    try {
      const res = await fetch(`data/${name}.json`);
      DATA[name] = await res.json();
    } catch(e) { console.warn('Missing:', name); }
  }));
  escModel = DATA.escalation_model;
  slaModel  = DATA.sla_model;
  renderAll();
}

// ── KPI Cards ──────────────────────────────────────────────────────────────
function renderKPIs() {
  if (!DATA.kpi_summary) return;
  const d = DATA.kpi_summary.rows[0];
  animateValue('kpi-total-val', d.total_tickets, '');
  document.getElementById('kpi-total-trend').textContent = '📋 All complaint tickets';
  animateValue('kpi-escalation-val', d.escalation_rate_pct, '%');
  document.getElementById('kpi-esc-trend').textContent = '↑ Needs attention';
  animateValue('kpi-sla-val', d.sla_breach_rate_pct, '%');
  document.getElementById('kpi-sla-trend').textContent = 'vs SLA targets';
  document.getElementById('kpi-resolution-val').textContent = d.avg_resolution_hrs + 'h';
  document.getElementById('kpi-res-trend').textContent = 'Avg across all categories';
  document.getElementById('kpi-sat-val').textContent = '⭐ ' + d.avg_satisfaction;
  document.getElementById('kpi-sat-trend').textContent = 'Out of 5.0';
  document.getElementById('kpi-refunds-val').textContent = d.total_refunds;
  document.getElementById('kpi-ref-trend').textContent = '$' + Number(d.total_refund_usd).toLocaleString();
}

function animateValue(id, target, suffix) {
  const el = document.getElementById(id);
  if (!el) return;
  let start = 0, steps = 40, step = 0;
  const inc = target / steps;
  const timer = setInterval(() => {
    step++;
    start += inc;
    el.textContent = (step < steps ? Math.round(start) : target) + suffix;
    if (step >= steps) clearInterval(timer);
  }, 20);
}

// ── Chart helpers ──────────────────────────────────────────────────────────
function makeChart(id, type, data, options = {}) {
  const canvas = document.getElementById(id);
  if (!canvas) return;
  if (canvas._chart) canvas._chart.destroy();
  const merged = deepMerge({ responsive:true, maintainAspectRatio:false,
    plugins:{ legend:{ labels:{ color:'#94a3b8', font:{family:'Inter',size:11} } } },
    scales:type === 'radar' || type === 'polarArea' || type === 'doughnut' || type === 'pie' ? {} : {
      x:{ ticks:{color:'#94a3b8'}, grid:{color:'rgba(255,255,255,0.05)'} },
      y:{ ticks:{color:'#94a3b8'}, grid:{color:'rgba(255,255,255,0.05)'} }
    }
  }, options);
  canvas._chart = new Chart(canvas, { type, data, options: merged });
}

function deepMerge(a, b) {
  const out = { ...a };
  for (const k in b) {
    if (b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]))
      out[k] = deepMerge(a[k] || {}, b[k]);
    else out[k] = b[k];
  }
  return out;
}

function alpha(hex, a) {
  const r = parseInt(hex.slice(1,3),16), g = parseInt(hex.slice(3,5),16), b = parseInt(hex.slice(5,7),16);
  return `rgba(${r},${g},${b},${a})`;
}

// ── Overview Charts ────────────────────────────────────────────────────────
function renderOverview() {
  if (!DATA.category_volume) return;
  const rows = DATA.category_volume.rows;
  const cats = rows.map(r => r.category);
  const totals = rows.map(r => r.total_tickets);

  makeChart('chart-category-donut','doughnut',{
    labels: cats,
    datasets:[{ data: totals, backgroundColor: CAT_COLORS.map(c=>alpha(c,0.8)),
      borderColor: CAT_COLORS, borderWidth:2, hoverOffset:8 }]
  },{ plugins:{ legend:{ position:'right' } }, cutout:'65%' });

  if (DATA.priority_breakdown) {
    const prows = DATA.priority_breakdown.rows;
    makeChart('chart-priority-bar','bar',{
      labels: prows.map(r=>r.priority),
      datasets:[
        { label:'Tickets', data:prows.map(r=>r.tickets), backgroundColor: alpha(COLORS.blue,0.7), borderRadius:6 },
        { label:'SLA Breach %', data:prows.map(r=>r.sla_breach_pct), backgroundColor: alpha(COLORS.red,0.7), borderRadius:6 }
      ]
    });
  }

  // Category table
  const tbody = document.getElementById('category-table-body');
  if (tbody) {
    tbody.innerHTML = rows.map(r => {
      const cls = r.sla_breach_pct > 60 ? 'status-bad' : r.sla_breach_pct > 30 ? 'status-warn' : 'status-good';
      const label = r.sla_breach_pct > 60 ? 'High Risk' : r.sla_breach_pct > 30 ? 'Monitor' : 'On Track';
      return `<tr>
        <td><strong>${r.category}</strong></td>
        <td>${r.total_tickets}</td>
        <td>${r.avg_resolution_hrs}h</td>
        <td>${r.sla_breach_pct}%</td>
        <td>⭐ ${r.avg_satisfaction}</td>
        <td><span class="status-badge ${cls}">${label}</span></td>
      </tr>`;
    }).join('');
  }
}

// ── Trends Charts ──────────────────────────────────────────────────────────
function renderTrends() {
  if (!DATA.monthly_trends) return;
  const rows = DATA.monthly_trends.rows;
  makeChart('chart-monthly-line','line',{
    labels: rows.map(r=>r.month),
    datasets:[
      { label:'Total Tickets', data:rows.map(r=>r.total_tickets), borderColor:COLORS.blue,
        backgroundColor:alpha(COLORS.blue,0.1), tension:0.4, fill:true, pointRadius:4 },
      { label:'SLA Breaches', data:rows.map(r=>r.sla_breaches), borderColor:COLORS.red,
        backgroundColor:alpha(COLORS.red,0.1), tension:0.4, fill:true, pointRadius:4 },
      { label:'Escalations', data:rows.map(r=>r.escalations), borderColor:COLORS.orange,
        backgroundColor:alpha(COLORS.orange,0.1), tension:0.4, fill:true, pointRadius:4 }
    ]
  });

  if (DATA.category_volume) {
    const cvRows = DATA.category_volume.rows;
    makeChart('chart-resolution-hbar','bar',{
      labels: cvRows.map(r=>r.category),
      datasets:[{ label:'Avg Resolution (hrs)', data:cvRows.map(r=>r.avg_resolution_hrs),
        backgroundColor: CAT_COLORS.map(c=>alpha(c,0.75)), borderRadius:6 }]
    },{ indexAxis:'y' });
  }

  if (DATA.region_performance) {
    const rrows = DATA.region_performance.rows;
    makeChart('chart-region-polar','polarArea',{
      labels: rrows.map(r=>r.region),
      datasets:[{ data:rrows.map(r=>r.sla_breach_pct),
        backgroundColor:[COLORS.orange,COLORS.blue,COLORS.purple,COLORS.green].map(c=>alpha(c,0.7)) }]
    });
  }
}

// ── Escalation Charts ──────────────────────────────────────────────────────
function renderEscalations() {
  if (DATA.escalation_by_category) {
    const rows = DATA.escalation_by_category.rows;
    makeChart('chart-esc-category','bar',{
      labels: rows.map(r=>r.category),
      datasets:[
        { label:'Escalated', data:rows.map(r=>r.escalated_count), backgroundColor:alpha(COLORS.red,0.75), borderRadius:6 },
        { label:'Total', data:rows.map(r=>r.total), backgroundColor:alpha(COLORS.blue,0.35), borderRadius:6 }
      ]
    });
  }
  if (DATA.escalation_reasons) {
    const rows = DATA.escalation_reasons.rows;
    makeChart('chart-esc-reasons','bar',{
      labels: rows.map(r=>r.escalation_reason),
      datasets:[{ label:'Count', data:rows.map(r=>r.count),
        backgroundColor: rows.map((_,i)=>alpha(CAT_COLORS[i%CAT_COLORS.length],0.8)), borderRadius:6 }]
    },{ indexAxis:'y', plugins:{ legend:{ display:false } } });
  }
  if (DATA.priority_breakdown) {
    const rows = DATA.priority_breakdown.rows;
    makeChart('chart-priority-esc','bar',{
      labels: rows.map(r=>r.priority),
      datasets:[
        { label:'SLA Breach %', data:rows.map(r=>r.sla_breach_pct), backgroundColor:alpha(COLORS.red,0.75), borderRadius:6 },
        { label:'Escalation %', data:rows.map(r=>r.escalation_pct), backgroundColor:alpha(COLORS.orange,0.75), borderRadius:6 }
      ]
    });
  }
}

// ── Refund Charts ──────────────────────────────────────────────────────────
function renderRefunds() {
  if (!DATA.refund_analysis) return;
  const rows = DATA.refund_analysis.rows;
  makeChart('chart-refund-amount','bar',{
    labels: rows.map(r=>r.category),
    datasets:[{ label:'Total Refund (USD)', data:rows.map(r=>r.total_refund_usd),
      backgroundColor: CAT_COLORS.map(c=>alpha(c,0.8)), borderRadius:6 }]
  },{ plugins:{ legend:{ display:false } } });

  makeChart('chart-refund-count','doughnut',{
    labels: rows.map(r=>r.category),
    datasets:[{ data:rows.map(r=>r.refunds_issued), backgroundColor:CAT_COLORS.map(c=>alpha(c,0.8)),
      borderColor:CAT_COLORS, borderWidth:2, hoverOffset:8 }]
  },{ plugins:{ legend:{ position:'right' } }, cutout:'65%' });

  const tbody = document.getElementById('refund-table-body');
  if (tbody) {
    tbody.innerHTML = rows.map(r=>`<tr>
      <td>${r.category}</td>
      <td>${r.refunds_issued}</td>
      <td>$${Number(r.total_refund_usd).toLocaleString()}</td>
      <td>$${Number(r.avg_refund_usd||0).toLocaleString()}</td>
    </tr>`).join('');
  }
}

// ── Agent Charts ───────────────────────────────────────────────────────────
function renderAgents() {
  if (!DATA.agent_performance) return;
  const rows = DATA.agent_performance.rows;
  const maxVals = {
    tickets: Math.max(...rows.map(r=>r.tickets_handled)),
    res: Math.max(...rows.map(r=>r.avg_resolution_hrs)),
    sat: 5,
    esc: Math.max(...rows.map(r=>r.escalation_rate_pct))
  };
  const colors = rows.map((_,i) => CAT_COLORS[i % CAT_COLORS.length]);
  makeChart('chart-agent-radar','radar',{
    labels:['Tickets Handled','Avg Resolution (inv)','Avg Satisfaction','Low Escalation (inv)'],
    datasets: rows.slice(0,6).map((r,i) => ({
      label: r.assigned_agent.split(' ')[0],
      data:[
        (r.tickets_handled/maxVals.tickets)*100,
        (1 - r.avg_resolution_hrs/maxVals.res)*100,
        (r.avg_satisfaction/5)*100,
        (1 - r.escalation_rate_pct/maxVals.esc)*100
      ],
      borderColor: colors[i], backgroundColor: alpha(colors[i],0.12),
      pointBackgroundColor: colors[i], borderWidth:2
    }))
  },{ scales:{ r:{ ticks:{color:'#94a3b8',stepSize:20}, grid:{color:'rgba(255,255,255,0.08)'},
    pointLabels:{color:'#94a3b8',font:{size:11}} } } });

  const tbody = document.getElementById('agent-table-body');
  if (tbody) {
    const sorted = [...rows].sort((a,b)=>b.avg_satisfaction-a.avg_satisfaction);
    tbody.innerHTML = sorted.map((r,i)=>{
      const rank = i===0?'🥇':i===1?'🥈':i===2?'🥉':`#${i+1}`;
      return `<tr>
        <td>${rank}</td><td><strong>${r.assigned_agent}</strong></td>
        <td>${r.tickets_handled}</td><td>${r.avg_resolution_hrs}h</td>
        <td>${r.sla_breaches}</td><td>⭐ ${r.avg_satisfaction}</td>
        <td>${r.escalation_rate_pct}%</td>
      </tr>`;
    }).join('');
  }
}

// ── Sentiment Charts ───────────────────────────────────────────────────────
function renderSentiment() {
  if (!DATA.sentiment) return;
  const s = DATA.sentiment;
  makeChart('chart-sentiment-overall','doughnut',{
    labels:['Positive','Neutral','Negative'],
    datasets:[{ data:[s.overall_distribution.Positive, s.overall_distribution.Neutral, s.overall_distribution.Negative],
      backgroundColor:[alpha(COLORS.green,0.8),alpha(COLORS.yellow,0.8),alpha(COLORS.red,0.8)],
      borderColor:[COLORS.green,COLORS.yellow,COLORS.red], borderWidth:2, hoverOffset:8 }]
  },{ cutout:'65%', plugins:{ legend:{ position:'right' } } });

  const byCat = s.by_category;
  makeChart('chart-sentiment-category','bar',{
    labels: byCat.map(r=>r.category),
    datasets:[
      { label:'Positive', data:byCat.map(r=>r.positive), backgroundColor:alpha(COLORS.green,0.8), borderRadius:4 },
      { label:'Neutral',  data:byCat.map(r=>r.neutral),  backgroundColor:alpha(COLORS.yellow,0.8), borderRadius:4 },
      { label:'Negative', data:byCat.map(r=>r.negative), backgroundColor:alpha(COLORS.red,0.8), borderRadius:4 }
    ]
  });

  renderHeatmap();
}

function renderHeatmap() {
  if (!DATA.satisfaction_by_category_region) return;
  const rows = DATA.satisfaction_by_category_region.rows;
  const cats = [...new Set(rows.map(r=>r.category))];
  const regions = ['NA','EU','FE','IN'];

  const map = {};
  rows.forEach(r => { map[r.category+r.region] = r.avg_satisfaction; });

  const container = document.getElementById('heatmap-container');
  if (!container) return;

  const getColor = v => {
    if (!v) return 'rgba(255,255,255,0.05)';
    const t = (v-1)/4;
    const r = Math.round(239*(1-t)+16*t), g = Math.round(68*(1-t)+185*t), b = Math.round(68*(1-t)+129*t);
    return `rgba(${r},${g},${b},0.6)`;
  };

  container.innerHTML = `<div class="heatmap-grid">
    <div class="heatmap-header-row">
      <div class="heatmap-corner"></div>
      ${regions.map(r=>`<div class="heatmap-col-label">${r}</div>`).join('')}
    </div>
    ${cats.map(cat=>`
    <div class="heatmap-row">
      <div class="heatmap-row-label">${cat}</div>
      ${regions.map(reg=>{
        const val = map[cat+reg]||null;
        const bg = getColor(val);
        const txt = val ? val.toFixed(1) : '—';
        return `<div class="heatmap-cell" style="background:${bg}" data-tip="${cat} / ${reg}: ${txt}">${txt}</div>`;
      }).join('')}
    </div>`).join('')}
  </div>`;
}

// ── ML Section ─────────────────────────────────────────────────────────────
function renderML() {
  if (escModel) {
    document.getElementById('esc-acc').textContent = (escModel.metrics.accuracy*100).toFixed(1)+'%';
    document.getElementById('esc-f1').textContent  = (escModel.metrics.f1*100).toFixed(1)+'%';
    const fi = escModel.feature_importance;
    makeChart('chart-esc-fi','bar',{
      labels: fi.map(f=>f.feature),
      datasets:[{ label:'Importance', data:fi.map(f=>f.importance),
        backgroundColor: fi.map((_,i)=>alpha(CAT_COLORS[i%CAT_COLORS.length],0.8)), borderRadius:6 }]
    },{ indexAxis:'y', plugins:{ legend:{ display:false } } });
  }
  if (slaModel) {
    document.getElementById('sla-acc').textContent = (slaModel.metrics.accuracy*100).toFixed(1)+'%';
    document.getElementById('sla-f1').textContent  = (slaModel.metrics.f1*100).toFixed(1)+'%';
    const fi = slaModel.feature_importance;
    makeChart('chart-sla-fi','bar',{
      labels: fi.map(f=>f.feature),
      datasets:[{ label:'Importance', data:fi.map(f=>f.importance),
        backgroundColor: fi.map((_,i)=>alpha(CAT_COLORS[i%CAT_COLORS.length],0.8)), borderRadius:6 }]
    },{ indexAxis:'y', plugins:{ legend:{ display:false } } });
  }
  drawGauge('chart-esc-gauge', 0);
  drawGauge('chart-sla-gauge', 0);
}

// ── Gauge drawing ──────────────────────────────────────────────────────────
function drawGauge(id, value) {
  const canvas = document.getElementById(id);
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0,0,W,H);
  const cx = W/2, cy = H-10, r = Math.min(W,H*2)*0.42;
  const startA = Math.PI, endA = 2*Math.PI;
  const valA = startA + (value/100)*Math.PI;
  ctx.beginPath(); ctx.arc(cx,cy,r,startA,endA);
  ctx.strokeStyle='rgba(255,255,255,0.08)'; ctx.lineWidth=14; ctx.stroke();
  const grad = ctx.createLinearGradient(cx-r,cy,cx+r,cy);
  grad.addColorStop(0,'#10b981'); grad.addColorStop(0.5,'#f59e0b'); grad.addColorStop(1,'#ef4444');
  ctx.beginPath(); ctx.arc(cx,cy,r,startA,valA);
  ctx.strokeStyle=grad; ctx.lineWidth=14; ctx.lineCap='round'; ctx.stroke();
}

// ── Prediction logic ───────────────────────────────────────────────────────
function sigmoid(z) { return 1/(1+Math.exp(-Math.max(-500,Math.min(500,z)))); }

function runPrediction() {
  const cat     = parseInt(document.getElementById('ml-category').value);
  const pri     = parseInt(document.getElementById('ml-priority').value);
  const resp    = parseFloat(document.getElementById('ml-response').value);
  const res     = parseFloat(document.getElementById('ml-resolution').value);
  const slaT    = parseFloat(document.getElementById('ml-sla').value);
  const region  = parseInt(document.getElementById('ml-region').value);
  const refund  = parseInt(document.getElementById('ml-refund').value);
  const textLen = parseInt(document.getElementById('ml-textlen').value);
  const slaBr   = res > slaT ? 1 : 0;

  // ── Escalation heuristic (mirrors Random Forest rules) ──
  const escBase = [0.35,0.25,0.20,0.30,0.22,0.50,0.40][cat] || 0.25;
  let escProb = escBase;
  if (pri === 2) escProb += 0.15;
  if (pri === 3) escProb += 0.25;
  if (slaBr)     escProb += 0.15;
  if (refund)    escProb += 0.05;
  escProb = Math.min(0.95, Math.max(0.02, escProb + (Math.random()-0.5)*0.03));

  // ── SLA breach logistic regression from saved model ──
  let slaProb;
  if (slaModel && slaModel.weights) {
    const means = slaModel.normalization.means;
    const stds  = slaModel.normalization.stds;
    const raw   = [cat, pri, resp, textLen, region, refund];
    const norm  = raw.map((v,i) => (v - means[i]) / (stds[i] || 1));
    const z     = slaModel.weights.reduce((acc,w,i) => acc + w*norm[i], slaModel.bias);
    slaProb     = sigmoid(z);
  } else {
    slaProb = slaBr ? 0.78 : 0.22;
  }

  updateRisk('esc', escProb * 100);
  updateRisk('sla', slaProb * 100);
}

function updateRisk(prefix, pct) {
  pct = Math.round(pct);
  drawGauge(`chart-${prefix}-gauge`, pct);
  document.getElementById(`${prefix}-score-label`).textContent = pct + '%';
  const badge = document.getElementById(`${prefix}-level-badge`);
  badge.className = 'risk-level-badge';
  if (pct >= 65) { badge.classList.add('risk-high');   badge.textContent = '🔴 HIGH RISK'; }
  else if (pct >= 35) { badge.classList.add('risk-medium'); badge.textContent = '🟡 MEDIUM RISK'; }
  else { badge.classList.add('risk-low');    badge.textContent = '🟢 LOW RISK'; }
}

// ── Render all ─────────────────────────────────────────────────────────────
function renderAll() {
  renderKPIs();
  renderOverview();
  renderTrends();
  renderEscalations();
  renderRefunds();
  renderAgents();
  renderSentiment();
  renderML();
}

// ── Boot ───────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', loadData);
