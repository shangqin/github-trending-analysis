(() => {
  const filter = document.querySelector('#filter');
  const query = document.querySelector('#q');
  const count = document.querySelector('#count');
  const empty = document.querySelector('#empty');
  const chips = [...filter.querySelectorAll('[data-tag]')];
  const normalize = s => s.normalize('NFKC').toLocaleLowerCase();
  const items = [...document.querySelectorAll('[data-search]')].map(el => ({
    el, tags: JSON.parse(el.dataset.tags), text: normalize(el.dataset.search)
  }));
  let tag = '';
  function read() {
    const p = new URLSearchParams(location.search);
    query.value = p.get('q') || '';
    tag = chips.some(el => el.dataset.tag === p.get('tag')) ? p.get('tag') : '';
  }
  function draw(sync = true) {
    const words = normalize(query.value).trim().split(/\s+/).filter(Boolean);
    let visible = 0;
    items.forEach(item => {
      const match = (!tag || item.tags.includes(tag)) && words.every(word => item.text.includes(word));
      item.el.hidden = !match;
      visible += Number(match);
    });
    chips.forEach(chip => chip.setAttribute('aria-pressed', String(chip.dataset.tag === tag)));
    count.textContent = '显示 ' + visible + ' / ' + items.length + ' 篇';
    empty.hidden = visible !== 0;
    if (sync) {
      const url = new URL(location.href);
      ['q','tag'].forEach((key) => url.searchParams.delete(key));
      if (query.value.trim()) url.searchParams.set('q',query.value.trim());
      if (tag) url.searchParams.set('tag',tag);
      history.replaceState(null,'',url);
    }
  }
  chips.forEach(chip => chip.addEventListener('click',() => { tag = chip.dataset.tag; draw(); }));
  query.addEventListener('input',() => draw());
  document.querySelector('#reset').addEventListener('click',() => { query.value = ''; tag = ''; draw(); query.focus(); });
  addEventListener('popstate',() => { read(); draw(false); });
  read();
  draw(false);
  filter.hidden = false;
})();
