// ============================================================
// masan-goguma 포트폴리오 스크립트
// 핵심 흐름: 이벤트 발생 -> 상태 변화 -> DOM 다시 그리기(렌더링)
// 이 흐름이 나중에 배울 React의 상태-렌더링 개념의 기초가 된다.
// ============================================================

const GITHUB_USERNAME = "masan-goguma";
const GITHUB_API_URL = `https://api.github.com/users/${GITHUB_USERNAME}/repos?sort=updated&per_page=100`;
const THEME_STORAGE_KEY = "portfolio-theme";

// 스크롤 임계값 (README에 조정 가능함을 명시)
const NAV_SCROLL_THRESHOLD = 60; // px: 이보다 많이 스크롤하면 내비게이션 배경 변경
const SCROLL_TOP_THRESHOLD = 300; // px: 이보다 많이 스크롤하면 맨 위로 버튼 표시

// 자주 쓰는 DOM 요소들을 미리 선택해 둔다
const header = document.querySelector("#site-header");
const hamburger = document.querySelector("#hamburger");
const navMenu = document.querySelector("#nav-menu");
const themeToggle = document.querySelector("#theme-toggle");
const themeIcon = document.querySelector("#theme-icon");
const themeLabel = document.querySelector("#theme-label");
const scrollTopButton = document.querySelector("#scroll-top");
const typingText = document.querySelector("#typing-text");
const projectFilters = document.querySelector("#project-filters");
const projectStatus = document.querySelector("#project-status");
const projectsGrid = document.querySelector("#projects-grid");
const contactForm = document.querySelector("#contact-form");
const formSuccess = document.querySelector("#form-success");

// ============================================================
// 상태(state): 화면을 결정하는 값들을 한곳에 모아 둔다
// ============================================================
const state = {
  theme: "light", // "light" | "dark"
  menuOpen: false,
  projects: [], // GitHub API에서 받아온 저장소 목록
  projectStatus: "idle", // "idle" | "loading" | "success" | "error"
  languageFilter: "전체", // 선택된 언어 필터
};

// ============================================================
// 흐름 1: 다크 모드 토글 (이벤트 -> 상태 -> 렌더링 + 저장)
// ============================================================
const renderTheme = () => {
  const { theme } = state; // 구조 분해 할당으로 상태 값을 꺼낸다
  const isDark = theme === "dark";

  document.documentElement.setAttribute("data-theme", theme);
  themeIcon.textContent = isDark ? "☀️" : "🌙";
  themeLabel.textContent = isDark ? "라이트 모드" : "다크 모드";
  themeToggle.setAttribute("aria-pressed", String(isDark));
  themeToggle.setAttribute("aria-label", isDark ? "라이트 모드로 전환" : "다크 모드로 전환");
};

const setTheme = (theme, { save = true } = {}) => {
  state.theme = theme;
  if (save) {
    localStorage.setItem(THEME_STORAGE_KEY, theme);
  }
  renderTheme();
};

// 첫 방문: 저장된 설정이 있으면 그것을, 없으면 운영체제 설정을 따른다
const initTheme = () => {
  const savedTheme = localStorage.getItem(THEME_STORAGE_KEY);
  if (savedTheme === "dark" || savedTheme === "light") {
    setTheme(savedTheme, { save: false });
    return;
  }
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  setTheme(prefersDark ? "dark" : "light", { save: false });
};

themeToggle.addEventListener("click", () => {
  setTheme(state.theme === "dark" ? "light" : "dark");
});

// ============================================================
// 흐름 2: 햄버거 메뉴 토글 (이벤트 -> 상태 -> classList 렌더링)
// ============================================================
const renderMenu = () => {
  navMenu.classList.toggle("active", state.menuOpen);
  hamburger.classList.toggle("active", state.menuOpen);
  hamburger.setAttribute("aria-expanded", String(state.menuOpen));
  hamburger.setAttribute("aria-label", state.menuOpen ? "메뉴 닫기" : "메뉴 열기");
};

hamburger.addEventListener("click", () => {
  state.menuOpen = !state.menuOpen;
  renderMenu();
});

// 메뉴 링크를 누르면 메뉴를 닫는다 (앵커 이동은 CSS의 smooth 스크롤이 처리)
document.querySelectorAll(".nav-link").forEach((link) => {
  link.addEventListener("click", () => {
    state.menuOpen = false;
    renderMenu();
  });
});

// ============================================================
// 스크롤 이벤트: 내비게이션 배경 + 맨 위로 버튼 표시
// ============================================================
const handleScroll = () => {
  const scrollY = window.scrollY;
  header.classList.toggle("scrolled", scrollY > NAV_SCROLL_THRESHOLD);
  scrollTopButton.classList.toggle("show", scrollY > SCROLL_TOP_THRESHOLD);
};

