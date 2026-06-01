const state = {
  sessions: [], currentSessionId: null, isAgent: false, isProcessing: false,
  currentView: 'chat', settings: {}, emailAccounts: [], calendarAccounts: [], providers: [],
  attachedFiles: [], selectedModel: '', selectedProviderId: '',
};

const els = {};
function q(s) { return document.querySelector(s); }
function qa(s) { return document.querySelectorAll(s); }

function initEls() {
  const ids = [
    'messages','welcome','welcome-name','username-display','greeting-sub',
    'message-input','send-btn','llm-status',
    'mode-chat','mode-agent','session-list','new-chat-btn',
    'model-select','file-input','file-previews',
    'search-input','search-btn','search-results',
    'set-username','save-username',
    'pr-name','pr-url','pr-url-custom','pr-key','save-provider','cancel-add-provider','providers-list','add-provider-btn','add-provider-form','refresh-all-models-btn',
    'ea-name','ea-email','ea-imap','ea-imap-port','ea-smtp','ea-smtp-port',
    'ea-user','ea-pass','save-email-account','email-accounts-list',
    'ca-name','ca-url','ca-user','ca-pass','save-calendar-account','calendar-accounts-list',
    'calendar-events','calendar-sync-btn',
    'email-list','email-account-select','email-refresh-btn',
    'compose-to','compose-subject','compose-body','compose-send-btn',
    'compose-close-btn','compose-ai-btn','email-compose',
    'memory-list','toast',
  ];
  ids.forEach(id => { els[id] = document.getElementById(id); });
}

document.addEventListener('DOMContentLoaded', () => {
  initEls();
  loadSettings();
  loadSessions();
  checkLLMStatus();
  loadModels();
  setInterval(checkLLMStatus, 30000);

  qa('.nav-btn').forEach(btn => {
    btn.addEventListener('click', () => switchView(btn.dataset.view));
  });

  // Chat
  els['message-input'].addEventListener('input', () => {
    const el = els['message-input'];
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 150) + 'px';
    els['send-btn'].disabled = !el.value.trim() && state.attachedFiles.length === 0;
  });
  els['message-input'].addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
  });
  els['send-btn'].addEventListener('click', sendMessage);
  els['new-chat-btn'].addEventListener('click', newChat);
  els['mode-chat'].addEventListener('click', () => setMode('chat'));
  els['mode-agent'].addEventListener('click', () => setMode('agent'));
  qa('.suggestion-chip').forEach(ch => ch.addEventListener('click', () => {
    els['message-input'].value = ch.dataset.prompt;
    els['send-btn'].disabled = false;
    sendMessage();
  }));

  // Model selector
  els['model-select'].addEventListener('change', () => {
    state.selectedModel = els['model-select'].value;
  });

  // File upload
  els['file-input'].addEventListener('change', handleFiles);

  // Web Search
  els['search-btn'].addEventListener('click', doSearch);
  els['search-input'].addEventListener('keydown', (e) => { if (e.key === 'Enter') doSearch(); });

  // Settings
  els['save-username'].addEventListener('click', saveUsername);
  qa('.theme-option').forEach(btn => {
    btn.addEventListener('click', () => setTheme(btn.dataset.theme));
  });
  els['save-provider'].addEventListener('click', saveProvider);
  els['add-provider-btn'].addEventListener('click', () => {
    els['add-provider-form'].style.display = 'block';
    els['add-provider-btn'].style.display = 'none';
  });
  els['cancel-add-provider'].addEventListener('click', () => {
    els['add-provider-form'].style.display = 'none';
    els['add-provider-btn'].style.display = '';
    els['pr-name'].value = ''; els['pr-key'].value = '';
    els['pr-url'].value = 'http://localhost:11434/v1';
    document.getElementById('pr-custom-url-row').style.display = 'none';
  });
  els['refresh-all-models-btn'].addEventListener('click', loadModels);
  els['pr-url'].addEventListener('change', () => {
    const show = els['pr-url'].value === '__custom__';
    document.getElementById('pr-custom-url-row').style.display = show ? 'flex' : 'none';
  });
  els['save-email-account'].addEventListener('click', saveEmailAccount);
  els['save-calendar-account'].addEventListener('click', saveCalendarAccount);

  // Calendar
  els['calendar-sync-btn'].addEventListener('click', syncAllCalendars);

  // Email
  els['email-refresh-btn'].addEventListener('click', fetchEmails);
  els['email-account-select'].addEventListener('change', fetchEmails);
  els['compose-close-btn'].addEventListener('click', () => els['email-compose'].classList.add('hidden'));
  els['compose-send-btn'].addEventListener('click', sendEmail);
  els['compose-ai-btn'].addEventListener('click', aiDraft);

  // Load account lists after short delay
  setTimeout(() => { loadEmailAccountsList(); loadCalendarAccountsList(); }, 500);
});

