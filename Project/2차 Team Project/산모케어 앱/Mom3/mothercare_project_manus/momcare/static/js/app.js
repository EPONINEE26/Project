const initialData = JSON.parse(document.getElementById('initial-data').textContent || '{}');
const state = { checkin: { sleep: 3, meal: 3, mood: 3, pain: 2, energy: 3 }, epdsIndex: 0, epdsAnswers: [], posts: [], clinicFilter: 'all', communityFilter: 'all' };

const epdsQuestions = [
  { text: '나는 사물의 재미있는 면을 보고 웃을 수 있었다.', options: ['예전과 똑같았다.', '예전보다 조금 줄었다.', '확실히 줄었다.', '전혀 그렇지 않았다.'] },
  { text: '나는 어떤 일들을 기쁜 마음으로 기다렸다.', options: ['예전과 똑같았다.', '예전보다 조금 줄었다.', '확실히 줄었다.', '거의 그렇지 않았다.'] },
  { text: '일이 잘못될 때면 공연히 자신을 탓하였다.', options: ['대부분 그랬다.', '가끔 그랬다.', '자주 그렇지 않았다.', '전혀 그렇지 않았다.'] },
  { text: '나는 특별한 이유 없이 불안하거나 걱정스러웠다.', options: ['전혀 그러지 않았다.', '거의 그러지 않았다.', '가끔 그랬다.', '자주 그랬다.'] },
  { text: '특별한 이유 없이 무섭거나 안절부절 못하였다.', options: ['꽤 자주 그랬다.', '가끔 그랬다.', '거의 그러지 않았다.', '전혀 그러지 않았다.'] },
  { text: '요즘 들어 많은 일들이 힘겹게 느껴졌다.', options: ['대부분 그러했고 일을 전혀 처리할 수 없었다.', '가끔 그러했고 평소처럼 처리하기 힘들었다.', '그렇지 않았고 대체로 처리했다.', '평소와 다름없이 잘 처리했다.'] },
  { text: '너무 불행하다고 느껴서 잠을 잘 잘 수가 없었다.', options: ['대부분 그랬다.', '가끔 그랬다.', '자주 그렇진 않았다.', '전혀 그렇지 않았다.'] },
  { text: '슬프거나 비참하다고 느꼈다.', options: ['대부분 그랬다.', '자주 그렇지 않았다.', '가끔 그랬다.', '전혀 그렇지 않았다.'] },
  { text: '불행하다고 느껴서 울었다.', options: ['대부분 그랬다.', '자주 그랬다.', '가끔 그랬다.', '전혀 그렇지 않았다.'] },
  { text: '자해하고 싶은 마음이 생긴 적이 있다.', options: ['자주 그랬다.', '가끔 그랬다.', '거의 그렇지 않았다.', '전혀 그렇지 않았다.'] },
];

const infoCards = initialData.info_cards || [];
const clinics = initialData.clinics || [];
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

function showToast(message) {
  const toast = $('#toast');
  toast.textContent = message;
  toast.classList.add('show');
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.classList.remove('show'), 2600);
}

function showView(viewName) {
  $$('.view').forEach(view => view.classList.toggle('active', view.id === `view-${viewName}`));
  $$('.nav-item').forEach(item => item.classList.toggle('active', item.dataset.view === viewName));
  window.scrollTo({ top: 0, behavior: 'smooth' });
  $('.sidebar')?.classList.remove('open');
  if (viewName === 'info') renderInfo();
  if (viewName === 'clinic') renderClinics();
  if (viewName === 'community') loadPosts();
}

$$('[data-view]').forEach(button => button.addEventListener('click', () => showView(button.dataset.view)));
$('.mobile-menu')?.addEventListener('click', () => $('.sidebar').classList.toggle('open'));

function renderArticles() {
  const holder = $('#home-articles');
  if (!holder) return;
  holder.innerHTML = infoCards.slice(0, 3).map(card => articleCard(card)).join('');
}
function articleCard(card) {
  return `<article class="article-card ${card.color}" data-filter="${card.tag.includes('영양') ? 'nutrition' : card.tag.includes('운동') ? 'movement' : card.tag.includes('수면') ? 'sleep' : 'recovery'}"><div class="article-accent"></div><span class="label-chip">${card.tag}</span><h3>${card.title}</h3><p>${card.body}</p><div class="article-meta">읽는 시간 2분 <span>↗</span></div></article>`;
}
function renderInfo(filter = 'all') {
  const grid = $('#info-grid');
  if (!grid) return;
  const cards = filter === 'all' ? infoCards : infoCards.filter(card => {
    const text = `${card.tag}${card.title}`;
    return filter === 'nutrition' ? text.includes('영양') : filter === 'movement' ? text.includes('운동') : filter === 'sleep' ? text.includes('수면') : text.includes('회복');
  });
  grid.innerHTML = cards.map(articleCard).join('');
}
$$('.filter-tabs button').forEach(button => button.addEventListener('click', () => {
  $$('.filter-tabs button').forEach(item => item.classList.remove('active'));
  button.classList.add('active');
  renderInfo(button.dataset.filter);
}));
renderArticles();
renderInfo();

