"use strict";

/* 게시판 프론트엔드 (해시 라우팅 SPA)
 * 사용자 입력은 innerHTML에 넣지 않고 textContent로만 렌더링해
 * XSS(스크립트 삽입)를 막는다. */

const app = document.getElementById("app");

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = data.error || {};
    const details = err.details
      ? Object.values(err.details).join("\n")
      : "";
    throw new Error([err.message, details].filter(Boolean).join("\n") || "요청에 실패했습니다.");
  }
  return data;
}

function formatDate(iso) {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString("ko-KR");
}

function metaText(post) {
  return `${post.author} · ${formatDate(post.created_at)} · 조회 ${post.views} · 댓글 ${post.comment_count}`;
}

/* ---- 목록 ---------------------------------------------------------- */

const listState = { page: 1, q: "", field: "all", sort: "latest" };

async function renderList() {
  app.replaceChildren(el("p", "notice", "불러오는 중…"));

  const toolbar = el("form", "toolbar");
  const fieldSelect = el("select");
  [["all", "전체"], ["title", "제목"], ["content", "내용"], ["author", "작성자"]]
    .forEach(([value, label]) => {
      const opt = el("option", "", label);
      opt.value = value;
      fieldSelect.append(opt);
    });
  fieldSelect.value = listState.field;

  const searchInput = el("input");
  searchInput.type = "search";
  searchInput.placeholder = "검색어 입력";
  searchInput.value = listState.q;

  const sortSelect = el("select");
  [["latest", "최신순"], ["views", "조회수순"]].forEach(([value, label]) => {
    const opt = el("option", "", label);
    opt.value = value;
    sortSelect.append(opt);
  });
  sortSelect.value = listState.sort;

  const searchBtn = el("button", "btn btn-primary", "검색");
  searchBtn.type = "submit";
  toolbar.append(fieldSelect, searchInput, sortSelect, searchBtn);
  toolbar.addEventListener("submit", (event) => {
    event.preventDefault();
    if (!searchInput.value.trim()) {
      listState.q = "";
      listState.page = 1;
      renderListWithNotice("검색어가 비어 있어 전체 목록을 표시합니다.");
      return;
    }
    listState.q = searchInput.value.trim();
    listState.field = fieldSelect.value;
    listState.sort = sortSelect.value;
    listState.page = 1;
    renderList();
  });
  sortSelect.addEventListener("change", () => {
    listState.sort = sortSelect.value;
    listState.page = 1;
    renderList();
  });

  const params = new URLSearchParams({
    page: String(listState.page),
    per_page: "10",
    field: listState.field,
    sort: listState.sort,
  });
  if (listState.q) params.set("q", listState.q);

  let data;
  try {
    data = await api(`/api/posts?${params}`);
  } catch (err) {
    app.replaceChildren(toolbar, el("p", "error", err.message));
    return;
  }

  const children = [toolbar];
  if (data.notice) children.push(el("p", "notice", data.notice));
  children.push(el("p", "notice", `전체 ${data.total}개 글`));

  if (data.items.length === 0) {
    children.push(el("p", "notice",
      listState.q ? "검색 결과가 없습니다." : "아직 게시글이 없습니다. 첫 글을 써보세요!"));
  }

  const list = el("ul", "post-list");
  data.items.forEach((post) => {
    const item = el("li", "post-item");
    const link = el("a", "", post.title);
    link.href = `#/posts/${post.id}`;
    item.append(link, el("div", "meta", metaText(post)));
    list.append(item);
  });
  children.push(list);

  const pager = el("nav", "pagination");
  const prev = el("button", "btn", "이전");
  prev.disabled = !data.has_prev;
  prev.addEventListener("click", () => { listState.page -= 1; renderList(); });
  const next = el("button", "btn", "다음");
  next.disabled = !data.has_next;
  next.addEventListener("click", () => { listState.page += 1; renderList(); });
  pager.append(prev, el("span", "", `${data.page} / ${Math.max(data.total_pages, 1)} 페이지`), next);
  children.push(pager);

  app.replaceChildren(...children);
}

async function renderListWithNotice(notice) {
  await renderList();
  app.prepend(el("p", "notice", notice));
}

/* ---- 상세 + 댓글 ---------------------------------------------------- */