// ── Navigation ──
function switchView(view) {
  state.currentView = view;
  qa('.nav-btn').forEach(b => b.classList.toggle('active', b.dataset.view === view));
  qa('.view').forEach(v => v.classList.toggle('active', v.id === 'view-' + view));
  if (view === 'calendar') loadCalendarEvents();
  if (view === 'email') loadEmailAccounts();
  if (view === 'memories') loadMemories();
  if (view === 'settings') loadSettings();
  if (view === 'search') setTimeout(() => els['search-input']?.focus(), 100);
}

// ── Settings ──
async function loadSettings() {
  try {
    const r = await fetch('/api/settings/');
    state.settings = await r.json();
    els['set-username'].value = state.settings.username || '';
    updateUsername(state.settings.username || 'Benjamin');
    const theme = state.settings.theme || 'dark';
    applyTheme(theme);
    qa('.theme-option').forEach(b => b.classList.toggle('active', b.dataset.theme === theme));
    loadProvidersList();
    loadModels();
  } catch {}
}

async function saveUsername() {
  const name = els['set-username'].value.trim() || 'Benjamin';
  await fetch('/api/settings/', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({username: name}) });
  updateUsername(name); showToast('Username saved');
}
function updateUsername(name) { els['username-display'].textContent = name; els['welcome-name'].textContent = name; }
function applyTheme(theme) { document.documentElement.setAttribute('data-theme', theme); qa('.theme-option').forEach(b => b.classList.toggle('active', b.dataset.theme === theme)); }
async function setTheme(theme) { applyTheme(theme); await fetch('/api/settings/', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({theme}) }); showToast('Theme: ' + theme); }

// ── Provider CRUD ──
async function loadProvidersList() {
  try {
    const r = await fetch('/api/providers/');
    state.providers = (await r.json()).providers || [];
    const c = els['providers-list'];
    if (!state.providers.length) { c.innerHTML = '<p class="empty-state">No providers yet.</p>'; return; }
    c.innerHTML = state.providers.map(p => renderProviderCard(p)).join('');
    c.querySelectorAll('.provider-toggle').forEach(btn => {
      btn.addEventListener('change', () => toggleProvider(btn.dataset.id));
    });
    c.querySelectorAll('.provider-refresh').forEach(btn => {
      btn.addEventListener('click', () => refreshProviderModels(btn.dataset.id));
    });
    c.querySelectorAll('.provider-delete').forEach(btn => {
      btn.addEventListener('click', () => deleteProvider(btn.dataset.id));
    });
    c.querySelectorAll('.provider-url-select').forEach(sel => {
      const sid = sel.dataset.id;
      sel.addEventListener('change', () => {
        const customInput = sel.parentElement.querySelector('.provider-url-custom');
        customInput.style.display = sel.value === '__custom__' ? '' : 'none';
      });
    });
    c.querySelectorAll('.provider-name-input').forEach(inp => {
      inp.addEventListener('blur', () => quickSave(inp.dataset.id, 'name', inp.value.trim()));
    });
    c.querySelectorAll('.provider-url-select').forEach(sel => {
      sel.addEventListener('change', () => {
        const sid = sel.dataset.id;
        const customInput = sel.parentElement.querySelector('.provider-url-custom');
        const url = sel.value === '__custom__' ? customInput.value.trim() : sel.value;
        if (url) quickSave(sid, 'base_url', url);
      });
    });
    c.querySelectorAll('.provider-url-custom').forEach(inp => {
      inp.addEventListener('blur', () => {
        const sel = inp.parentElement.querySelector('.provider-url-select');
        if (sel.value === '__custom__' && inp.value.trim()) {
          quickSave(inp.dataset.id, 'base_url', inp.value.trim());
        }
      });
    });
    c.querySelectorAll('.provider-key').forEach(inp => {
      inp.addEventListener('blur', () => quickSave(inp.dataset.id, 'api_key', inp.value));
    });
    c.querySelectorAll('.provider-model').forEach(sel => {
      sel.addEventListener('change', () => quickSave(sel.dataset.id, 'model', sel.value));
    });
  } catch { els['providers-list'].innerHTML = '<p class="empty-state">Failed to load providers.</p>'; }
}

let _qsTimers = {};
function quickSave(id, field, value) {
  clearTimeout(_qsTimers[id + field]);
  _qsTimers[id + field] = setTimeout(async () => {
    await fetch('/api/providers/' + id, {
      method: 'PUT', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({[field]: value}),
    });
    loadModels();
  }, 400);
}

