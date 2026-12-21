import { useEffect, useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { profile } from '../data/profile.js';
import { useScrollY } from '../hooks/useScrollY.js';
import ThemeToggle from './ThemeToggle.jsx';
import styles from './Header.module.css';

const NAV_ITEMS = [
  { to: '/', label: '홈', end: true },
  { to: '/projects', label: '프로젝트' },
  { to: '/about', label: '소개' },
  { to: '/contact', label: '연락' },
];

export default function Header() {
  const [menuOpen, setMenuOpen] = useState(false);
  const scrollY = useScrollY();
  const location = useLocation();

  // 페이지가 바뀌면 모바일 메뉴를 닫는다.
  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  const headerClass = scrollY > 60 ? `${styles.header} ${styles.scrolled}` : styles.header;

  return (
    <header className={headerClass}>
      <div className={`container ${styles.inner}`}>
        <Link to="/" className={styles.logo}>
          🐰 {profile.name}
        </Link>

        <button
          type="button"
          className={styles.hamburger}
          onClick={() => setMenuOpen((open) => !open)}
          aria-expanded={menuOpen}
          aria-label={menuOpen ? '메뉴 닫기' : '메뉴 열기'}
        >
          <span className={menuOpen ? `${styles.bar} ${styles.barTop}` : styles.bar} />
          <span className={menuOpen ? `${styles.bar} ${styles.barMid}` : styles.bar} />
          <span className={menuOpen ? `${styles.bar} ${styles.barBottom}` : styles.bar} />
        </button>

        <nav
          className={menuOpen ? `${styles.nav} ${styles.navOpen}` : styles.nav}
          aria-label="주요 메뉴"
        >
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                isActive ? `${styles.link} ${styles.active}` : styles.link
              }
            >
              {item.label}
            </NavLink>
          ))}
          <ThemeToggle />
        </nav>
      </div>
    </header>
  );
}
