"""Čítačka Fregeho korpusu: jedno posúvanie, navigácia a rozlíšené nadpisy."""
import streamlit as st

READER_HTML = """
<div class="fr-shell" lang="sk">
  <div class="fr-toolbar">
    <input id="fr-search" type="search" placeholder="Hľadať výraz alebo §" aria-label="Hľadať v texte" autocomplete="off" />
    <button id="fr-prev" type="button" aria-label="Predchádzajúci nález" title="Predchádzajúci nález">↑</button>
    <button id="fr-next" type="button" aria-label="Nasledujúci nález" title="Nasledujúci nález">↓</button>
    <button id="fr-first" type="button">Na začiatok</button>
    <button id="fr-last" type="button">Na koniec</button>
    <span id="fr-counter" aria-live="polite"></span>
  </div>
  <div id="fr-scroll" class="fr-scroll" tabindex="0" aria-label="Fregeho text">
    <div id="fr-content"></div>
    <div id="fr-end">Koniec vybraného textu</div>
  </div>
</div>
"""

READER_CSS = r"""
:host { display:block; width:100%; }
*, *::before, *::after { box-sizing: border-box; }
.fr-shell { display:flex; flex-direction:column; height:720px; max-height:720px;
  min-height:720px; overflow:hidden; width:100%;
  font-family:Georgia,'Times New Roman',serif; color:var(--st-text-color,#20242c); }
.fr-toolbar { display:flex; flex:0 0 auto; gap:6px; flex-wrap:wrap;
  padding:6px 0 10px; font:12px/1.3 system-ui,sans-serif; }
.fr-toolbar input { flex:1 1 175px; min-width:120px; border:1px solid #aeb6c1;
  background:var(--st-background-color,#fff); color:var(--st-text-color,#20242c);
  border-radius:6px; padding:8px; font:13px system-ui,sans-serif; }
.fr-toolbar button { border:1px solid #afb8c3; border-radius:6px; padding:6px 9px;
  min-height:34px; cursor:pointer; background:var(--st-background-color,#fff);
  color:var(--st-text-color,#20242c); font:12px system-ui,sans-serif; }
.fr-toolbar button:hover { background:#e9edf3; color:#1e2734; }
#fr-counter { align-self:center; flex-basis:100%; color:var(--st-text-color,#445); }
.fr-scroll { flex:1 1 0; min-height:0; overflow-y:auto; overflow-x:hidden;
  scrollbar-width:auto; scrollbar-color:#565d68 #e4e8ec; scrollbar-gutter:stable;
  overscroll-behavior:contain; border-top:1px solid #e6e8eb; }
.fr-scroll::-webkit-scrollbar { width:16px; }
.fr-scroll::-webkit-scrollbar-track {background:#e4e8ec}
.fr-scroll::-webkit-scrollbar-thumb {background:#565d68;border-radius:8px;border:3px solid #e4e8ec}
#fr-content { padding:12px 10px 8px 1px; }
.fr-heading { display:block; margin:18px 0 12px; color:var(--st-text-color,#20242c);
  font:700 21px/1.35 Georgia,'Times New Roman',serif; border-bottom:1px solid #c8cfd5;
  padding:0 0 8px; }
.fr-heading:first-child { margin-top:0; }
.fr-entry { display:block; padding:6px 5px 10px 8px; margin:0 0 7px;
  border:0; border-left:3px solid transparent; text-align:left; width:100%;
  background:transparent; color:var(--st-text-color,#20242c);
  border-radius:2px; cursor:pointer; font:18px/1.50 Georgia,'Times New Roman',serif;
  white-space:normal; overflow-wrap:break-word; }
.fr-entry:hover { background:#eef3f8; }
.fr-entry:focus-visible { outline:2px solid #2463ae; }
.fr-entry.is-selected { border-left-color:#4677a4; background:#eaf3fc; }
.fr-entry.is-hit { border-left-color:#b57903; background:#ffebac; color:#24211d; }
.fr-id { display:block; font:11px/1.4 system-ui,sans-serif; color:#757f8d;
  margin-bottom:3px; }
.fr-entry.is-hit .fr-id { color:#775000; }
.fr-note { font:14px/1.45 Georgia,'Times New Roman',serif; padding:5px 8px;
  margin:3px 0 9px; opacity:.72; border-left:2px solid #bfc6cc; }
#fr-end { margin-top:25px; padding:15px 10px 34px;
  border-top:1px solid #bfc6cc; font:13px system-ui,sans-serif; }
@media(max-width:750px) { .fr-entry{font-size:16px;} .fr-toolbar button{padding:5px 7px;} }
"""

