/* STAHL news pagination add-on. Keeps existing news card renderer intact by paginating its output. */
(() => {
  const PER_PAGE = 10;
  const grid = document.getElementById('newsGrid');
  if (!grid) return;
  let page = 1, query = '', source = 'all', all = [];
  const controls = document.createElement('div');
  controls.className = 'news-pagination';
  controls.innerHTML = `<div class="news-tools"><label>Search news <input id="newsSearch" type="search" placeholder="Search headlines"></label><label>Publisher <select id="newsSource"><option value="all">All sources</option></select></label></div><div class="news-pages"><button type="button" id="newsPrev">← Previous</button><span id="newsPageInfo" aria-live="polite"></span><button type="button" id="newsNext">Next →</button></div>`;
  grid.insertAdjacentElement('afterend', controls);
  const search = controls.querySelector('#newsSearch'), select = controls.querySelector('#newsSource');
  const prev = controls.querySelector('#newsPrev'), next = controls.querySelector('#newsNext'), info = controls.querySelector('#newsPageInfo');
  const css = document.createElement('style');
  css.textContent = `.news-pagination{margin:20px 0 26px;display:grid;gap:14px}.news-tools,.news-pages{display:flex;flex-wrap:wrap;gap:12px;align-items:end;justify-content:center}.news-tools label{display:grid;gap:5px;font-size:13px;font-weight:700;color:#19375a}.news-tools input,.news-tools select{border:1px solid #c9d8e8;border-radius:8px;background:white;padding:10px;color:#183653;min-width:180px}.news-pages button{background:#245b95;color:#fff;border:0;border-radius:8px;padding:10px 16px;cursor:pointer}.news-pages button:disabled{opacity:.4;cursor:not-allowed}#newsPageInfo{font-size:14px;color:#294564;padding:10px}`;
  document.head.append(css);
  function normalize(v) { return (v || '').toLowerCase(); }
  function render() {
    const filtered = all.filter(x => normalize(x.title+' '+x.summary).includes(query) && (source === 'all' || x.source === source));
    const pages = Math.max(1, Math.ceil(filtered.length/PER_PAGE)); page = Math.min(page, pages);
    grid.replaceChildren();
    filtered.slice((page-1)*PER_PAGE, page*PER_PAGE).forEach(x => {
      const card = document.createElement('article'); card.className = 'card news-card';
      const label = document.createElement('div'); label.className = 'eyebrow'; label.textContent = x.source || 'Cybersecurity news';
      const title = document.createElement('h3'); title.textContent = x.title || 'Untitled';
      const desc = document.createElement('p'); desc.textContent = x.summary || '';
      const date = document.createElement('small'); const d = new Date(x.published); date.textContent = Number.isNaN(d.getTime()) ? '' : d.toLocaleDateString();
      const link = document.createElement('a'); link.href = x.url; link.target='_blank'; link.rel='noopener noreferrer'; link.textContent='Read full news ↗'; link.className='btn';
      card.append(label,title,desc,date,link); grid.append(card);
    });
    if (!filtered.length) grid.textContent = 'No matching news articles.';
    info.textContent = `Page ${page} of ${pages} • ${filtered.length} articles`;
    prev.disabled = page === 1; next.disabled = page === pages;
  }
  search.addEventListener('input', () => { query=normalize(search.value.trim()); page=1; render(); });
  select.addEventListener('change', () => { source=select.value; page=1; render(); });
  prev.addEventListener('click', () => { if(page>1) {page--;render();grid.scrollIntoView({behavior:'smooth',block:'start'});} });
  next.addEventListener('click', () => {page++;render();grid.scrollIntoView({behavior:'smooth',block:'start'});});
  // Intercept the site's existing fetch of news.json without changing its PDF logic.
  const originalFetch = window.fetch.bind(window);
  window.fetch = async (...args) => {
    const response = await originalFetch(...args);
    const url = String(args[0] instanceof Request ? args[0].url : args[0]);
    if (/news\.json(?:[?#]|$)/.test(url) && response.ok) {
      response.clone().json().then(data => {
        if (!Array.isArray(data)) return;
        all = data.filter(x => x && x.url).sort((a,b) => Date.parse(b.published||0)-Date.parse(a.published||0));
        select.replaceChildren(new Option('All sources','all'));
        [...new Set(all.map(x=>x.source).filter(Boolean))].sort().forEach(s=>select.add(new Option(s,s)));
        page=1; render();
      }).catch(()=>{});
    }
    return response;
  };
  // The existing page may render after our async callback. Reapply after it finishes.
  const observer = new MutationObserver(() => {
    if (!all.length) return;
    if (grid.children.length > PER_PAGE || (grid.children.length && !grid.firstElementChild?.classList.contains('news-card'))) {
      observer.disconnect(); render(); observer.observe(grid,{childList:true});
    }
  });
  observer.observe(grid,{childList:true});
})();