window.addEventListener("scroll", handleScroll, { passive: true });

scrollTopButton.addEventListener("click", () => {
  window.scrollTo({ top: 0, behavior: "smooth" });
});

// ============================================================
// 스크롤 애니메이션: IntersectionObserver로 요소가 보이면 나타내기
// ============================================================
const initRevealAnimations = () => {
  const revealElements = document.querySelectorAll(".reveal");

  if (!("IntersectionObserver" in window)) {
    revealElements.forEach((element) => element.classList.add("visible"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.2 }
  );

  revealElements.forEach((element) => observer.observe(element));
};

// ============================================================
// Hero 타이핑 효과
// ============================================================
const TYPING_PHRASES = [
  "웹 개발을 배우는 중입니다.",
  "AI/SW 학습을 시작했습니다.",
  "미션을 하나씩 쌓아 가는 중입니다.",
];

const initTyping = () => {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    typingText.textContent = TYPING_PHRASES[0];
    return;
  }

  let phraseIndex = 0;
  let charIndex = 0;
  let isDeleting = false;

  const tick = () => {
    const phrase = TYPING_PHRASES[phraseIndex];

    if (isDeleting) {
      charIndex -= 1;
    } else {
      charIndex += 1;
    }
    typingText.textContent = phrase.slice(0, charIndex);

    let delay = isDeleting ? 45 : 95;

    if (!isDeleting && charIndex === phrase.length) {
      delay = 1600; // 문장이 완성되면 잠시 멈춤
      isDeleting = true;
    } else if (isDeleting && charIndex === 0) {
      isDeleting = false;
      phraseIndex = (phraseIndex + 1) % TYPING_PHRASES.length;
      delay = 350;
    }

    setTimeout(tick, delay);
  };

  tick();
};

// ============================================================
// 흐름 3: GitHub 프로젝트 (API 상태: 로딩 -> 성공/에러/비어 있음)
// ============================================================

// API에서 온 문자열을 그대로 innerHTML에 넣으면 위험하므로 이스케이프한다
const escapeHtml = (value) =>
  String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");

// 저장소 하나를 카드 HTML 문자열로 변환한다 (map과 함께 사용)
const projectCardTemplate = (repo) => {
  const {
    name,
    description,
    html_url: htmlUrl,
    language,
    stargazers_count: starCount,
    forks_count: forkCount,
    updated_at: updatedAt,
  } = repo; // 구조 분해 할당 + 이름 바꾸기

  const safeName = escapeHtml(name);
  const safeDescription = escapeHtml(description || "설명이 아직 없는 저장소예요.");
  const safeLanguage = escapeHtml(language || "기타");
  const updatedDate = new Date(updatedAt).toLocaleDateString("ko-KR");

  return `
    <article class="card project-card">
      <h3>${safeName}</h3>
      <p class="project-description">${safeDescription}</p>
      <div class="project-meta">
        <span class="project-language">
          <span class="language-dot" aria-hidden="true"></span>${safeLanguage}
        </span>
        <span aria-label="별 ${starCount}개">⭐ ${starCount}</span>
        <span aria-label="포크 ${forkCount}개">🍴 ${forkCount}</span>
        <span>최근 업데이트 ${updatedDate}</span>
      </div>
      <a class="project-link" href="${escapeHtml(htmlUrl)}" target="_blank" rel="noopener noreferrer">
        저장소 보기 →
      </a>
    </article>
  `;
};

// 언어 필터 버튼들을 상태에 맞춰 다시 그린다
const renderProjectFilters = () => {
  const languages = [
    "전체",
    ...new Set(state.projects.map((repo) => repo.language || "기타")),
  ];

  projectFilters.innerHTML = languages
    .map(
      (language) => `
        <button type="button" class="filter-btn${language === state.languageFilter ? " active" : ""}"
                data-language="${escapeHtml(language)}"
                aria-pressed="${language === state.languageFilter}">
          ${escapeHtml(language)}
        </button>
      `
    )
    .join("");
};