$$('.rating-buttons').forEach(group => {
  $$('.rating-buttons button', group).forEach(button => button.addEventListener('click', () => {
    $$('.rating-buttons button', group).forEach(item => item.classList.remove('selected'));
    button.classList.add('selected');
    state.checkin[group.dataset.field] = Number(button.dataset.value);
  }));
});

async function getSummary() {
  try {
    const response = await fetch('/api/summary');
    const data = await response.json();
    const values = Object.values(data.averages || {});
    const average = values.length ? values.reduce((sum, value) => sum + Number(value), 0) / values.length : 3.4;
    $('#average-number').textContent = average.toFixed(1);
    $('#average-progress').style.width = `${Math.round(average * 20)}%`;
    $('#wellness-score').textContent = Math.round(average * 20);
  } catch (error) { console.warn('summary unavailable', error); }
}
getSummary();

$('#checkin-form')?.addEventListener('submit', async event => {
  event.preventDefault();
  const payload = { ...state.checkin, note: $('#checkin-note').value };
  try {
    const response = await fetch('/api/checkins', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.message);
    const result = $('#checkin-result');
    result.innerHTML = `<h3>${data.summary}</h3><p>오늘의 회복 리듬은 <strong>${data.wellness}</strong>점이에요. 완벽하게 하려 하지 말고, 지금 필요한 한 가지를 골라보세요.</p><span class="result-meta">기록이 저장됐어요 · 통증이 심하거나 새로운 증상이 있다면 의료진에게 문의하세요.</span>`;
    result.classList.remove('hidden');
    showToast('오늘의 상태가 저장됐어요.');
    getSummary();
  } catch (error) { showToast(error.message || '저장하지 못했어요.'); }
});

function renderEpdsQuestion() {
  const question = epdsQuestions[state.epdsIndex];
  $('#epds-count').textContent = state.epdsIndex + 1;
  $('#epds-progress').style.width = `${(state.epdsIndex + 1) * 10}%`;
  $('#epds-question').innerHTML = `<div class="epds-question-number">QUESTION ${String(state.epdsIndex + 1).padStart(2, '0')}</div><div class="epds-question-text">${question.text}</div><div class="epds-options">${question.options.map((option, index) => `<button type="button" class="epds-option ${state.epdsAnswers[state.epdsIndex] === index ? 'selected' : ''}" data-answer="${index}">${option}</button>`).join('')}</div>`;
  $$('.epds-option').forEach(button => button.addEventListener('click', () => {
    state.epdsAnswers[state.epdsIndex] = Number(button.dataset.answer);
    $$('.epds-option').forEach(item => item.classList.remove('selected'));
    button.classList.add('selected');
  }));
  $('#epds-prev').disabled = state.epdsIndex === 0;
  $('#epds-next').innerHTML = state.epdsIndex === epdsQuestions.length - 1 ? '결과 확인 <span>→</span>' : '다음 <span>→</span>';
}
$('#epds-next')?.addEventListener('click', async () => {
  if (typeof state.epdsAnswers[state.epdsIndex] !== 'number') { showToast('가장 가까운 답을 하나 골라주세요.'); return; }
  if (state.epdsIndex < epdsQuestions.length - 1) { state.epdsIndex += 1; renderEpdsQuestion(); return; }
  try {
    const response = await fetch('/api/epds', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ answers: state.epdsAnswers }) });
    const data = await response.json();
    const result = $('#epds-result');
    result.innerHTML = `<h3>${data.label} · ${data.score}점</h3><p>${data.message}</p><span class="result-meta">이 결과는 선별용 참고자료예요. 증상이 지속되거나 일상에 영향을 준다면 전문가와 이야기해 주세요.</span>`;
    result.classList.remove('hidden');
    showToast(data.label === '즉시 도움 연결' ? '지금은 혼자 있지 말고 도움을 연결해주세요.' : '마음 자가체크가 저장됐어요.');
    result.scrollIntoView({ behavior: 'smooth', block: 'center' });
  } catch (error) { showToast('결과를 저장하지 못했어요.'); }
});
$('#epds-prev')?.addEventListener('click', () => { if (state.epdsIndex > 0) { state.epdsIndex -= 1; renderEpdsQuestion(); } });
renderEpdsQuestion();

$$('[data-question]').forEach(button => button.addEventListener('click', () => { $('#consult-question').value = button.dataset.question; $('#consult-question').focus(); }));
$('#consult-form')?.addEventListener('submit', async event => {
  event.preventDefault();
  const question = $('#consult-question').value.trim();
  if (!question) { showToast('질문을 먼저 적어주세요.'); return; }
  const result = $('#consult-result');
  result.innerHTML = '<p>질문을 읽고 있어요. 잠시만 기다려주세요…</p>';
  result.classList.remove('hidden');
  try {
    const response = await fetch('/api/ai-consult', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question }) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.message);
    result.innerHTML = `<h3>momcare 안내자의 답변</h3><p>${data.answer.replace(/\n/g, '<br>')}</p><span class="result-meta">${data.disclaimer}${data.used_openai ? ' · OpenAI 연결 답변' : ' · 기본 안전 안내 답변'}</span>`;
  } catch (error) { result.innerHTML = '<h3>잠시 연결이 어려워요.</h3><p>불편을 드려 죄송해요. 증상이 걱정되면 기관 안내에서 직접 도움을 찾아주세요.</p>'; }
});