async function renderDetail(id) {
  app.replaceChildren(el("p", "notice", "불러오는 중…"));
  let post;
  try {
    ({ post } = await api(`/api/posts/${id}`));
  } catch (err) {
    app.replaceChildren(el("p", "error", err.message), backLink());
    return;
  }

  const article = el("article", "post");
  article.append(
    el("h1", "", post.title),
    el("div", "meta", metaText(post)),
    el("div", "post-body", post.content),
  );

  const actions = el("div", "actions");
  const editLink = el("a", "btn", "수정");
  editLink.href = `#/posts/${post.id}/edit`;
  const deleteBtn = el("button", "btn btn-danger", "삭제");
  deleteBtn.addEventListener("click", async () => {
    if (!confirm("이 게시글을 삭제할까요? 댓글도 함께 삭제됩니다.")) return;
    try {
      await api(`/api/posts/${post.id}`, { method: "DELETE" });
      location.hash = "#/";
    } catch (err) {
      alert(err.message);
    }
  });
  actions.append(backLink(), editLink, deleteBtn);
  article.append(actions);

  const commentsSection = el("section", "comments");
  commentsSection.append(el("h2", "", "댓글"));
  const commentList = el("div");
  commentsSection.append(commentList);

  async function loadComments() {
    const { comments } = await api(`/api/posts/${post.id}/comments`);
    commentList.replaceChildren(
      ...(comments.length
        ? comments.map((comment) => {
            const box = el("div", "comment");
            const meta = el("div", "meta");
            meta.append(el("span", "", `${comment.author} · ${formatDate(comment.created_at)}`));
            const del = el("button", "link-btn", "삭제");
            del.addEventListener("click", async () => {
              if (!confirm("이 댓글을 삭제할까요?")) return;
              await api(`/api/comments/${comment.id}`, { method: "DELETE" });
              loadComments();
            });
            meta.append(del);
            box.append(meta, el("p", "", comment.content));
            return box;
          })
        : [el("p", "notice", "아직 댓글이 없습니다.")]),
    );
  }
  await loadComments();

  const commentForm = el("form", "comment-form");
  const authorInput = el("input");
  authorInput.placeholder = "작성자 (비우면 익명)";
  authorInput.maxLength = 30;
  const contentInput = el("textarea");
  contentInput.placeholder = "댓글 내용";
  contentInput.required = true;
  const submit = el("button", "btn btn-primary", "댓글 등록");
  submit.type = "submit";
  const errorBox = el("p", "error");
  commentForm.append(authorInput, contentInput, errorBox, submit);
  commentForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api(`/api/posts/${post.id}/comments`, {
        method: "POST",
        body: JSON.stringify({ author: authorInput.value, content: contentInput.value }),
      });
      contentInput.value = "";
      errorBox.textContent = "";
      loadComments();
    } catch (err) {
      errorBox.textContent = err.message;
    }
  });
  commentsSection.append(commentForm);

  app.replaceChildren(article, commentsSection);
}

function backLink() {
  const link = el("a", "btn", "목록으로");
  link.href = "#/";
  return link;
}

/* ---- 작성/수정 ------------------------------------------------------ */

async function renderForm(id = null) {
  const isEdit = id !== null;
  let post = { title: "", content: "", author: "" };
  if (isEdit) {
    try {
      ({ post } = await api(`/api/posts/${id}?increment=false`));
    } catch (err) {
      app.replaceChildren(el("p", "error", err.message), backLink());
      return;
    }
  }

  const form = el("form", "post-form");
  form.append(el("h1", "", isEdit ? "게시글 수정" : "새 게시글"));

  const titleInput = el("input");
  titleInput.value = post.title;
  titleInput.maxLength = 100;
  titleInput.required = true;
  const titleLabel = el("label", "", "제목");
  titleLabel.append(titleInput);

  const authorInput = el("input");
  authorInput.value = post.author === "익명" ? "" : post.author;
  authorInput.placeholder = "비우면 익명";
  authorInput.maxLength = 30;
  const authorLabel = el("label", "", "작성자");
  authorLabel.append(authorInput);

  const contentInput = el("textarea");
  contentInput.value = post.content;
  contentInput.maxLength = 5000;
  contentInput.required = true;
  const contentLabel = el("label", "", "내용");
  contentLabel.append(contentInput);

  const errorBox = el("p", "error");
  const submit = el("button", "btn btn-primary", isEdit ? "수정 완료" : "등록");
  submit.type = "submit";
  const cancel = el("a", "btn", "취소");
  cancel.href = isEdit ? `#/posts/${id}` : "#/";

  const actions = el("div", "actions");
  actions.append(submit, cancel);
  form.append(titleLabel, authorLabel, contentLabel, errorBox, actions);

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = JSON.stringify({
      title: titleInput.value,
      content: contentInput.value,
      author: authorInput.value,
    });
    try {
      const data = isEdit
        ? await api(`/api/posts/${id}`, { method: "PUT", body: payload })
        : await api("/api/posts", { method: "POST", body: payload });
      location.hash = `#/posts/${data.post.id}`;
    } catch (err) {
      errorBox.textContent = err.message;
    }
  });

  app.replaceChildren(form);
}

/* ---- 라우터 ---------------------------------------------------------- */

function route() {
  const hash = location.hash || "#/";
  const detail = hash.match(/^#\/posts\/(\d+)$/);
  const edit = hash.match(/^#\/posts\/(\d+)\/edit$/);
  if (hash === "#/" || hash === "#") renderList();
  else if (hash === "#/new") renderForm();
  else if (edit) renderForm(Number(edit[1]));
  else if (detail) renderDetail(Number(detail[1]));
  else app.replaceChildren(el("p", "error", "페이지를 찾을 수 없습니다."), backLink());
}

window.addEventListener("hashchange", route);
route();