function renderProviderCard(p) {
  const urlOpts = [
    {value:'http://localhost:11434/v1',label:'Ollama (Local)'},
    {value:'https://api.openai.com/v1',label:'OpenAI'},
    {value:'https://api.anthropic.com/v1',label:'Anthropic Claude'},
    {value:'https://api.groq.com/openai/v1',label:'Groq'},
    {value:'https://api.deepseek.com/v1',label:'DeepSeek'},
    {value:'https://openrouter.ai/api/v1',label:'OpenRouter'},
    {value:'https://api.mistral.ai/v1',label:'Mistral AI'},
    {value:'http://localhost:8000/v1',label:'vLLM (Local)'},
    {value:'http://localhost:8080/v1',label:'llama.cpp (Local)'},
    {value:'__custom__',label:'Custom URL...'},
  ];
  const isCustom = !urlOpts.some(o => o.value === p.base_url);
  const urlVal = isCustom ? '__custom__' : p.base_url;
  const options = urlOpts.map(o =>
    `<option value="${esc(o.value)}"${o.value === urlVal ? ' selected' : ''}>${esc(o.label)}</option>`
  ).join('');

  return `<div class="provider-card">
    <div class="provider-top">
      <input class="provider-name-input" value="${esc(p.name)}" data-id="${p.id}" placeholder="Provider name">
      <label class="toggle-label" title="${p.enabled ? 'Enabled' : 'Disabled'}">
        <input type="checkbox" class="provider-toggle" data-id="${p.id}" ${p.enabled ? 'checked' : ''}>
        <span class="toggle-slider"></span>
      </label>
      <button class="provider-delete" data-id="${p.id}" title="Delete">&times;</button>
    </div>
    <div class="provider-fields">
      <div class="pf-row">
        <span class="pf-label">URL</span>
        <select class="pf-select provider-url-select" data-id="${p.id}">${options}</select>
        <input class="pf-input provider-url-custom" data-id="${p.id}" value="${isCustom ? esc(p.base_url) : ''}" placeholder="https://..." style="${isCustom ? '' : 'display:none;'}">
      </div>
      <div class="pf-row">
        <span class="pf-label">Key</span>
        <input class="pf-input provider-key" data-id="${p.id}" type="password" value="${esc(p.api_key)}" placeholder="sk-...">
      </div>
      <div class="pf-row">
        <span class="pf-label">Model</span>
        <select class="pf-select provider-model" data-id="${p.id}"><option value="">Select model...</option></select>
        <button class="pf-btn provider-refresh" data-id="${p.id}" title="Fetch models">↻</button>
      </div>
    </div>
  </div>`;
}

async function saveProvider() {
  const name = els['pr-name'].value.trim();
  const rawUrl = els['pr-url'].value;
  const url = rawUrl === '__custom__' ? els['pr-url-custom'].value.trim() : rawUrl;
  const key = els['pr-key'].value;
  if (!name || !url) { showToast('Name and URL required', 'error'); return; }
  await fetch('/api/providers/', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name, base_url: url, api_key: key, enabled: true}),
  });
  showToast('Provider added');
  els['add-provider-form'].style.display = 'none';
  els['add-provider-btn'].style.display = '';
  els['pr-name'].value = ''; els['pr-key'].value = '';
  els['pr-url'].value = 'http://localhost:11434/v1';
  document.getElementById('pr-custom-url-row').style.display = 'none';
  loadProvidersList(); loadModels();
}

async function deleteProvider(id) {
  if (!confirm('Delete this provider?')) return;
  await fetch('/api/providers/' + id, {method: 'DELETE'});
  showToast('Provider deleted');
  loadProvidersList(); loadModels();
}

async function refreshProviderModels(id) {
  const card = document.querySelector(`.provider-refresh[data-id="${id}"]`).closest('.provider-card');
  const sel = card.querySelector('.provider-model');
  sel.innerHTML = '<option value="">Loading...</option>';
  try {
    const r = await fetch('/api/agents/models');
    const data = await r.json();
    const prov = (data.providers || []).find(p => p.provider_id === id);
    if (prov && prov.models.length) {
      sel.innerHTML = '<option value="">Select model...</option>' +
        prov.models.map(m => `<option value="${esc(m)}">${esc(m)}</option>`).join('');
    } else {
      sel.innerHTML = '<option value="">No models found</option>';
    }
    showToast('Models loaded for ' + (prov ? prov.provider_name : 'provider'));
  } catch { sel.innerHTML = '<option value="">Failed to load models</option>'; }
}

