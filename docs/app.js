const state = {
  data: null,
  category: 'all',
  query: '',
  activeItem: null
};

const els = {
  tabs: document.getElementById('categoryTabs'),
  count: document.getElementById('resultCount'),
  grid: document.getElementById('cardGrid'),
  empty: document.getElementById('emptyState'),
  search: document.getElementById('searchInput'),
  resetBtn: document.getElementById('resetFilterBtn'),
  themeToggle: document.getElementById('themeToggle'),
  themeIcon: document.getElementById('themeIcon'),
  modal: document.getElementById('detailModal'),
  modalCategory: document.getElementById('modalCategory'),
  modalTitle: document.getElementById('modalTitle'),
  modalEn: document.getElementById('modalEn'),
  modalImg: document.getElementById('modalImg'),
  modalSummary: document.getElementById('modalSummary'),
  modalWhen: document.getElementById('modalWhen'),
  modalPrompt: document.getElementById('modalPrompt'),
  modalTags: document.getElementById('modalTags'),
  modalCopyName: document.getElementById('modalCopyName'),
  modalCopyPrompt: document.getElementById('modalCopyPrompt'),
  modalDownload: document.getElementById('modalDownload'),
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

function getFilteredItems() {
  const q = state.query.trim().toLowerCase();
  return state.data.items.filter((item) => {
    if (state.category !== 'all' && item.category !== state.category) return false;
    if (!q) return true;
    const hay = [
      item.name,
      item.enName,
      item.summary,
      item.whenToUse,
      item.prompt,
      ...(item.tags || [])
    ].join(' ').toLowerCase();
    return hay.includes(q);
  });
}

function renderTabs() {
  const allCount = state.data.items.length;
  const defs = [
    { id: 'all', label: 'すべて', count: allCount },
    ...state.data.categories.map((c) => ({
      id: c.id,
      label: c.label,
      count: state.data.items.filter((it) => it.category === c.id).length
    }))
  ];

  els.tabs.innerHTML = '';
  defs.forEach((d) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'tab';
    btn.setAttribute('aria-pressed', String(state.category === d.id));
    btn.innerHTML = `<span>${d.label}</span><span class="tab__count">${d.count}</span>`;
    btn.addEventListener('click', () => {
      state.category = d.id;
      renderTabs();
      renderGrid();
    });
    els.tabs.appendChild(btn);
  });
}

function openModal(item) {
  state.activeItem = item;
  const gifUrl = `./gifs/${item.id}.gif?v=13`;
  els.modalCategory.textContent = categoryLabel(item.category);
  els.modalTitle.textContent = item.name;
  els.modalEn.textContent = item.enName;
  els.modalImg.src = gifUrl;
  els.modalImg.alt = `${item.name} のGIFアニメーション`;
  els.modalSummary.textContent = item.summary;
  els.modalWhen.textContent = item.whenToUse;
  els.modalPrompt.textContent = item.prompt;
  els.modalDownload.href = gifUrl;
  els.modalDownload.download = `${item.id}.gif`;

  els.modalTags.innerHTML = '';
  (item.tags || []).forEach((tag) => {
    const span = document.createElement('span');
    span.className = 'tag';
    span.textContent = `#${tag}`;
    els.modalTags.appendChild(span);
  });

  els.modal.showModal();
}

function renderGrid() {
  const items = getFilteredItems();
  els.count.textContent = `${items.length} / ${state.data.items.length} 件表示`;
  els.grid.innerHTML = '';

  if (items.length === 0) {
    els.empty.hidden = false;
    return;
  }
  els.empty.hidden = true;

  const frag = document.createDocumentFragment();
  items.forEach((item) => {
    const card = document.createElement('article');
    card.className = 'card';

    const media = document.createElement('div');
    media.className = 'card__media';
    media.setAttribute('role', 'button');
    media.tabIndex = 0;
    media.setAttribute('aria-label', `${item.name} の詳細を開く`);
    media.innerHTML = `
      <img src="./gifs/${item.id}.gif?v=13" alt="${item.name} の動き" loading="lazy" width="360" height="220" />
      <span class="card__zoom-hint">詳細・保存</span>
    `;
    media.addEventListener('click', () => openModal(item));
    media.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        openModal(item);
      }
    });

    const body = document.createElement('div');
    body.className = 'card__body';
    body.innerHTML = `
      <div class="card__meta">
        <span class="chip">${categoryLabel(item.category)}</span>
        <span class="card__en">${item.enName}</span>
      </div>
      <h2 class="card__title">${item.name}</h2>
      <p class="card__summary">${item.summary}</p>
    `;

    const actions = document.createElement('div');
    actions.className = 'card__actions';

    const copyNameBtn = document.createElement('button');
    copyNameBtn.type = 'button';
    copyNameBtn.className = 'btn';
    copyNameBtn.textContent = '名前をコピー';
    copyNameBtn.addEventListener('click', () => copyText(item.name, `「${item.name}」`));

    const copyPromptBtn = document.createElement('button');
    copyPromptBtn.type = 'button';
    copyPromptBtn.className = 'btn btn--primary';
    copyPromptBtn.textContent = 'AI指示文コピー';
    copyPromptBtn.addEventListener('click', () => copyText(item.prompt, 'AI指示文'));

    actions.append(copyNameBtn, copyPromptBtn);
    card.append(media, body, actions);
    frag.appendChild(card);
  });

  els.grid.appendChild(frag);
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
  const res = await fetch('./data/items.json?v=13', { cache: 'no-store' });
  state.data = await res.json();

  renderTabs();
  renderGrid();

  els.search.addEventListener('input', (e) => {
    state.query = e.target.value;
    renderGrid();
  });

  els.resetBtn.addEventListener('click', () => {
    state.category = 'all';
    state.query = '';
    els.search.value = '';
    renderTabs();
    renderGrid();
  });

  els.modalClose.addEventListener('click', () => els.modal.close());
  els.modal.addEventListener('click', (e) => {
    if (e.target === els.modal) els.modal.close();
  });
  els.modalCopyName.addEventListener('click', () => {
    if (state.activeItem) copyText(state.activeItem.name, `「${state.activeItem.name}」`);
  });
  els.modalCopyPrompt.addEventListener('click', () => {
    if (state.activeItem) copyText(state.activeItem.prompt, 'AI指示文');
  });
}

init();
