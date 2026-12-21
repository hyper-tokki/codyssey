import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import styles from './Hero.module.css';

// 타이핑 효과: 글자 수와 문구 인덱스를 상태로 관리하고,
// useEffect 타이머로 한 글자씩 늘렸다 줄인다. cleanup에서 타이머 해제.
function useTyping(phrases) {
  const [phraseIndex, setPhraseIndex] = useState(0);
  const [charCount, setCharCount] = useState(0);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    const current = phrases[phraseIndex % phrases.length];
    let delay = deleting ? 35 : 80;
    if (!deleting && charCount === current.length) delay = 1600;
    if (deleting && charCount === 0) delay = 350;

    const timer = setTimeout(() => {
      if (!deleting && charCount === current.length) {
        setDeleting(true);
      } else if (deleting && charCount === 0) {
        setDeleting(false);
        setPhraseIndex((index) => (index + 1) % phrases.length);
      } else {
        setCharCount((count) => count + (deleting ? -1 : 1));
      }
    }, delay);

    return () => clearTimeout(timer);
  }, [phrases, phraseIndex, charCount, deleting]);

  return phrases[phraseIndex % phrases.length].slice(0, charCount);
}

export default function Hero({ profile, phrases }) {
  const typed = useTyping(phrases);
  const navigate = useNavigate();

  return (
    <section className={styles.hero}>
      <div className={`container ${styles.inner}`}>
        <div className={styles.text}>
          <p className={styles.badge}>
            {profile.tagline} · {profile.course}
          </p>
          <h1 className={styles.title}>
            안녕하세요, <span className={styles.name}>{profile.name}</span>입니다.
          </h1>
          <p className={styles.typing} aria-live="polite">
            {typed}
            <span className={styles.cursor} aria-hidden="true" />
          </p>
          <p className={styles.lead}>
            미션 1-1의 포트폴리오를 React SPA로 다시 만들었어요. 버튼을 누르면
            새로고침 없이 화면이 스르륵 바뀌는 요즘 웹사이트입니다.
          </p>
          <div className={styles.actions}>
            <Link to="/projects" className="btn">
              프로젝트 보기
            </Link>
            {/* useNavigate: 코드로 페이지 이동하기 */}
            <button
              type="button"
              className="btn btnGhost"
              onClick={() => navigate('/contact')}
            >
              연락하기
            </button>
          </div>
        </div>
        <div className={styles.art} aria-hidden="true">
          <span className={styles.rabbit}>🐰</span>
          <span className={`${styles.chip} ${styles.chipReact}`}>⚛️ React</span>
          <span className={`${styles.chip} ${styles.chipRouter}`}>🧭 Router</span>
          <span className={`${styles.chip} ${styles.chipHooks}`}>🪝 Hooks</span>
        </div>
      </div>
    </section>
  );
}
