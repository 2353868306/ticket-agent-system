/* ── Init ─────────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', async () => {
  try {
    const r = await fetch('/api/config');
    const cfg = await r.json();
    document.getElementById('kbCount').textContent = `${cfg.knowledge_base_size} articles`;
    document.getElementById('modelBadge').textContent = cfg.model || '—';
  } catch {}

  document.querySelectorAll('.preset-btn').forEach(b =>
    b.addEventListener('click', () => fillDemo(b.dataset.demo)));
  document.getElementById('ticketForm').addEventListener('submit', onSubmit);
});

/* ── Demos ──────────────────────────────────────────────────────── */
const DEMOS = {
  billing: {
    title: 'Wrong amount charged on my credit card',
    description: 'I was charged $129.99 but my plan is $79.99. This is the second time this happens. I want this fixed immediately.',
    customer_name: 'Alice', customer_tier: 'vip', previous_interactions: 2, source: 'email',
  },
  technical: {
    title: 'App crashes when uploading photos',
    description: 'Every time I try to upload a photo to my profile, the app crashes. I am on iOS 18 with the latest app version.',
    customer_name: 'Charlie', customer_tier: 'regular', previous_interactions: 1, source: 'mobile',
  },
  password: {
    title: 'Cannot reset my password',
    description: 'I forgot my password and the reset link is not arriving in my email. I have checked spam folder. Can you help?',
    customer_name: 'Bob', customer_tier: 'regular', previous_interactions: 0, source: 'web',
  },
  shipping: {
    title: 'Where is my order? Been 10 days',
    description: 'Order #12345 was placed 10 days ago with express shipping. Tracking says in transit but no updates in 4 days.',
    customer_name: 'Diana', customer_tier: 'regular', previous_interactions: 0, source: 'web',
  },
};

function fillDemo(k) {
  const d = DEMOS[k]; if (!d) return;
  Object.keys(d).forEach(k => { const el = document.getElementById(k); if (el) el.value = d[k]; });
}

