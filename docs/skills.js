const state = {
  data: null,
  category: 'all',
  query: '',
  manualOnly: false,
  activeSkill: null
};

const els = {
  tabs: document.getElementById('categoryTabs'),
  count: document.getElementById('resultCount'),
  grid: document.getElementById('skillGrid'),
  empty: document.getElementById('emptyState'),
  search: document.getElementById('searchInput'),
  manualBtn: document.getElementById('manualFilterBtn'),
  resetBtn: document.getElementById('resetFilterBtn'),
  themeToggle: document.getElementById('themeToggle'),
  themeIcon: document.getElementById('themeIcon'),
  modal: document.getElementById('detailModal'),
  modalCategory: document.getElementById('modalCategory'),
  modalManualBadge: document.getElementById('modalManualBadge'),
  modalTitle: document.getElementById('modalTitle'),
  modalCommand: document.getElementById('modalCommand'),
  modalSummary: document.getElementById('modalSummary'),
  modalWhen: document.getElementById('modalWhen'),
  modalPrompt: document.getElementById('modalPrompt'),
  modalTags: document.getElementById('modalTags'),
  modalCopyCmd: document.getElementById('modalCopyCmd'),
  modalCopyPrompt: document.getElementById('modalCopyPrompt'),
  modalClose: document.getElementById('modalClose'),
  toast: document.getElementById('toast')
};

let toastTimer = null;
function showToast(msg) {
  els.toast.textContent = msg;
  els.toast.classList.add('is-show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => els.toast.classList.remove('is-show'), 1800);
}

async function copyText(text, label) {
  try {
    await navigator.clipboard.writeText(text);
    showToast(`${label}をコピーしました`);
  } catch {
    const ta = document.createElement('textarea');
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    ta.remove();
    showToast(`${label}をコピーしました`);
  }
}

function categoryLabel(catId) {
  const found = state.data.categories.find((c) => c.id === catId);
  return found ? found.label : catId;
}

function getFiltered() {
  const q = state.query.trim().toLowerCase();
  return state.data.skills.filter((sk) => {
    if (state.category !== 'all' && sk.category !== state.category) return false;
    if (state.manualOnly && !sk.manualOnly) return false;
    if (!q) return true;
    const hay = [
      sk.id,
      sk.name,
      sk.command,
      sk.title,
      sk.summary,
      sk.when,
      sk.prompt,
      ...(sk.tags || [])
    ].join(' ').toLowerCase();
    return hay.includes(q);
  });
}

function renderTabs() {
  els.tabs.innerHTML = '';
  for (const cat of state.data.categories) {
    const count = cat.id === 'all'
      ? state.data.skills.length
      : state.data.skills.filter((s) => s.category === cat.id).length;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'tab';
    btn.setAttribute('aria-pressed', String(state.category === cat.id));
    btn.appendChild(document.createTextNode(`${cat.short || cat.label} `));
    const countSpan = document.createElement('span');
    countSpan.className = 'tab__count';
    countSpan.textContent = String(count);
    btn.appendChild(countSpan);
    btn.addEventListener('click', () => {
      state.category = cat.id;
      renderTabs();
      renderGrid();
    });
    els.tabs.appendChild(btn);
  }
}

function openModal(sk) {
  state.activeSkill = sk;
  els.modalCategory.textContent = categoryLabel(sk.category);
  els.modalManualBadge.hidden = !sk.manualOnly;
  els.modalTitle.textContent = sk.title;
  els.modalCommand.textContent = sk.command;
  els.modalSummary.textContent = sk.summary;
  els.modalWhen.textContent = sk.when;
  els.modalPrompt.textContent = sk.prompt;
  els.modalTags.innerHTML = '';
  for (const t of sk.tags || []) {
    const span = document.createElement('span');
    span.className = 'tag';
    span.textContent = `#${t}`;
    els.modalTags.appendChild(span);
  }
  els.modal.showModal();
}

function renderGrid() {
  const list = getFiltered();
  els.count.textContent = `${list.length} / ${state.data.skills.length} 件`;
  els.grid.innerHTML = '';
  els.empty.hidden = list.length > 0;

  for (const sk of list) {
    const card = document.createElement('article');
    card.className = 'card skill-card';

    const head = document.createElement('div');
    head.className = 'skill-card__head';
    head.setAttribute('role', 'button');
    head.tabIndex = 0;
    head.setAttribute('aria-label', `${sk.title} の詳細を見る`);
    head.addEventListener('click', () => openModal(sk));
    head.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        openModal(sk);
      }
    });

    const badges = document.createElement('div');
    badges.className = 'skill-badges';
    const catChip = document.createElement('span');
    catChip.className = 'chip';
    catChip.textContent = categoryLabel(sk.category);
    badges.appendChild(catChip);

    if (sk.manualOnly) {
      const mChip = document.createElement('span');
      mChip.className = 'chip chip--warn';
      mChip.textContent = '手動呼出';
      badges.appendChild(mChip);
    }

    const cmdCode = document.createElement('code');
    cmdCode.className = 'skill-cmd';
    cmdCode.textContent = sk.command;

    head.appendChild(badges);
    head.appendChild(cmdCode);

    const body = document.createElement('div');
    body.className = 'card__body skill-card__body';

    const title = document.createElement('h2');
    title.className = 'card__title';
    title.textContent = sk.title;
    title.addEventListener('click', () => openModal(sk));

    const summary = document.createElement('p');
    summary.className = 'card__summary';
    summary.textContent = sk.summary;

    const whenBox = document.createElement('p');
    whenBox.className = 'skill-when';
    whenBox.textContent = `使いどころ: ${sk.when}`;

    const tags = document.createElement('div');
    tags.className = 'tags';
    for (const t of (sk.tags || []).slice(0, 4)) {
      const span = document.createElement('span');
      span.className = 'tag';
      span.textContent = `#${t}`;
      tags.appendChild(span);
    }

    const actions = document.createElement('div');
    actions.className = 'card__actions';

    const copyCmdBtn = document.createElement('button');
    copyCmdBtn.type = 'button';
    copyCmdBtn.className = 'btn';
    copyCmdBtn.textContent = 'コマンドコピー';
    copyCmdBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      copyText(sk.command, `「${sk.command}」`);
    });

    const copyPromptBtn = document.createElement('button');
    copyPromptBtn.type = 'button';
    copyPromptBtn.className = 'btn btn--primary';
    copyPromptBtn.textContent = '指示文コピー';
    copyPromptBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      copyText(sk.prompt, '指示文');
    });

    actions.appendChild(copyCmdBtn);
    actions.appendChild(copyPromptBtn);

    body.appendChild(title);
    body.appendChild(summary);
    body.appendChild(whenBox);
    body.appendChild(tags);
    body.appendChild(actions);

    card.appendChild(head);
    card.appendChild(body);
    els.grid.appendChild(card);
  }
}