READER_JS = r"""
export default function({parentElement, data, setTriggerValue}) {
  const root = parentElement.querySelector('.fr-shell');
  const scroll = root.querySelector('#fr-scroll');
  const content = root.querySelector('#fr-content');
  const input = root.querySelector('#fr-search');
  const counter = root.querySelector('#fr-counter');
  const prev = root.querySelector('#fr-prev');
  const next = root.querySelector('#fr-next');
  const first = root.querySelector('#fr-first');
  const last = root.querySelector('#fr-last');
  const rows = Array.isArray(data?.paragraphs) ? data.paragraphs : [];
  const storeName = 'frege.reader.v1.' + (data?.bookKey || 'default');
  const normalize = (s) => String(s ?? '').normalize('NFD')
    .replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const nodes = [];
  const fragment = document.createDocumentFragment();
  let active = 0;
  let hits = [];
  let scrollReady = false;
  let oldScroll = 0;
  let oldQuery = '';
  try {
    oldScroll = Number(sessionStorage.getItem(storeName+'.top')) || 0;
    oldQuery = sessionStorage.getItem(storeName+'.query') || '';
  } catch (_) {}

  for (const row of rows) {
    if (row.type === 'heading') {
      const h = document.createElement('div');
      h.className = 'fr-heading'; h.textContent = row.text;
      fragment.appendChild(h);
      continue;
    }
    if (row.type === 'note') {
      const note = document.createElement('div');
      note.className = 'fr-note'; note.textContent = row.text;
      fragment.appendChild(note);
      continue;
    }
    const button = document.createElement('button');
    button.className = 'fr-entry' + (row.id === data?.selected ? ' is-selected' : '');
    button.type = 'button';
    button.setAttribute('aria-label','Vysvetliť odsek ' + row.id);
    const ident = document.createElement('span');
    ident.className = 'fr-id';
    const location = [row.section === null || row.section === undefined ? '' : '§ '+row.section,
      row.source_print_page === null || row.source_print_page === undefined ? '' : 's. '+row.source_print_page,
      row.id].filter(Boolean);
    ident.textContent = location.join(' · ');
    const text = document.createElement('span'); text.textContent = row.text;
    button.append(ident,text);
    button.addEventListener('click', () => {
      for (const n of nodes) n.el.classList.toggle('is-selected',n.id===row.id);
      persist();
      setTriggerValue('selected',row.id);
    });
    fragment.appendChild(button);
    nodes.push({id:row.id,el:button, searchable:normalize(
      [row.text,row.id,row.section==null?'':'§ '+row.section,row.chapter||'',row.subchapter||''].join(' '))});
  }
  content.replaceChildren(fragment);

  const maxScroll=()=>Math.max(0,scroll.scrollHeight-scroll.clientHeight);
  function persist() {
    if (!scrollReady) return;
    try { sessionStorage.setItem(storeName+'.top',String(scroll.scrollTop)); } catch (_) {}
  }
  function go(position) {
    scrollReady=true;
    scroll.scrollTop=Math.max(0,Math.min(maxScroll(),position));
    persist();
  }
  function moveTo(el) {
    const y=el.getBoundingClientRect().top-scroll.getBoundingClientRect().top;
    go(scroll.scrollTop+y-12);
  }
  function draw() {
    for (const n of nodes) n.el.classList.remove('is-hit');
    if (!hits.length) {
      counter.textContent=input.value.trim()?'Žiadne nálezy':'';
      return;
    }
    const item=nodes[hits[active]];
    item.el.classList.add('is-hit');
    counter.textContent=`Nález ${active+1} z ${hits.length} · ${item.id}`;
  }
  function search(jump) {
    const q=normalize(input.value.trim());
    hits=q?nodes.flatMap((n,i)=>n.searchable.includes(q)?[i]:[]):[];
    active=0;
    draw();
    try { sessionStorage.setItem(storeName+'.query',input.value); } catch (_) {}
    if (jump && hits.length) moveTo(nodes[hits[0]].el);
  }
  function advance(delta) {
    if (!hits.length) return;
    active=(active+delta+hits.length)%hits.length;
    draw(); moveTo(nodes[hits[active]].el);
  }
  input.value=oldQuery;
  search(false);
  const onInput=()=>search(true);
  const onKey=(event)=>{
    if(event.key==='ArrowDown'||event.key==='Enter') {event.preventDefault();advance(1);}
    if(event.key==='ArrowUp') {event.preventDefault();advance(-1);}
  };
  const onPrev=()=>advance(-1);
  const onNext=()=>advance(1);
  const onFirst=()=>go(0);
  const onLast=()=>go(maxScroll());
  const onScroll=()=>persist();
  input.addEventListener('input',onInput);
  input.addEventListener('keydown',onKey);
  prev.addEventListener('click',onPrev);
  next.addEventListener('click',onNext);
  first.addEventListener('click',onFirst);
  last.addEventListener('click',onLast);
  scroll.addEventListener('scroll',onScroll,{passive:true});
  scroll.scrollTop=Math.max(0,Math.min(maxScroll(),oldScroll));
  scrollReady=true;
  return () => {
    input.removeEventListener('input',onInput);
    input.removeEventListener('keydown',onKey);
    prev.removeEventListener('click',onPrev);
    next.removeEventListener('click',onNext);
    first.removeEventListener('click',onFirst);
    last.removeEventListener('click',onLast);
    scroll.removeEventListener('scroll',onScroll);
  };
}
"""

book_reader = st.components.v2.component(
    name="frege_continuous_reader_v1",
    html=READER_HTML,
    css=READER_CSS,
    js=READER_JS,
    isolate_styles=True,
)
