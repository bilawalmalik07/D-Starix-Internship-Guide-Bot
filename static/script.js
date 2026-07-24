const chatLog = document.getElementById('chatLog');
const form = document.getElementById('composerForm');
const input = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const statusDot = document.getElementById('statusDot');
const statusText = document.getElementById('statusText');

function scrollToBottom() {
  chatLog.scrollTop = chatLog.scrollHeight;
}

function addMessage(role, text) {
  const row = document.createElement('div');
  row.className = `msg ${role}`;
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = text;
  row.appendChild(bubble);
  chatLog.appendChild(row);
  scrollToBottom();
  return row;
}

function addBotMessageWithSources(text, sources) {
  const row = document.createElement('div');
  row.className = 'msg bot';
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = text;

  if (sources && sources.length) {
    const wp = document.createElement('div');
    wp.className = 'waypoints';

    const label = document.createElement('div');
    label.className = 'waypoints-label';
    label.textContent = `Waypoints — ${sources.length} passage(s) referenced`;
    wp.appendChild(label);

    sources.forEach((s, i) => {
      const line = document.createElement('div');
      line.className = 'waypoint';
      const marker = document.createElement('span');
      marker.className = 'marker';
      marker.textContent = `#${i + 1}`;
      const text = document.createElement('span');
      text.textContent = s.chunk;
      line.appendChild(marker);
      line.appendChild(text);
      wp.appendChild(line);
    });

    bubble.appendChild(wp);
  }

  row.appendChild(bubble);
  chatLog.appendChild(row);
  scrollToBottom();
}

function showTyping() {
  const row = document.createElement('div');
  row.className = 'msg bot typing';
  row.id = 'typingRow';
  row.innerHTML = `<div class="bubble"><span class="b"></span><span class="b"></span><span class="b"></span></div>`;
  chatLog.appendChild(row);
  scrollToBottom();
}

function removeTyping() {
  const row = document.getElementById('typingRow');
  if (row) row.remove();
}

async function checkHealth() {
  try {
    const res = await fetch('/api/health');
    const data = await res.json();
    if (data.ready) {
      statusDot.classList.add('ready');
      statusText.textContent = 'ready';
    } else {
      statusDot.classList.add('error');
      statusText.textContent = 'setup needed';
    }
  } catch (e) {
    statusDot.classList.add('error');
    statusText.textContent = 'offline';
  }
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const message = input.value.trim();
  if (!message) return;

  addMessage('user', message);
  input.value = '';
  sendBtn.disabled = true;
  showTyping();

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    });
    const data = await res.json();
    removeTyping();

    if (!res.ok) {
      addMessage('bot error', data.error || 'Something went wrong.');
    } else {
      addBotMessageWithSources(data.answer, data.sources);
    }
  } catch (err) {
    removeTyping();
    addMessage('bot error', 'Could not reach the server. Is it running?');
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
});

checkHealth();
input.focus();
