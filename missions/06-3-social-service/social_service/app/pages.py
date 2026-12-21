"""간단한 프론트엔드 페이지 (로그인/회원가입/피드/프로필).

사용자 입력은 innerHTML에 직접 넣지 않고 textContent로 렌더링해
XSS를 방지한다. 상태 변경 요청에는 CSRF 토큰 헤더를 붙인다.
"""

PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>hypertokki 소셜</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 640px; margin: 2rem auto; padding: 0 1rem; }
  nav a { margin-right: 1rem; }
  input, textarea, button { display: block; width: 100%; margin: .4rem 0; padding: .5rem; box-sizing: border-box; }
  article { border: 1px solid #ddd; border-radius: 8px; padding: 1rem; margin: 1rem 0; }
  .meta { color: #666; font-size: .85rem; }
  #msg { color: #b00; min-height: 1.2em; }
</style>
</head>
<body>
<header>
  <h1>🐰 hypertokki 소셜</h1>
  <nav>
    <a href="/">홈</a><a href="/feed">팔로우 피드</a>
    <a href="/profile">내 프로필</a><a href="/login">로그인/가입</a>
    <button id="logout" type="button">로그아웃</button>
  </nav>
  <p id="who" class="meta"></p>
  <p id="msg"></p>
</header>
<main id="main"></main>
<script>
let csrf = null;
const main = document.getElementById('main');
const msg = document.getElementById('msg');

async function api(path, options = {}) {
  const headers = {'Content-Type': 'application/json', ...(options.headers || {})};
  if (csrf && options.method && options.method !== 'GET') headers['X-CSRF-Token'] = csrf;
  const res = await fetch(path, {...options, headers});
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || ('오류 ' + res.status));
  return data;
}
function el(tag, text) { const e = document.createElement(tag); if (text) e.textContent = text; return e; }
function showError(e) { msg.textContent = e.message; }

function renderPosts(posts) {
  main.replaceChildren();
  if (!posts.length) { main.append(el('p', '게시글이 없습니다.')); return; }
  for (const p of posts) {
    const a = el('article');
    a.append(el('h3', p.title), el('p', p.body));
    const meta = el('p', '@' + p.author.username + ' · ' + p.created_at);
    meta.className = 'meta'; a.append(meta); main.append(a);
  }
}
function postForm() {
  const form = el('form');
  const title = el('input'); title.placeholder = '제목'; title.required = true;
  const body = el('textarea'); body.placeholder = '본문'; body.required = true;
  const btn = el('button', '글쓰기'); btn.type = 'submit';
  form.append(title, body, btn);
  form.onsubmit = async (ev) => {
    ev.preventDefault();
    try {
      await api('/api/posts', {method: 'POST', body: JSON.stringify({title: title.value, body: body.value})});
      location.reload();
    } catch (e) { showError(e); }
  };
  return form;
}
async function home() {
  main.replaceChildren(el('h2', '전체 게시글'));
  if (csrf) main.append(postForm());
  const box = el('div'); main.append(box);
  const posts = (await api('/api/posts')).posts;
  const keep = [...main.children]; renderPosts(posts); main.prepend(...keep.slice(0, csrf ? 2 : 1));
}
async function feed() {
  main.replaceChildren(el('h2', '팔로우 피드'));
  const followForm = el('form');
  const name = el('input'); name.placeholder = '팔로우할 아이디'; name.required = true;
  const btn = el('button', '팔로우'); btn.type = 'submit';
  followForm.append(name, btn);
  followForm.onsubmit = async (ev) => {
    ev.preventDefault();
    try { await api('/api/users/' + encodeURIComponent(name.value) + '/follow', {method: 'POST', body: '{}'}); location.reload(); }
    catch (e) { showError(e); }
  };
  main.append(followForm);
  renderPosts((await api('/api/feed')).posts);
  main.prepend(el('h2', '팔로우 피드'), followForm);
}
async function profile() {
  const me = await api('/api/auth/me');
  main.replaceChildren(el('h2', '내 프로필 (@' + me.username + ')'));
  const form = el('form');
  const nick = el('input'); nick.value = me.nickname; nick.placeholder = '닉네임';
  const bio = el('textarea'); bio.value = me.bio; bio.placeholder = '소개';
  const btn = el('button', '수정'); btn.type = 'submit';
  form.append(nick, bio, btn);
  form.onsubmit = async (ev) => {
    ev.preventDefault();
    try { await api('/api/users/me', {method: 'PUT', body: JSON.stringify({nickname: nick.value, bio: bio.value})}); location.reload(); }
    catch (e) { showError(e); }
  };
  main.append(form, el('h3', '내 게시글'));
  const data = await api('/api/users/' + encodeURIComponent(me.username));
  for (const p of data.posts) {
    const a = el('article'); a.append(el('h4', p.title), el('p', p.body)); main.append(a);
  }
}
function authPage() {
  main.replaceChildren(el('h2', '로그인'));
  const login = el('form');
  const email = el('input'); email.type = 'email'; email.placeholder = '이메일'; email.required = true;
  const pw = el('input'); pw.type = 'password'; pw.placeholder = '비밀번호'; pw.required = true;
  const lb = el('button', '로그인'); lb.type = 'submit';
  login.append(email, pw, lb);
  login.onsubmit = async (ev) => {
    ev.preventDefault();
    try { await api('/api/auth/login', {method: 'POST', body: JSON.stringify({email: email.value, password: pw.value})}); location.href = '/feed'; }
    catch (e) { showError(e); }
  };
  const signup = el('form');
  const sEmail = el('input'); sEmail.type = 'email'; sEmail.placeholder = '이메일'; sEmail.required = true;
  const sName = el('input'); sName.placeholder = '아이디 (영문/숫자/_ 3~20자)'; sName.required = true;
  const sNick = el('input'); sNick.placeholder = '닉네임';
  const sPw = el('input'); sPw.type = 'password'; sPw.placeholder = '비밀번호 (8자 이상, 영문+숫자)'; sPw.required = true;
  const sb = el('button', '회원가입'); sb.type = 'submit';
  signup.append(sEmail, sName, sNick, sPw, sb);
  signup.onsubmit = async (ev) => {
    ev.preventDefault();
    try {
      await api('/api/auth/signup', {method: 'POST', body: JSON.stringify({email: sEmail.value, username: sName.value, nickname: sNick.value, password: sPw.value})});
      msg.textContent = '가입 완료! 로그인해 주세요.';
    } catch (e) { showError(e); }
  };
  main.append(login, el('h2', '회원가입'), signup);
}
document.getElementById('logout').onclick = async () => {
  try { await api('/api/auth/logout', {method: 'POST', body: '{}'}); } catch (e) {}
  location.href = '/login';
};
(async () => {
  try {
    const me = await api('/api/auth/me');
    csrf = me.csrf_token;
    document.getElementById('who').textContent = me.nickname + ' (@' + me.username + ') 로그인 중';
  } catch (e) { csrf = null; }
  try {
    if (location.pathname === '/login') authPage();
    else if (location.pathname === '/feed') await feed();
    else if (location.pathname === '/profile') await profile();
    else await home();
  } catch (e) { showError(e); }
})();
</script>
</body>
</html>
"""
