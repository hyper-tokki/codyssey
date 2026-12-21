import { Link } from 'react-router-dom';
import { profile } from '../data/profile.js';
import styles from './Footer.module.css';

export default function Footer() {
  const year = new Date().getFullYear();

  return (
    <footer className={styles.footer}>
      <div className={`container ${styles.inner}`}>
        <p className={styles.brand}>🐰 {profile.name}</p>
        <p className={styles.tagline}>
          {profile.tagline} · {profile.course}
        </p>
        <nav className={styles.links} aria-label="푸터 메뉴">
          <Link to="/projects">프로젝트</Link>
          <Link to="/about">소개</Link>
          <Link to="/contact">연락</Link>
          <a href={profile.githubUrl} target="_blank" rel="noopener noreferrer">
            GitHub
          </a>
          <a href={profile.repoUrl} target="_blank" rel="noopener noreferrer">
            저장소 보기
          </a>
        </nav>
        <p className={styles.copy}>
          © {year} {profile.name}. React + Vite로 만든 코디세이 미션 1-2 결과물입니다.
        </p>
      </div>
    </footer>
  );
}
