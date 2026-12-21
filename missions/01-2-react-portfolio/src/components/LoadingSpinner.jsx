import styles from './LoadingSpinner.module.css';

export default function LoadingSpinner({ message = '불러오는 중이에요…' }) {
  return (
    <div className={styles.wrap} role="status" aria-live="polite">
      <span className={styles.spinner} aria-hidden="true" />
      <p className={styles.message}>{message}</p>
    </div>
  );
}
