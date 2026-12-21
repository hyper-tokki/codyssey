import { useTheme } from '../context/ThemeContext.jsx';
import styles from './ThemeToggle.module.css';

export default function ThemeToggle() {
  const { theme, toggleTheme } = useTheme();
  const isDark = theme === 'dark';

  return (
    <button
      type="button"
      className={styles.toggle}
      onClick={toggleTheme}
      aria-pressed={isDark}
      aria-label={isDark ? '라이트 모드로 전환' : '다크 모드로 전환'}
    >
      <span aria-hidden="true">{isDark ? '☀️' : '🌙'}</span>
      <span className={styles.label}>{isDark ? '라이트 모드' : '다크 모드'}</span>
    </button>
  );
}