// ── Models ──
async function loadModels() {
  try {
    const r = await fetch('/api/agents/models');
    const data = await r.json();
    const providers = data.providers || [];
    // Chat toolbar model select
    const sel = els['model-select'];
    const current = sel.value;
    let html = '<option value="">Default model</option>';
    for (const p of providers) {
      if (!p.models.length) continue;
      html += `<optgroup label="${esc(p.provider_name)}">`;
      for (const m of p.models) {
        const val = `${p.provider_id}::${m}`;
        html += `<option value="${esc(val)}"${val === current ? ' selected' : ''}>${esc(m)}</option>`;
      }
      html += '</optgroup>';
    }
    sel.innerHTML = html;
    makeSearchableSelect(sel, 'model-select');
    // Update model dropdowns in provider cards
    state.providers.forEach(p => {
      const card = document.querySelector(`.provider-refresh[data-id="${p.id}"]`);
      if (!card) return;
      const sel2 = card.closest('.provider-card').querySelector('.provider-model');
      const prov = providers.find(x => x.provider_id === p.id);
      const saved = p.model || '';
      if (prov && prov.models.length) {
        sel2.innerHTML = '<option value="">Select model...</option>' +
          prov.models.map(m => `<option value="${esc(m)}"${m === saved ? ' selected' : ''}>${esc(m)}</option>`).join('');
        makeSearchableSelect(sel2, 'provider-model-' + p.id);
      }
    });
  } catch {}
}

// ── Searchable Select Component ──
function makeSearchableSelect(selectEl, uid) {
  const container = selectEl.parentElement;
  if (!container) return;
  // Check if already initialized
  let wrapper = container.querySelector('.ss-wrapper[data-uid="' + uid + '"]');
  if (wrapper) {
    // Update existing wrapper
    const input = wrapper.querySelector('.ss-input');
    const dropdown = wrapper.querySelector('.ss-dropdown');
    const currentText = selectEl.options[selectEl.selectedIndex]?.text || '';
    input.placeholder = currentText || 'Search models...';
    if (!input.value || input.value === input.placeholder) {
      input.value = currentText;
    }
    selectEl.style.display = 'none';
    return;
  }
  wrapper = document.createElement('div');
  wrapper.className = 'ss-wrapper';
  wrapper.dataset.uid = uid;
  wrapper.style.position = 'relative';
  wrapper.style.flex = '1';
  wrapper.style.maxWidth = '280px';
  const input = document.createElement('input');
  input.className = 'ss-input';
  input.type = 'text';
  input.placeholder = selectEl.options[selectEl.selectedIndex]?.text || 'Search models...';
  input.value = selectEl.options[selectEl.selectedIndex]?.text || '';
  input.autocomplete = 'off';
  input.readOnly = selectEl.options.length <= 1;
  const dropdown = document.createElement('div');
  dropdown.className = 'ss-dropdown hidden';

  function buildItems(filter) {
    dropdown.innerHTML = '';
    let hasVisible = false;
    Array.from(selectEl.options).forEach((opt) => {
      if (!opt.value) return;
      const text = opt.text;
      if (filter && !text.toLowerCase().includes(filter.toLowerCase())) return;
      hasVisible = true;
      const item = document.createElement('div');
      item.className = 'ss-item' + (opt.selected ? ' selected' : '');
      item.textContent = text;
      item.dataset.value = opt.value;
      item.addEventListener('click', (e) => {
        e.stopPropagation();
        selectEl.value = opt.value;
        selectEl.dispatchEvent(new Event('change'));
        input.value = text;
        input.placeholder = text;
        dropdown.classList.add('hidden');
      });
      dropdown.appendChild(item);
    });
    if (!hasVisible) {
      const empty = document.createElement('div');
      empty.className = 'ss-item disabled';
      empty.textContent = 'No matches';
      dropdown.appendChild(empty);
    }
  }

  input.addEventListener('focus', () => {
    buildItems(input.value);
    dropdown.classList.remove('hidden');
  });

  input.addEventListener('input', () => {
    buildItems(input.value);
    dropdown.classList.remove('hidden');
  });

  input.addEventListener('blur', () => {
    setTimeout(() => dropdown.classList.add('hidden'), 180);
  });

  document.addEventListener('click', (e) => {
    if (!wrapper.contains(e.target)) dropdown.classList.add('hidden');
  }, true);

  selectEl.addEventListener('change', () => {
    const opt = selectEl.options[selectEl.selectedIndex];
    if (opt) { input.value = opt.text; input.placeholder = opt.text; }
  });

  wrapper.appendChild(input);
  wrapper.appendChild(dropdown);
  container.insertBefore(wrapper, selectEl);
  selectEl.style.display = 'none';
}

