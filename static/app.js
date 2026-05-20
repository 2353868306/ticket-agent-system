/* ── Init ─────────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', async () => {
  try {
    const res = await fetch('/api/config');
    const cfg = await res.json();
    document.getElementById('kbCount').textContent = `${cfg.knowledge_base_size} articles`;
    document.getElementById('modelBadge').textContent = cfg.model || '—';
  } catch {}

  document.querySelectorAll('.preset-btn').forEach(btn => {
    btn.addEventListener('click', () => fillDemo(btn.dataset.demo));
  });

  document.getElementById('ticketForm').addEventListener('submit', onSubmit);
});

/* ── Demo Presets ────────────────────────────────────────────────── */
const DEMOS = {
  billing: {
    title: 'Wrong amount charged on my credit card',
    description: 'I was charged $129.99 but my plan is $79.99. This is the second time this happens. I want this fixed immediately.',
    customer_name: 'Alice', customer_tier: 'vip',
    previous_interactions: 2, source: 'email',
  },
  technical: {
    title: 'App crashes when uploading photos',
    description: 'Every time I try to upload a photo to my profile, the app crashes. I am on iOS 18 with the latest app version.',
    customer_name: 'Charlie', customer_tier: 'regular',
    previous_interactions: 1, source: 'mobile',
  },
  password: {
    title: 'Cannot reset my password',
    description: 'I forgot my password and the reset link is not arriving in my email. I have checked spam folder. Can you help?',
    customer_name: 'Bob', customer_tier: 'regular',
    previous_interactions: 0, source: 'web',
  },
  shipping: {
    title: 'Where is my order? Been 10 days',
    description: 'Order #12345 was placed 10 days ago with express shipping. Tracking says in transit but no updates in 4 days.',
    customer_name: 'Diana', customer_tier: 'regular',
    previous_interactions: 0, source: 'web',
  },
};

function fillDemo(key) {
  const data = DEMOS[key];
  if (!data) return;
  Object.keys(data).forEach(k => {
    const el = document.getElementById(k);
    if (el) el.value = data[k];
  });
}