// 프로젝트 영역 전체를 현재 상태 기준으로 다시 그린다
const renderProjects = () => {
  renderProjectFilters();

  if (state.projectStatus === "loading") {
    projectsGrid.innerHTML = "";
    projectStatus.innerHTML = `
      <div class="status-box">
        <span class="spinner" aria-hidden="true"></span>
        <p>로딩 중... GitHub에서 프로젝트를 불러오고 있어요.</p>
      </div>
    `;
    return;
  }

  if (state.projectStatus === "error") {
    projectsGrid.innerHTML = "";
    projectStatus.innerHTML = `
      <div class="status-box">
        <p>프로젝트를 불러올 수 없습니다. 네트워크 상태나 GitHub API 호출 제한을 확인해 주세요.</p>
        <button type="button" class="btn btn-primary" id="retry-projects">다시 시도</button>
      </div>
    `;
    return;
  }

  if (state.projectStatus === "success") {
    // filter()로 선택된 언어의 프로젝트만 골라낸다
    const visibleProjects =
      state.languageFilter === "전체"
        ? state.projects
        : state.projects.filter(
            (repo) => (repo.language || "기타") === state.languageFilter
          );

    if (visibleProjects.length === 0) {
      projectsGrid.innerHTML = "";
      projectStatus.innerHTML = `
        <div class="status-box">
          <p>표시할 프로젝트가 없습니다.</p>
        </div>
      `;
      return;
    }

    projectStatus.innerHTML = "";
    // map()으로 데이터 배열을 카드 HTML 배열로 바꾸고 join()으로 합친다
    projectsGrid.innerHTML = visibleProjects.map(projectCardTemplate).join("");
  }
};

// GitHub API 호출: fetch + async/await + try/catch
const loadProjects = async () => {
  state.projectStatus = "loading";
  renderProjects();

  try {
    const response = await fetch(GITHUB_API_URL);

    if (!response.ok) {
      // 403(호출 제한 포함) 등 실패 응답은 에러 상태로 처리한다
      throw new Error(`GitHub API 응답 오류: ${response.status}`);
    }

    const repos = await response.json();
    state.projects = Array.isArray(repos) ? repos : [];
    state.projectStatus = "success";
  } catch {
    // 네트워크 실패나 API 제한(403)은 에러 상태 UI로 안내한다
    state.projects = [];
    state.projectStatus = "error";
  }

  renderProjects();
};

// 필터 버튼과 재시도 버튼은 동적으로 생기므로 부모에 이벤트를 위임한다
projectFilters.addEventListener("click", (event) => {
  const button = event.target.closest(".filter-btn");
  if (!button) return;
  state.languageFilter = button.dataset.language;
  renderProjects();
});

projectStatus.addEventListener("click", (event) => {
  if (event.target.closest("#retry-projects")) {
    loadProjects();
  }
});

// ============================================================
// 흐름 4: 연락 폼 검증 (입력 상태 -> 에러/성공 메시지 렌더링)
// ============================================================
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const formFields = [
  {
    input: document.querySelector("#contact-name"),
    error: document.querySelector("#error-name"),
    validate: (value) => (value.trim() ? "" : "이름을 입력해 주세요."),
  },
  {
    input: document.querySelector("#contact-email"),
    error: document.querySelector("#error-email"),
    validate: (value) => {
      if (!value.trim()) return "이메일을 입력해 주세요.";
      if (!EMAIL_PATTERN.test(value.trim())) return "이메일 형식이 올바르지 않아요. 예: name@example.com";
      return "";
    },
  },
  {
    input: document.querySelector("#contact-message"),
    error: document.querySelector("#error-message"),
    validate: (value) => (value.trim() ? "" : "메시지를 입력해 주세요."),
  },
];

const renderFieldError = ({ input, error }, message) => {
  error.textContent = message;
  input.classList.toggle("invalid", Boolean(message));
  input.setAttribute("aria-invalid", String(Boolean(message)));
};

// 입력하는 동안 해당 필드의 에러를 실시간으로 다시 검증한다
formFields.forEach((field) => {
  field.input.addEventListener("input", () => {
    formSuccess.textContent = "";
    renderFieldError(field, field.validate(field.input.value));
  });
});

contactForm.addEventListener("submit", (event) => {
  event.preventDefault(); // 페이지 새로고침 없이 JS로 처리한다

  let firstInvalidField = null;

  formFields.forEach((field) => {
    const message = field.validate(field.input.value);
    renderFieldError(field, message);
    if (message && !firstInvalidField) {
      firstInvalidField = field;
    }
  });

  if (firstInvalidField) {
    formSuccess.textContent = "";
    firstInvalidField.input.focus();
    return;
  }

  const name = document.querySelector("#contact-name").value.trim();
  formSuccess.textContent = `감사합니다, ${name}님! 메시지가 잘 접수됐어요. (데모 폼이라 실제로 전송되지는 않아요.)`;
  contactForm.reset();
});

// ============================================================
// 초기화
// ============================================================
const init = () => {
  initTheme();
  renderMenu();
  handleScroll();
  initRevealAnimations();
  initTyping();
  loadProjects();

  const footerYear = document.querySelector("#footer-year");
  footerYear.textContent = String(new Date().getFullYear());
};

init();