// ── Web Search ──
async function doSearch() {
  const query = els['search-input'].value.trim();
  if (!query) return;
  const c = els['search-results'];
  c.innerHTML = '<p class="empty-state">Searching...</p>';
  try {
    const r = await fetch('/api/web-search', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({query}),
    });
    const data = await r.json();
    const lines = (data.results || '').split('\n').filter(Boolean);
    if (!lines.length) {
      c.innerHTML = '<p class="empty-state">No results found.</p>';
      return;
    }
    c.innerHTML = lines.map((line, i) =>
      `<div class="search-result-item">
        <div class="sr-idx">${i + 1}</div>
        <div class="sr-text">${esc(line)}</div>
      </div>`
    ).join('');
  } catch {
    c.innerHTML = '<p class="empty-state">Search failed. Check your connection.</p>';
  }
}

// ── File Upload ──
async function handleFiles(e) {
  const files = e.target.files;
  for (const f of files) {
    const formData = new FormData();
    formData.append('file', f);
    try {
      const r = await fetch('/api/upload', { method: 'POST', body: formData });
      const data = await r.json();
      if (data.error) { showToast(data.error, 'error'); continue; }
      state.attachedFiles.push(data);
    } catch { showToast('Upload failed', 'error'); }
  }
  e.target.value = '';
  renderFilePreviews();
  els['send-btn'].disabled = !els['message-input'].value.trim() && state.attachedFiles.length === 0;
}

function renderFilePreviews() {
  const container = els['file-previews'];
  if (state.attachedFiles.length === 0) { container.classList.add('hidden'); return; }
  container.classList.remove('hidden');
  container.innerHTML = state.attachedFiles.map((f, i) =>
    `<div class="file-preview">
      ${f.is_image ? `<img src="${f.url}" alt="">` : '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>'}
      <span class="fp-name">${esc(f.filename)}</span>
      <span class="fp-remove" data-idx="${i}">&times;</span>
    </div>`
  ).join('');
  container.querySelectorAll('.fp-remove').forEach(el => {
    el.addEventListener('click', () => {
      state.attachedFiles.splice(parseInt(el.dataset.idx), 1);
      renderFilePreviews();
      els['send-btn'].disabled = !els['message-input'].value.trim() && state.attachedFiles.length === 0;
    });
  });
}

// ── Chat ──
function setMode(mode) {
  state.isAgent = mode === 'agent';
  els['mode-chat'].classList.toggle('active', mode === 'chat');
  els['mode-agent'].classList.toggle('active', mode === 'agent');
  els['message-input'].placeholder = mode === 'agent' ? 'Give Ultron a task...' : 'Message Ultron...';
}

async function sendMessage() {
  const text = els['message-input'].value.trim();
  if (!text && state.attachedFiles.length === 0) return;
  if (state.isProcessing) return;

  if (!state.currentSessionId) await createSession(text || 'File upload');

  const files = [...state.attachedFiles];
  state.attachedFiles = [];
  renderFilePreviews();

  els['message-input'].value = ''; els['message-input'].style.height = 'auto'; els['send-btn'].disabled = true;
  hideWelcome();

  let displayText = text || (files.length === 1 ? `[${files[0].filename}]` : `[${files.length} files]`);
  addMessage('user', displayText, files);
  showThinking();
  state.isProcessing = true;

  try {
    // Extract provider_id from model value (format: "provider_id::model_name")
    let model = state.selectedModel;
    let providerId = null;
    if (model && model.includes('::')) {
      const parts = model.split('::');
      providerId = parts[0];
      model = parts.slice(1).join('::');
    } else if (!model) {
      model = null;
    }
    const resp = await fetch('/api/chat', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ session_id: state.currentSessionId, message: text || 'See attached files', is_agent: state.isAgent, model: model, provider_id: providerId, files }),
    });
    removeThinking();
    if (!resp.ok) { const err = await resp.json(); addMessage('assistant', 'Error: ' + (err.detail || 'Something went wrong')); return; }
    const data = await resp.json();
    addMessage('assistant', data.content);
    await loadSessions();
  } catch (err) { removeThinking(); addMessage('assistant', 'Connection error: ' + err.message); }
  finally { state.isProcessing = false; scrollToBottom(); }
}

async function createSession(title) {
  try {
    const r = await fetch('/api/sessions/', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({title: title.slice(0,50), is_agent: state.isAgent}) });
    state.currentSessionId = (await r.json()).id;
    await loadSessions();
  } catch { showToast('Failed to create session', 'error'); }
}

