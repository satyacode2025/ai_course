const API = 'http://127.0.0.1:8000';

const form        = document.getElementById('chat-form');
const input       = document.getElementById('question-input');
const sendBtn     = document.getElementById('send-btn');
const history     = document.getElementById('chat-history');
const reindexBtn  = document.getElementById('reindex-btn');
const reindexStat = document.getElementById('reindex-status');
const closeBtn    = document.getElementById('close-btn');

// ── Close button ───────────────────────────────────────────────────────
closeBtn.addEventListener('click', () => window.petBridge.closeChat());

// ── Drag header ────────────────────────────────────────────────────────
// (header already has -webkit-app-region:drag via CSS; close btn has no-drag)

// ── Send question ──────────────────────────────────────────────────────
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const question = input.value.trim();
  if (!question) return;

  appendBubble('user', question);
  input.value = '';
  sendBtn.disabled = true;

  const thinkingEl = appendThinking();

  try {
    const res  = await fetch(`${API}/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    });

    if (!res.ok) throw new Error(`Server error ${res.status}`);
    const data = await res.json();

    thinkingEl.remove();
    appendHippoBubble(data.answer, data.sources || []);

    // Tell pet window to react
    if (window.petBridge) window.petBridge.openChat();
  } catch (err) {
    thinkingEl.remove();
    appendHippoBubble(`⚠️ Couldn't reach the backend: ${err.message}`, []);
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
});

// ── Re-index ───────────────────────────────────────────────────────────
reindexBtn.addEventListener('click', async () => {
  reindexBtn.disabled = true;
  reindexStat.textContent = 'Re-indexing…';

  try {
    const res  = await fetch(`${API}/reindex`, { method: 'POST' });
    if (!res.ok) throw new Error(`Server error ${res.status}`);
    const data = await res.json();
    reindexStat.textContent = `✓ Indexed ${data.chunk_count} chunks`;
  } catch (err) {
    reindexStat.textContent = `⚠️ ${err.message}`;
  } finally {
    reindexBtn.disabled = false;
    setTimeout(() => { reindexStat.textContent = ''; }, 4000);
  }
});

// ── DOM helpers ────────────────────────────────────────────────────────
function appendBubble(role, text) {
  const row = document.createElement('div');
  row.className = `bubble-row ${role}`;
  const bub = document.createElement('div');
  bub.className = 'bubble';
  bub.textContent = text;
  row.appendChild(bub);
  history.appendChild(row);
  scrollBottom();
  return row;
}

function appendThinking() {
  const row = document.createElement('div');
  row.className = 'bubble-row thinking';
  const bub = document.createElement('div');
  bub.className = 'bubble';
  bub.textContent = 'Hippo is thinking…';
  row.appendChild(bub);
  history.appendChild(row);
  scrollBottom();
  return row;
}

function appendHippoBubble(answer, sources) {
  const row = document.createElement('div');
  row.className = 'bubble-row hippo';
  const bub = document.createElement('div');
  bub.className = 'bubble';

  // Answer text
  const p = document.createElement('p');
  p.textContent = answer;
  bub.appendChild(p);

  // Sources accordion
  if (sources.length > 0) {
    const details = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = `Sources (${sources.length})`;
    details.appendChild(summary);

    sources.forEach(src => {
      const item = document.createElement('div');
      item.className = 'source-item';
      item.innerHTML = `
        <div class="source-file">${src.file} · chunk ${src.chunk_index}</div>
        <div class="source-preview">${src.preview}</div>
      `;
      details.appendChild(item);
    });

    bub.appendChild(details);
  }

  row.appendChild(bub);
  history.appendChild(row);
  scrollBottom();
}

function scrollBottom() {
  history.scrollTop = history.scrollHeight;
}

// ── Focus input on load ────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => input.focus());
