'use strict';
const $ = (selector) => document.querySelector(selector);
let documents = [], selected = '', listRequest = 0, documentRequest = 0;
let annotationDraft = null, selectedCurrent = '';
const labels = {'Background':'研究背景','Problem':'研究问题','Approach':'方法','Main Findings':'主要发现','Author-Stated Research Contributions':'作者陈述的贡献','Limitations':'局限性','Evidence Notes':'证据说明','Relevance':'相关性'};
function element(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
}
async function api(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let message = `读取失败（${response.status}），请刷新重试。`;
    try {const detail = await response.json(); if (detail.error) message = detail.error;} catch {}
    throw new Error(message);
  }
  return response.json();
}
function collectionLabel(name) {return name.replace(/-\d{8}T\d{6}Z$/, '').replace(/^llm-/, 'LLM · ').replaceAll('-', ' ');}
function showList() {
  const sort = $('#sort').value;
  documents.sort((a,b) => sort === 'modified' ? b.modified - a.modified : sort === 'year' ? (parseInt(b.year) || 0) - (parseInt(a.year) || 0) || a.title.localeCompare(b.title) : a.title.localeCompare(b.title));
  $('#count').textContent = `${documents.length} 份文件`;
  const list = $('#documents'); list.replaceChildren();
  for (const doc of documents) {
    const link = element('a','document'); link.href = '#doc=' + encodeURIComponent(doc.id);
    if (doc.id === (selectedCurrent || selected)) link.setAttribute('aria-current','page');
    const info = element('div','document-info');
    info.append(element('span','',doc.kind === 'paper' ? (doc.year.match(/\d{4}/)?.[0] || '论文总结') : '索引 / 汇编'));
    if (doc.status === 'PARTIAL') info.append(element('span','partial','部分总结'));
    link.append(info,element('h3','',doc.title),element('p','collection-name',collectionLabel(doc.collection)));
    if (doc.annotation.rating !== '未标注' || doc.annotation.notes) {
      const annotation = element('div','annotation-summary');
      if (doc.annotation.rating !== '未标注') annotation.append(element('span','rating-badge',doc.annotation.rating));
      if (doc.annotation.notes) annotation.append(element('span','note-indicator','有批注'));
      link.append(annotation);
    }
    list.append(link);
  }
  if (!documents.length) list.append(element('p','empty','没有找到匹配的总结。试试其他关键词或集合。'));
}
async function loadList() {
  const request = ++listRequest;
  const query = new URLSearchParams({q:$('#search').value,collection:$('#collection').value,kind:$('#kind').value,rating:$('#rating-filter').value});
  try {
    const data = await api('/api/documents?' + query);
    if (request !== listRequest) return;
    const select = $('#collection'), previous = select.value;
    select.replaceChildren(new Option('全部集合',''), ...data.collections.map(c => new Option(collectionLabel(c),c)));
    select.value = previous;
    const ratingFilter = $('#rating-filter'), previousRating = ratingFilter.value;
    ratingFilter.replaceChildren(new Option('所有标注',''), ...data.rating_options.map(r => new Option(r,r)));
    ratingFilter.value = previousRating;
    documents = data.documents;
    $('#stats').textContent = `${data.collections.length} 个集合 · ${data.total} 份总结与索引`;
    if (data.warning) $('#stats').textContent += ' · ' + data.warning;
    showList();
    if (!location.hash && documents.length && !selected) location.hash = 'doc=' + encodeURIComponent(documents[0].id);
  } catch (error) {
    if (request !== listRequest) return;
    $('#documents').replaceChildren(element('p','empty',error.message));
    $('#stats').textContent = '文献库暂时无法读取';
  }
}
function annotationEditor(doc) {
  const card = element('section','annotation-card');
  card.id = 'my-annotation';
  card.append(element('h2','','我的阅读标注'), element('p','save-state','评分与批注绑定文章，所有摘要版本共享。'));
  const form = element('form','annotation-form');
  form.setAttribute('aria-label','编辑文章标注与批注');
  const ratingLabel = element('label','','阅读评价'); ratingLabel.htmlFor = 'annotation-rating';
  const rating = element('select'); rating.id = 'annotation-rating';
  rating.append(...doc.rating_options.map(r => new Option(r,r)));
  rating.value = doc.annotation.rating;
  ratingLabel.append(rating);
  const notesLabel = element('label','','自定义批注'); notesLabel.htmlFor = 'annotation-notes';
  const notes = element('textarea'); notes.id = 'annotation-notes'; notes.rows = 4; notes.maxLength = 20000;
  notes.placeholder = '记录值得跟进的思路、疑问，或与自己研究的联系…'; notes.value = doc.annotation.notes;
  notesLabel.append(notes);
  const footer = element('div','annotation-footer');
  const save = element('button','button primary','保存标注'); save.type = 'submit'; save.disabled = true;
  const message = element('span','save-state'); message.setAttribute('role','status'); message.setAttribute('aria-live','polite');
  const state = {dirty:false}; annotationDraft = state;
  function savedMessage() {
    message.className = 'save-state';
    message.textContent = doc.annotation.updated_at ? '已保存 · ' + new Date(doc.annotation.updated_at).toLocaleString() : '选择评价或填写批注后保存';
  }
  function edited() {
    state.dirty = rating.value !== doc.annotation.rating || notes.value !== doc.annotation.notes;
    save.disabled = !state.dirty;
    if (state.dirty) {message.textContent = '有未保存的更改'; message.className = 'save-state dirty';}
    else savedMessage();
  }
  rating.addEventListener('change',edited); notes.addEventListener('input',edited);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (!state.dirty || save.disabled) return;
    save.disabled = true; rating.disabled = true; notes.disabled = true;
    message.textContent = '正在保存…'; message.className = 'save-state';
    try {
      const data = await api('/api/annotation?' + new URLSearchParams({id:doc.id}), {
        method:'PUT', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({rating:rating.value,notes:notes.value,revision:doc.annotation.revision})
      });
      doc.annotation = data.annotation; state.dirty = false; savedMessage();
      await loadList();
    } catch (error) {
      message.textContent = error.message; message.className = 'save-state error';
    } finally {
      rating.disabled = false; notes.disabled = false; save.disabled = !state.dirty;
    }
  });
  savedMessage(); footer.append(save,message); form.append(ratingLabel,notesLabel,footer); card.append(form);
  return card;
}
function localLinks(article, doc) {
  for (const a of article.querySelectorAll('a[href]')) {
    const href = a.getAttribute('href');
    if (href.startsWith('#')) {
      a.addEventListener('click', e => {e.preventDefault(); const wanted = decodeURIComponent(href.slice(1)); const target = [...article.querySelectorAll('[id]')].find(el => el.id === wanted); target?.scrollIntoView({behavior:'smooth'});});
      continue;
    }
    const target = new URL(href, location.origin + '/files/' + doc.id);
    if (target.origin === location.origin && target.pathname.startsWith('/files/')) {
      const id = decodeURIComponent(target.pathname.slice(7));
      a.href = id.toLowerCase().endsWith('.md') ? '/#doc=' + encodeURIComponent(id) : target.href;
    } else {
      a.target = '_blank'; a.rel = 'noopener noreferrer';
    }
  }
}
async function readHash() {
  const id = new URLSearchParams(location.hash.slice(1)).get('doc');
  if (!id) return;
  if (annotationDraft?.dirty && !window.confirm('批注尚未保存。是否放弃本次更改，继续打开文章？')) {
    history.replaceState(null,'','#doc=' + encodeURIComponent(selected));
    if ($('#summary-version')) $('#summary-version').value = selected;
    return;
  }
  annotationDraft = null;
  const request = ++documentRequest;
  selected = id; showList();
  const reader = $('#reader');
  reader.replaceChildren(element('p','empty','正在打开总结…')); $('#outline').replaceChildren();
  try {
    const doc = await api('/api/document?' + new URLSearchParams({id}));
    if (request !== documentRequest) return;
    selectedCurrent = doc.current_id || doc.id; showList();
    const head = element('header','paper-head');
    head.append(element('div','eyebrow',collectionLabel(doc.collection)),element('h1','paper-title',doc.title));
    if (doc.authors) head.append(element('p','authors',doc.authors));
    const details = element('div','details');
    for (const text of [doc.year, doc.status === 'PARTIAL' ? '部分总结' : doc.status === 'SUMMARIZED' ? '完整总结' : '', doc.meta['PDF pages'] ? `${doc.meta['PDF pages']} 页原文` : '']) {
      if (text) details.append(element('span','badge',text));
    }
    head.append(details);
    const actions = element('div','actions');
    if (doc.pdf) {const a = element('a','button primary','打开原文 PDF ↗'); a.href = doc.pdf; a.target = '_blank'; a.rel = 'noopener'; actions.append(a);}
    const raw = element('a','button','查看 Markdown'); raw.href = doc.raw; raw.target = '_blank'; raw.rel = 'noopener'; actions.append(raw);
    head.append(actions);
    if (doc.versions?.length > 1 || !doc.is_current) {
      const versions = element('label','version-picker','历史版本 ');
      const select = element('select'); select.id = 'summary-version';
      select.setAttribute('aria-label','选择摘要版本');
      for (const version of doc.versions || []) {
        const label = `${version.is_current ? '当前有效版本' : '历史版本'} · ${new Date(version.modified * 1000).toLocaleString()} · ${version.id.split('/').pop()}`;
        select.append(new Option(label, version.id));
      }
      if (![...select.options].some(option => option.value === doc.id)) select.append(new Option('未登记为有效版本 · ' + doc.id.split('/').pop(), doc.id));
      select.value = doc.id;
      select.addEventListener('change', () => {location.hash = 'doc=' + encodeURIComponent(select.value);});
      versions.append(select); head.append(versions);
      if (!doc.is_current) head.append(element('p','save-state','正在阅读历史或未发布版本；文献列表仅显示当前有效版本。'));
    }
    const article = element('article','markdown'); article.innerHTML = doc.html;
    localLinks(article,doc);
    const editor = annotationEditor(doc);
    const outline = $('#outline'); outline.append(element('div','eyebrow','本文目录'));
    const annotationLink = element('button','','我的阅读标注'); annotationLink.type = 'button';
    annotationLink.addEventListener('click', () => editor.scrollIntoView({behavior:'smooth',block:'start'})); outline.append(annotationLink);
    const headings = [...article.querySelectorAll('h2,h3')];
    for (const [index,h] of headings.entries()) {
      h.id = 'section-' + index;
      const link = element('button',h.tagName === 'H3' ? 'outline-sub' : '',labels[h.textContent] || h.textContent);
      link.type = 'button'; link.addEventListener('click', () => h.scrollIntoView({behavior:'smooth',block:'start'})); outline.append(link);
    }
    reader.replaceChildren(head,editor,article,element('footer','paper-foot',doc.id)); reader.scrollTop = 0;
    document.title = doc.title + ' · Hermes';
  } catch(error) {if (request === documentRequest) reader.replaceChildren(element('p','empty',error.message));}
}
let timer;
$('#search').addEventListener('input', () => {clearTimeout(timer); timer = setTimeout(loadList,200);});
$('#collection').addEventListener('change',loadList);
$('#kind').addEventListener('change',loadList);
$('#rating-filter').addEventListener('change',loadList);
$('#sort').addEventListener('change',showList);
$('#refresh').addEventListener('click',async () => {await loadList(); if(location.hash) await readHash();});
window.addEventListener('hashchange',readHash);
window.addEventListener('beforeunload', event => {
  if (annotationDraft?.dirty) {event.preventDefault(); event.returnValue = '';}
});
loadList(); readHash();