async function loadSessions() {
  try { const r = await fetch('/api/sessions/'); state.sessions = (await r.json()).sessions; renderSessionList(); } catch {}
}

function renderSessionList() {
  const c = els['session-list']; c.innerHTML = '';
  if (state.sessions.length === 0) { c.innerHTML = '<p class="empty-state" style="padding:16px;font-size:11px;">No conversations</p>'; return; }
  state.sessions.forEach(s => {
    const d = document.createElement('div');
    d.className = 'session-item' + (s.id === state.currentSessionId ? ' active' : '');
    d.innerHTML = `<div class="title">${esc(s.title)}</div><div class="meta"><span>${ta(s.updated_at)}</span>${s.is_agent ? '<span class="badge">Agent</span>' : ''}</div>`;
    d.addEventListener('click', () => loadSession(s.id));
    d.addEventListener('contextmenu', (e) => { e.preventDefault(); if (confirm('Delete?')) deleteSession(s.id); });
    c.appendChild(d);
  });
}

async function loadSession(sessionId) {
  try {
    const r = await fetch('/api/sessions/' + sessionId); const data = await r.json();
    state.currentSessionId = data.session.id; els['messages'].innerHTML = ''; hideWelcome();
    data.messages.forEach(m => addMessage(m.role, m.content));
    const s = state.sessions.find(x => x.id === sessionId); if (s) setMode(s.is_agent ? 'agent' : 'chat');
    renderSessionList(); scrollToBottom();
  } catch { showToast('Failed to load session', 'error'); }
}

async function deleteSession(sessionId) {
  await fetch('/api/sessions/' + sessionId, {method: 'DELETE'});
  if (state.currentSessionId === sessionId) { state.currentSessionId = null; els['messages'].innerHTML = ''; showWelcome(); }
  await loadSessions();
}

function addMessage(role, content, files) {
  const d = document.createElement('div'); d.className = 'message ' + role;
  const avatar = role === 'user' ? 'B' : role === 'tool' ? '\u2699' : 'U';
  const label = role === 'user' ? 'You' : role === 'tool' ? 'Tool' : 'Ultron';
  let body = fmt(content);
  if (files && files.length > 0) {
    body = files.map(f =>
      f.is_image ? `<img src="${f.url}" class="msg-image" alt="${esc(f.filename)}">`
        : `<a href="${f.url}" class="msg-file" target="_blank"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg> ${esc(f.filename)}</a>`
    ).join('') + body;
  }
  d.innerHTML = `<div class="message-row"><div class="message-avatar">${avatar}</div><div class="message-bubble"><div class="message-role">${label}</div>${body}</div></div>`;
  const thinker = els['messages'].querySelector('.thinking');
  if (role === 'user' && thinker) els['messages'].insertBefore(d, thinker); else els['messages'].appendChild(d);
  scrollToBottom();
}