function initTheme() {
  const saved = localStorage.getItem('zukan-theme') || 'dark';
  document.documentElement.dataset.theme = saved;
  els.themeIcon.textContent = saved === 'dark' ? '☀' : '☾';

  els.themeToggle.addEventListener('click', () => {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    localStorage.setItem('zukan-theme', next);
    els.themeIcon.textContent = next === 'dark' ? '☀' : '☾';
  });
}

async function init() {
  initTheme();
  const res = await fetch('./data/skills.json?v=10', { cache: 'no-store' });
  state.data = await res.json();

  renderTabs();
  renderGrid();

  els.search.addEventListener('input', (e) => {
    state.query = e.target.value;
    renderGrid();
  });

  els.manualBtn.addEventListener('click', () => {
    state.manualOnly = !state.manualOnly;
    els.manualBtn.setAttribute('aria-pressed', String(state.manualOnly));
    els.manualBtn.classList.toggle('is-active', state.manualOnly);
    renderGrid();
  });

  els.resetBtn.addEventListener('click', () => {
    state.category = 'all';
    state.query = '';
    state.manualOnly = false;
    els.search.value = '';
    els.manualBtn.setAttribute('aria-pressed', 'false');
    els.manualBtn.classList.remove('is-active');
    renderTabs();
    renderGrid();
  });

  els.modalClose.addEventListener('click', () => els.modal.close());
  els.modal.addEventListener('click', (e) => {
    if (e.target === els.modal) els.modal.close();
  });
  els.modalCopyCmd.addEventListener('click', () => {
    if (state.activeSkill) copyText(state.activeSkill.command, `「${state.activeSkill.command}」`);
  });
  els.modalCopyPrompt.addEventListener('click', () => {
    if (state.activeSkill) copyText(state.activeSkill.prompt, '指示文');
  });
}

init();