/* ── Submit ──────────────────────────────────────────────────────── */
async function onSubmit(e) {
  e.preventDefault();
  const btn = document.getElementById('submitBtn');

  const data = {};
  ['title','description','customer_name','customer_tier','previous_interactions','source'].forEach(k => {
    const el = document.getElementById(k); if (el) data[k] = el.value;
  });
  data.previous_interactions = parseInt(data.previous_interactions) || 0;

  resetAll();
  btn.disabled = true;
  btn.querySelector('.btn-text').classList.add('hidden');
  btn.querySelector('.btn-loading').classList.remove('hidden');

  setPipe('triage', 'running');

  try {
    const res = await fetch('/api/process', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const result = await res.json();
    const steps = buildSteps(result);
    renderTrace(steps);

    setPipe('triage', 'done', result.triage);
    await delay(280);
    updateKnowledge(result);
    await delay(280);
    updateQuality(result);
    await delay(200);
    updateRouting(result);
    await delay(150);
    showOutcome(result);
    showMetrics(result);
  } catch {
    setPipe('triage', 'fail');
    document.getElementById('emptyState').classList.remove('hidden');
    document.getElementById('resultBody').classList.add('hidden');
  } finally {
    btn.disabled = false;
    btn.querySelector('.btn-text').classList.remove('hidden');
    btn.querySelector('.btn-loading').classList.add('hidden');
  }
}

const delay = ms => new Promise(r => setTimeout(r, ms));

/* ── Pipe helpers ───────────────────────────────────────────────── */
function setPipe(agent, status) {
  const node = document.querySelector(`[data-agent="${agent}"]`);
  if (!node) return;
  node.className = `flex flex-col items-center flex-1 min-w-[90px] ${status}`;
}

function updateKnowledge(r) {
  if (r.knowledge?.articles?.length) setPipe('knowledge', 'done');
  else if (r.triage?.priority >= 4) setPipe('knowledge', 'skip');
  else setPipe('knowledge', 'done');
}
function updateQuality(r) {
  if (r.quality) setPipe('quality', r.quality.passed ? 'done' : 'fail');
  else setPipe('quality', 'skip');
}
function updateRouting(r) {
  const cls = { auto_reply: 'done', human_review: 'fail', human_immediate: 'fail' };
  setPipe('routing', cls[r.routing_action] || '');
}

/* ── Trace ───────────────────────────────────────────────────────── */
function buildSteps(r) {
  const s = [];
  s.push({ agent: 'Triage', status: 'ok', result: `${r.triage.intent} · P${r.triage.priority} · ${r.triage.sentiment}`, detail: r.triage.summary });
  if (r.knowledge) {
    const arts = (r.knowledge.articles || []).map(a => a.id).join(', ');
    s.push({ agent: 'Knowledge', status: r.knowledge.articles?.length ? 'ok' : 'skip', result: `${(r.knowledge.confidence*100).toFixed(0)}% confidence`, detail: arts ? `Matched: ${arts}` : 'No relevant articles' });
  }
  if (r.quality) {
    const issues = (r.quality.issues || []).slice(0,2).map(i => i.description).join('; ');
    s.push({ agent: 'Quality', status: r.quality.passed ? 'ok' : 'fail', result: r.quality.passed ? `Passed (${r.quality.score}/100)` : `Failed (${r.quality.score}/100)`, detail: r.quality.passed ? '' : (issues || 'Auto-repair attempted') });
  }
  const labels = { auto_reply: 'Auto-reply → response sent', human_review: 'Human review → draft prepared', human_immediate: 'Immediate escalation → team notified' };
  s.push({ agent: 'Routing', status: r.routing_action === 'auto_reply' ? 'ok' : 'fail', result: labels[r.routing_action] || r.routing_action });
  return s;
}

function renderTrace(steps) {
  const el = document.getElementById('traceTimeline');
  el.innerHTML = steps.map((s, i) => `
    <div class="trace-item t-${s.status}">
      <div class="trace-step">${String(i+1).padStart(2,'0')}</div>
      <div class="flex-1 min-w-0">
        <div class="trace-agent">${s.agent}</div>
        <div class="trace-result">${s.result}</div>
        ${s.detail ? `<div class="trace-detail">${s.detail}</div>` : ''}
      </div>
    </div>`).join('');
}

/* ── Outcome ─────────────────────────────────────────────────────── */
function showOutcome(r) {
  document.getElementById('emptyState').classList.add('hidden');
  document.getElementById('resultBody').classList.remove('hidden');
  const badge = document.getElementById('outcomeBadge');
  const labels = { auto_reply: 'Auto-replied', human_review: 'Needs Review', human_immediate: 'Urgent Escalation' };
  badge.textContent = labels[r.routing_action] || r.routing_action;
  badge.className = `outcome-badge ${r.routing_action}`;
  document.getElementById('outcomeText').textContent = r.final_response || '(No auto-generated response)';
}

/* ── Metrics ─────────────────────────────────────────────────────── */
function showMetrics(r) {
  document.getElementById('mLatency').textContent = `${r.latency_ms.toFixed(0)}ms`;
  document.getElementById('mQC').textContent = r.quality ? `${r.quality.score}/100` : '—';
  document.getElementById('mArticles').textContent = r.knowledge ? `${(r.knowledge.articles||[]).length}` : '0';
  document.getElementById('mIntent').textContent = r.triage.intent;
}

/* ── Reset ───────────────────────────────────────────────────────── */
function resetAll() {
  document.querySelectorAll('[data-agent]').forEach(n => {
    n.className = 'flex flex-col items-center flex-1 min-w-[90px]';
  });
  document.getElementById('traceTimeline').innerHTML = '';
  document.getElementById('emptyState').classList.remove('hidden');
  document.getElementById('resultBody').classList.add('hidden');
}