function fmt(c) {
  if (!c) return ''; let h = esc(c);
  h = h.replace(/```(\w*)\n([\s\S]*?)```/g, (_, l, c) => `<pre><code>${esc(c)}</code></pre>`);
  h = h.replace(/`([^`]+)`/g, '<code>$1</code>');
  return h.replace(/\n/g, '<br>');
}

function showThinking() {
  const d = document.createElement('div'); d.className = 'message';
  d.innerHTML = `<div class="message-row"><div class="message-avatar" style="background:linear-gradient(135deg,var(--accent),var(--accent-secondary));color:#fff;">U</div><div class="thinking"><span></span><span></span><span></span></div></div>`;
  d.classList.add('thinking'); els['messages'].appendChild(d); scrollToBottom();
}
function removeThinking() { const t = els['messages'].querySelector('.thinking'); if (t) t.remove(); }
function hideWelcome() { els['welcome'].style.display = 'none'; }
function showWelcome() { els['welcome'].style.display = 'flex'; }
function scrollToBottom() { requestAnimationFrame(() => { document.getElementById('chat-container').scrollTop = 999999; }); }

async function checkLLMStatus() {
  try {
    const r = await fetch('/api/health'); const d = await r.json();
    const dot = els['llm-status'].querySelector('.status-dot'); const txt = els['llm-status'].querySelector('.status-text');
    if (d.llm_connected) { dot.className = 'status-dot connected'; txt.textContent = 'LLM connected'; }
    else { dot.className = 'status-dot disconnected'; txt.textContent = 'LLM disconnected'; }
  } catch {}
}

function newChat() {
  state.currentSessionId = null; els['messages'].innerHTML = ''; showWelcome();
  els['message-input'].value = ''; els['send-btn'].disabled = true; els['message-input'].focus();
  state.attachedFiles = []; renderFilePreviews(); renderSessionList();
}

// ── Calendar ──
async function loadCalendarEvents() {
  try {
    const r = await fetch('/api/calendar/accounts'); state.calendarAccounts = (await r.json()).accounts;
    const er = await fetch('/api/calendar/events?days=30'); const events = (await er.json()).events || [];
    const c = els['calendar-events'];
    if (events.length === 0) { c.innerHTML = '<p class="empty-state">No events. Add a calendar in Settings and sync.</p>'; return; }
    c.innerHTML = events.map(e =>
      `<div class="cal-event" style="border-left-color:${getCalColor(e.account_id)}">
        <div class="cal-time">${fmtTime(e.start)}${e.end ? ' - ' + fmtTime(e.end) : ''}</div>
        <div class="cal-title">${esc(e.title)}</div>
        ${e.description ? '<div class="cal-desc">' + esc(e.description.slice(0,100)) + '</div>' : ''}
        ${e.location ? '<div class="cal-loc">' + esc(e.location) + '</div>' : ''}
      </div>`).join('');
  } catch { els['calendar-events'].innerHTML = '<p class="empty-state">Failed to load events.</p>'; }
}
function getCalColor(id) { const a = state.calendarAccounts.find(x => x.id === id); return a ? a.color : 'var(--accent)'; }
async function syncAllCalendars() {
  for (const a of state.calendarAccounts) await fetch('/api/calendar/sync', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({account_id: a.id}) });
  showToast('Calendars synced'); loadCalendarEvents();
}

// ── Email ──
async function loadEmailAccounts() {
  try {
    const r = await fetch('/api/email/accounts'); state.emailAccounts = (await r.json()).accounts;
    const sel = els['email-account-select'];
    sel.innerHTML = '<option value="">Select account...</option>' + state.emailAccounts.map(a => `<option value="${a.id}">${esc(a.name)} (${esc(a.email)})</option>`).join('');
    if (state.emailAccounts.length > 0) { sel.value = state.emailAccounts[0].id; fetchEmails(); }
    else els['email-list'].innerHTML = '<p class="empty-state">No email accounts. Add in Settings.</p>';
  } catch {}
}
async function fetchEmails() {
  const id = els['email-account-select'].value; if (!id) return;
  els['email-list'].innerHTML = '<p class="empty-state">Loading...</p>';
  try {
    const r = await fetch('/api/email/fetch', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({account_id: id, limit: 30}) });
    const data = await r.json();
    if (data.error) { els['email-list'].innerHTML = '<p class="empty-state">' + data.error + '</p>'; return; }
    const msgs = data.messages || [];
    els['email-list'].innerHTML = msgs.map(m =>
      `<div class="email-item ${m.is_read ? '' : 'unread'}" data-id="${m.id}">
        <div class="email-subject">${esc(m.subject)}</div>
        <div class="email-sender">${esc(m.sender)}</div>
        <div class="email-preview">${esc((m.body||'').slice(0,120))}</div>
      </div>`).join('');
    els['email-list'].querySelectorAll('.email-item').forEach(item => {
      item.addEventListener('click', () => {
        els['compose-to'].value = item.querySelector('.email-sender').textContent;
        els['compose-subject'].value = 'Re: ' + item.querySelector('.email-subject').textContent;
        els['compose-body'].value = ''; els['compose-body'].dataset.replyTo = item.dataset.id;
        els['email-compose'].classList.remove('hidden');
      });
    });
  } catch { els['email-list'].innerHTML = '<p class="empty-state">Failed to fetch emails.</p>'; }
}
async function sendEmail() {
  const id = els['email-account-select'].value; if (!id) return;
  const to = els['compose-to'].value.trim(), subj = els['compose-subject'].value.trim(), body = els['compose-body'].value.trim();
  if (!to||!subj||!body) { showToast('Fill all fields', 'error'); return; }
  const r = await fetch('/api/email/send', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({account_id: id, to, subject: subj, body}) });
  const data = await r.json();
  if (data.error) { showToast('Error: '+data.error, 'error'); return; }
  showToast('Email sent!'); els['email-compose'].classList.add('hidden');
}
async function aiDraft() {
  const id = els['email-account-select'].value; const replyTo = els['compose-body'].dataset.replyTo;
  if (!replyTo) { showToast('Click an email first', 'error'); return; }
  const ctx = els['compose-body'].value || ''; els['compose-body'].value = 'Drafting...';
  const r = await fetch('/api/email/draft', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({account_id: id, message_id: replyTo, context: ctx}) });
  els['compose-body'].value = (await r.json()).draft || 'Failed';
}

// ── Memories ──
async function loadMemories() {
  try {
    const r = await fetch('/api/memories'); const data = await r.json();
    const c = els['memory-list'];
    if (!data.memories||!data.memories.length) { c.innerHTML = '<p class="empty-state">No memories stored yet.</p>'; return; }
    c.innerHTML = data.memories.map(m => `<div class="memory-card"><div class="memory-key">${esc(m.key)}</div><div class="memory-content">${esc(m.content)}</div></div>`).join('');
  } catch { els['memory-list'].innerHTML = '<p class="empty-state">Failed to load memories.</p>'; }
}

// ── Settings: Email Account ──
async function saveEmailAccount() {
  const data = { name: els['ea-name'].value, email: els['ea-email'].value, imap_host: els['ea-imap'].value, imap_port: parseInt(els['ea-imap-port'].value)||993, smtp_host: els['ea-smtp'].value, smtp_port: parseInt(els['ea-smtp-port'].value)||587, username: els['ea-user'].value, password: els['ea-pass'].value };
  if (!data.name||!data.email) { showToast('Name and email required', 'error'); return; }
  await fetch('/api/email/accounts', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) });
  showToast('Email account added');
  qa('#ea-name,#ea-email,#ea-imap,#ea-smtp,#ea-user,#ea-pass').forEach(el => el.value = '');
  loadEmailAccountsList(); loadEmailAccounts();
}
async function loadEmailAccountsList() {
  const r = await fetch('/api/email/accounts'); const data = await r.json();
  const c = els['email-accounts-list'];
  if (!data.accounts.length) { c.innerHTML = ''; return; }
  c.innerHTML = data.accounts.map(a => `<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 10px;background:var(--bg-elevated);border-radius:var(--radius-sm);margin-bottom:4px;"><span style="font-size:12px;">${esc(a.name)} (${esc(a.email)})</span><button class="btn-danger" onclick="deleteEmailAccount('${a.id}')">Delete</button></div>`).join('');
}
async function deleteEmailAccount(id) { await fetch('/api/email/accounts/' + id, {method: 'DELETE'}); loadEmailAccountsList(); loadEmailAccounts(); showToast('Deleted'); }

