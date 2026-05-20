/* ── Init ─────────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', async () => {
  // Load config
  try {
    const res = await fetch('/api/config');
    const cfg = await res.json();
    document.getElementById('kbCount').textContent = `${cfg.knowledge_base_size} articles`;
    document.getElementById('modelBadge').textContent = cfg.model || '—';
  } catch {}

  // Demo presets
  document.querySelectorAll('.demo-btn').forEach(btn => {
    btn.addEventListener('click', () => fillDemo(btn.dataset.demo));
  });

  // Form submit
  document.getElementById('ticketForm').addEventListener('submit', onSubmit);
});

/* ── Demo presets ─────────────────────────────────────────────────── */
const DEMOS = {
  billing: {
    title: 'Wrong amount charged on my credit card',
    description: 'I was charged $129.99 but my plan is $79.99. This is the second time this happens. I want this fixed immediately.',
    customer_name: 'Alice',
    customer_tier: 'vip',
    previous_interactions: 2,
    source: 'email',
  },
  technical: {
    title: 'App crashes when uploading photos',
    description: 'Every time I try to upload a photo to my profile, the app crashes. I am on iOS 18 with the latest app version.',
    customer_name: 'Charlie',
    customer_tier: 'regular',
    previous_interactions: 1,
    source: 'mobile',
  },
  password: {
    title: 'Cannot reset my password',
    description: 'I forgot my password and the reset link is not arriving in my email. I have checked spam folder. Can you help?',
    customer_name: 'Bob',
    customer_tier: 'regular',
    previous_interactions: 0,
    source: 'web',
  },
  shipping: {
    title: 'Where is my order? Been 10 days',
    description: 'Order #12345 was placed 10 days ago with express shipping. Tracking says in transit but no updates in 4 days.',
    customer_name: 'Diana',
    customer_tier: 'regular',
    previous_interactions: 0,
    source: 'web',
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

/* ── Form Submit ──────────────────────────────────────────────────── */
async function onSubmit(e) {
  e.preventDefault();
  const btn = document.getElementById('submitBtn');
  const btnText = btn.querySelector('.btn-text');
  const btnSpinner = btn.querySelector('.btn-spinner');
  const form = document.getElementById('ticketForm');

  // Collect data
  const data = {};
  ['title','description','customer_name','customer_tier','previous_interactions','source'].forEach(k => {
    const el = document.getElementById(k);
    if (el) data[k] = el.value;
  });
  data.previous_interactions = parseInt(data.previous_interactions) || 0;

  // Reset pipeline
  resetPipeline();

  // Show loading
  btn.disabled = true;
  btnText.classList.add('hidden');
  btnSpinner.classList.remove('hidden');

  // Set triage to running
  setStepStatus('triage', 'running', 'Analyzing…');

  try {
    const res = await fetch('/api/process', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    // Mark triage done
    const result = await res.json();
    updatePipeline(result);

    // Show results
    showResults(result);
  } catch (err) {
    setStepStatus('triage', 'failed', 'Error');
    document.getElementById('results').querySelector('.placeholder').classList.remove('hidden');
    document.getElementById('results').querySelector('.result-content').classList.add('hidden');
  } finally {
    btn.disabled = false;
    btnText.classList.remove('hidden');
    btnSpinner.classList.add('hidden');
  }
}

/* ── Pipeline ─────────────────────────────────────────────────────── */
function resetPipeline() {
  document.querySelectorAll('.pipe-step').forEach(step => {
    step.className = 'pipe-step';
    step.querySelector('.pipe-status').textContent = 'Waiting';
    const detail = step.querySelector('.pipe-detail');
    detail.classList.add('hidden');
    detail.textContent = '';
  });
  document.querySelector('.pipe-step[data-agent="triage"] .pipe-status').textContent = 'Awaiting input';
  document.querySelector('.pipe-step[data-agent="knowledge"] .pipe-status').textContent = 'Awaiting input';
  document.querySelector('.pipe-step[data-agent="quality"] .pipe-status').textContent = 'Awaiting input';
  document.querySelector('.pipe-step[data-agent="routing"] .pipe-status').textContent = 'Pending';

  // Hide results
  document.getElementById('results').querySelector('.placeholder').classList.remove('hidden');
  document.getElementById('results').querySelector('.result-content').classList.add('hidden');
}

function setStepStatus(agent, status, label, detail = '') {
  const step = document.querySelector(`.pipe-step[data-agent="${agent}"]`);
  if (!step) return;
  step.className = `pipe-step ${status}`;
  step.querySelector('.pipe-status').textContent = label;
  const detailEl = step.querySelector('.pipe-detail');
  if (detail) {
    detailEl.textContent = detail;
    detailEl.classList.remove('hidden');
  } else {
    detailEl.classList.add('hidden');
  }
}

function updatePipeline(result) {
  // Triage
  const triage = result.triage;
  setStepStatus('triage', 'done', `${triage.intent} / P${triage.priority}`,
    `${triage.sentiment} — ${triage.summary}`);

  // Simulate knowledge agent if present
  if (result.knowledge && result.knowledge.articles) {
    const articles = result.knowledge.articles.map(a => a.id).join(', ');
    const conf = (result.knowledge.confidence * 100).toFixed(0);
    setStepStatus('knowledge', 'done', `${conf}% confidence`,
      `Matched: ${articles || 'none'}`);
  } else if (result.triage.priority >= 4) {
    setStepStatus('knowledge', 'skip', 'Skipped (urgent)');
  } else {
    setStepStatus('knowledge', 'done', 'No match',
      'Confidence below threshold');
  }

  // Quality
  if (result.quality) {
    const q = result.quality;
    if (q.passed) {
      setStepStatus('quality', 'done', `Passed (${q.score}/100)`);
    } else {
      const issues = (q.issues || []).slice(0, 2).map(i => i.description).join('; ');
      setStepStatus('quality', 'failed', `Failed (${q.score}/100)`,
        issues || 'Repair attempted');
    }
  } else {
    setStepStatus('quality', 'skip', 'Not checked');
  }

  // Routing
  const routingLabel = {
    auto_reply: 'Auto-reply',
    human_review: 'Human review',
    human_immediate: 'Immediate escalation',
  }[result.routing_action] || result.routing_action;

  const routingClass = {
    auto_reply: 'done',
    human_review: 'failed',
    human_immediate: 'failed',
  }[result.routing_action] || '';

  setStepStatus('routing', routingClass, routingLabel);
}

/* ── Results ──────────────────────────────────────────────────────── */
function showResults(result) {
  const placeholder = document.getElementById('results').querySelector('.placeholder');
  const content = document.getElementById('results').querySelector('.result-content');
  placeholder.classList.add('hidden');
  content.classList.remove('hidden');

  // Badge
  const badge = document.getElementById('routingBadge');
  badge.textContent = {
    auto_reply: 'Auto-replied',
    human_review: 'Needs Review',
    human_immediate: 'Urgent Escalation',
  }[result.routing_action] || result.routing_action;
  badge.className = `routing-badge ${result.routing_action}`;

  // Response
  const body = document.getElementById('responseBody');
  body.textContent = result.final_response || '(No auto-generated response)';

  // Meta
  document.getElementById('metaLatency').textContent = `${result.latency_ms.toFixed(0)}ms`;
  document.getElementById('metaQC').textContent = result.quality
    ? `${result.quality.score}/100`
    : '—';
  document.getElementById('metaArticles').textContent = result.knowledge
    ? `${(result.knowledge.articles || []).length} matched`
    : '—';
}