function renderClinics() {
  const list = $('#clinic-list');
  if (!list) return;
  const query = ($('#clinic-search')?.value || '').toLowerCase();
  const filtered = clinics.filter(item => {
    const text = `${item.name}${item.type}${item.area}`.toLowerCase();
    const matchText = !query || text.includes(query);
    const matchFilter = state.clinicFilter === 'all' || (state.clinicFilter === 'night' ? item.type.includes('야간') : item.type.includes('상담'));
    return matchText && matchFilter;
  });
  list.innerHTML = filtered.map(item => `<article class="clinic-item"><div class="clinic-item-top"><h3>${item.name}</h3><span class="clinic-badge">${item.type}</span></div><p>${item.area} · ${item.hours}</p><div class="clinic-item-bottom"><span>전화 ${item.phone}</span><a href="${item.map}" target="_blank" rel="noreferrer">지도·상세 보기 ↗</a></div></article>`).join('') || '<div class="clinic-item"><p>검색 결과가 없어요. 지역명을 바꿔 다시 찾아보세요.</p></div>';
}
$('#clinic-search')?.addEventListener('input', renderClinics);
$$('[data-clinic-filter]').forEach(button => button.addEventListener('click', () => { state.clinicFilter = button.dataset.clinicFilter; $$('[data-clinic-filter]').forEach(item => item.classList.remove('active')); button.classList.add('active'); renderClinics(); }));
renderClinics();

function postCard(post, isDemo = false) {
  return `<article class="post-card" data-post-id="${post.id}"><div class="post-meta"><span class="post-category">#${post.category}</span><span>·</span><span>${post.nickname}</span><span>·</span><span>${post.created_at}</span></div><h3>${post.title}</h3><p>${post.content}</p><div class="post-actions"><button type="button" class="like-post">♡ 공감 ${post.likes}</button><button type="button" class="comment-post">말 걸기 ${post.comments || 0}</button></div></article>`;
}
async function loadPosts() {
  try {
    const response = await fetch('/api/posts');
    const data = await response.json();
    state.posts = [...(data.items || []), ...(data.demo || [])];
    renderPosts();
  } catch (error) { $('#post-list').innerHTML = '<div class="post-card"><p>게시글을 불러오지 못했어요.</p></div>'; }
}
function renderPosts() {
  const filtered = state.communityFilter === 'all' ? state.posts : state.posts.filter(post => post.category === state.communityFilter);
  $('#post-list').innerHTML = filtered.map(post => postCard(post, String(post.id).startsWith('demo'))).join('') || '<div class="post-card"><p>첫 이야기를 남겨보세요.</p></div>';
  $$('.like-post').forEach(button => button.addEventListener('click', async () => {
    const card = button.closest('.post-card');
    const id = card.dataset.postId;
    if (String(id).startsWith('demo')) { button.textContent = button.textContent.replace('♡', '♥').replace(/\d+$/, match => Number(match) + 1); showToast('공감을 보냈어요.'); return; }
    const response = await fetch(`/api/posts/${id}/like`, { method: 'POST' });
    const data = await response.json();
    button.textContent = `♥ 공감 ${data.likes}`;
  }));
  $$('.comment-post').forEach(button => button.addEventListener('click', () => showToast('댓글 기능은 다음 업데이트에서 더 편하게 준비할게요.')));
}
$$('[data-community-filter]').forEach(button => button.addEventListener('click', () => { state.communityFilter = button.dataset.communityFilter; $$('[data-community-filter]').forEach(item => item.classList.remove('active')); button.classList.add('active'); renderPosts(); }));

const modal = $('#post-modal');
$('#open-post-modal')?.addEventListener('click', () => { modal.classList.add('open'); modal.setAttribute('aria-hidden', 'false'); $('#post-title').focus(); });
$('#close-post-modal')?.addEventListener('click', () => { modal.classList.remove('open'); modal.setAttribute('aria-hidden', 'true'); });
modal?.addEventListener('click', event => { if (event.target === modal) $('#close-post-modal').click(); });
$('#prompt-write')?.addEventListener('click', () => { $('#open-post-modal').click(); $('#post-title').value = '이번 주에 나를 웃게 한 작은 일'; });
$('#post-form')?.addEventListener('submit', async event => {
  event.preventDefault();
  const payload = { category: $('#post-category').value, title: $('#post-title').value, content: $('#post-content').value };
  try {
    const response = await fetch('/api/posts', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.message);
    state.posts.unshift(data.item); renderPosts(); $('#post-form').reset(); $('#close-post-modal').click(); showToast('이야기가 라운지에 올라갔어요.');
  } catch (error) { showToast(error.message || '게시하지 못했어요.'); }
});