// ── Settings: Calendar ──
async function saveCalendarAccount() {
  const data = { name: els['ca-name'].value, caldav_url: els['ca-url'].value, username: els['ca-user'].value, password: els['ca-pass'].value };
  if (!data.name||!data.caldav_url||!data.username) { showToast('Name, URL, username required', 'error'); return; }
  await fetch('/api/calendar/accounts', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data) });
  showToast('Calendar account added'); qa('#ca-name,#ca-url,#ca-user,#ca-pass').forEach(el => el.value = ''); loadCalendarAccountsList();
}
async function loadCalendarAccountsList() {
  const r = await fetch('/api/calendar/accounts'); const data = await r.json();
  const c = els['calendar-accounts-list'];
  if (!data.accounts.length) { c.innerHTML = ''; return; }
  c.innerHTML = data.accounts.map(a => `<div style="display:flex;justify-content:space-between;align-items:center;padding:6px 10px;background:var(--bg-elevated);border-radius:var(--radius-sm);margin-bottom:4px;"><span style="font-size:12px;">${esc(a.name)} - ${esc(a.caldav_url)}</span><button class="btn-danger" onclick="deleteCalendarAccount('${a.id}')">Delete</button></div>`).join('');
}
async function deleteCalendarAccount(id) { await fetch('/api/calendar/accounts/' + id, {method: 'DELETE'}); loadCalendarAccountsList(); showToast('Deleted'); }

// ── Helpers ──
function esc(t) { const d = document.createElement('div'); d.textContent = t; return d.innerHTML; }
function ta(d) { const m = Math.floor((Date.now()-new Date(d).getTime())/60000); if(m<1)return 'now'; if(m<60)return m+'m'; const h=Math.floor(m/60);return h<24?h+'h':Math.floor(h/24)+'d'; }
function fmtTime(i) { if(!i)return ''; const d=new Date(i); return d.toLocaleDateString([],{month:'short',day:'numeric'})+' '+d.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'}); }
function showToast(m,t) { els['toast'].textContent=m; els['toast'].className='toast'+(t?' '+t:''); els['toast'].classList.remove('hidden'); setTimeout(()=>els['toast'].classList.add('hidden'),3000); }

window.deleteEmailAccount = deleteEmailAccount;
window.deleteCalendarAccount = deleteCalendarAccount;