/* ── Submit ──────────────────────────────────────────────────────── */
async function onSubmit(e) {
  e.preventDefault();
  const btn = document.getElementById('submitBtn');
  const form = document.getElementById('ticketForm');

  const data = {};
  ['title','description','customer_name','customer_tier','previous_interactions','source'].forEach(k => {
    const el = document.getElementById(k);
    if (el) data[k] = el.value;
  });
  data.previous_interactions = parseInt(data.previous_interactions) || 0;

  resetAll();
  btn.disabled = true;
  btn.querySelector('.btn-text').classList.add('hidden');
  btn.querySelector('.btn-loading').classList.remove('hidden');

  // Animate pipeline step by step
  setPipe('triage', 'running');

  try {
    const res = await fetch('/api/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const result = await res.json();

    // Stagger pipeline updates for visual effect
    const steps = buildTraceSteps(result);
    renderTrace(steps);

    setPipe('triage', 'done', result.triage);

    await delay(300);
    updateKnowledgePipe(result);
    await delay(300);
    updateQualityPipe(result);
    await delay(250);
    updateRoutingPipe(result);

    await delay(200);
    showOutcome(result);
    showMetrics(result);
  } catch (err) {
    setPipe('triage', 'fail');
    document.getElementById('emptyState').classList.remove('hidden');
    document.getElementById('resultBody').classList.add('hidden');
  } finally {
    btn.disabled = false;
    btn.querySelector('.btn-text').classList.remove('hidden');
    btn.querySelector('.btn-loading').classList.add('hidden');
  }
}

function delay(ms) { return new Promise(r => setTimeout(r, ms)); }

/* ── Pipeline ────────────────────────────────────────────────────── */
function setPipe(agent, status, label) {
  const node = document.querySelector(`.pipe-node[data-agent="${agent}"]`);
  if (!node) return;
  node.className = `pipe-node ${status}`;
  const statusEl = node.querySelector('.pipe-status');
  if (label) statusEl.textContent = label;
}

function updateKnowledgePipe(result) {
  if (result.knowledge && result.knowledge.articles && result.knowledge.articles.length) {
    const conf = (result.knowledge.confidence * 100).toFixed(0);
    setPipe('knowledge', 'done', `${conf}%`);
  } else if (result.triage.priority >= 4) {
    setPipe('knowledge', 'skip', 'Skipped');
  } else {
    setPipe('knowledge', 'done', 'No match');
  }
}

function updateQualityPipe(result) {
  if (result.quality) {
    if (result.quality.passed) {
      setPipe('quality', 'done', `${result.quality.score}/100`);
    } else {
      setPipe('quality', 'fail', `${result.quality.score}/100`);
    }
  } else {
    setPipe('quality', 'skip', '—');
  }
}

function updateRoutingPipe(result) {
  const labels = {
    auto_reply: 'Auto-reply',
    human_review: 'Needs Review',
    human_immediate: 'Urgent',
  };
  const cls = {
    auto_reply: 'done',
    human_review: 'fail',
    human_immediate: 'fail',
  };
  setPipe('routing', cls[result.routing_action] || '', labels[result.routing_action] || result.routing_action);
}

/* ── Trace Timeline ──────────────────────────────────────────────── */
function buildTraceSteps(result) {
  const steps = [];

  // Triage
  const t = result.triage;
  steps.push({
    agent: 'Triage',
    status: 'ok',
    result: `${t.intent} · P${t.priority} · ${t.sentiment}`,
    detail: t.summary,
  });

  // Knowledge
  if (result.knowledge) {
    const articles = (result.knowledge.articles || []).map(a => a.id).join(', ');
    const conf = (result.knowledge.confidence * 100).toFixed(0);
    steps.push({
      agent: 'Knowledge',
      status: result.knowledge.articles?.length ? 'ok' : 'skip',
      result: `${conf}% confidence`,
      detail: articles ? `Matched: ${articles}` : 'No relevant articles',
    });
  }

  // Quality
  if (result.quality) {
    const q = result.quality;
    const issues = (q.issues || []).slice(0, 2).map(i => i.description).join('; ');
    steps.push({
      agent: 'Quality',
      status: q.passed ? 'ok' : 'fail',
      result: q.passed ? `Passed (${q.score}/100)` : `Failed (${q.score}/100)`,
      detail: q.passed ? '' : (issues || 'Auto-repair attempted'),
    });
  }

  // Routing
  const routeLabels = {
    auto_reply: 'Auto-reply → response sent',
    human_review: 'Human review → draft prepared',
    human_immediate: 'Immediate escalation → team notified',
  };
  steps.push({
    agent: 'Routing',
    status: result.routing_action === 'auto_reply' ? 'ok' : 'fail',
    result: routeLabels[result.routing_action] || result.routing_action,
  });

  return steps;
}

function renderTrace(steps) {
  const container = document.getElementById('traceTimeline');
  container.innerHTML = '';
  steps.forEach((s, i) => {
    const cls = `trace-item t-${s.status}`;
    const num = String(i + 1).padStart(2, '0');
    container.innerHTML += `
      <div class="${cls}">
        <div class="trace-step">${num}</div>
        <div class="trace-info">
          <div class="trace-agent">${s.agent}</div>
          <div class="trace-result">${s.result}</div>
          ${s.detail ? `<div class="trace-detail">${s.detail}</div>` : ''}
        </div>
      </div>`;
  });
}

/* ── Outcome ─────────────────────────────────────────────────────── */
function showOutcome(result) {
  document.getElementById('emptyState').classList.add('hidden');
  document.getElementById('resultBody').classList.remove('hidden');

  const badge = document.getElementById('outcomeBadge');
  const labels = {
    auto_reply: 'Auto-replied',
    human_review: 'Needs Review',
    human_immediate: 'Urgent Escalation',
  };
  badge.textContent = labels[result.routing_action] || result.routing_action;
  badge.className = `outcome-badge ${result.routing_action}`;

  document.getElementById('outcomeText').textContent =
    result.final_response || '(No auto-generated response)';
}

/* ── Metrics ─────────────────────────────────────────────────────── */
function showMetrics(result) {
  document.getElementById('mLatency').textContent = `${result.latency_ms.toFixed(0)}ms`;
  document.getElementById('mQC').textContent = result.quality
    ? `${result.quality.score}/100` : '—';
  document.getElementById('mArticles').textContent = result.knowledge
    ? `${(result.knowledge.articles || []).length}` : '0';
  document.getElementById('mIntent').textContent = result.triage.intent;
}

/* ── Reset ───────────────────────────────────────────────────────── */
function resetAll() {
  document.querySelectorAll('.pipe-node').forEach(n => {
    n.className = 'pipe-node';
    n.querySelector('.pipe-status').textContent = '…';
  });
  document.querySelector('.pipe-node[data-agent="triage"] .pipe-status').textContent = 'Awaiting';
  document.querySelector('.pipe-node[data-agent="knowledge"] .pipe-status').textContent = 'Awaiting';
  document.querySelector('.pipe-node[data-agent="quality"] .pipe-status').textContent = 'Awaiting';
  document.querySelector('.pipe-node[data-agent="routing"] .pipe-status').textContent = 'Pending';

  document.getElementById('traceTimeline').innerHTML = '';
  document.getElementById('emptyState').classList.remove('hidden');
  document.getElementById('resultBody').classList.add('hidden');
}
