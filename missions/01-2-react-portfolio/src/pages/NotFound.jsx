import { Link } from 'react-router-dom';
import styles from './Pages.module.css';

// 라우트 * 에 걸리는 404 페이지.
export default function NotFound() {
  return (
    <section className={styles.notFound}>
      <div className="container">
        <p className={styles.notFoundCode}>404</p>
        <h1>페이지를 찾을 수 없어요</h1>
        <p className={styles.notFoundText}>
          토끼가 길을 잃었나 봐요. 주소가 올바른지 확인해 주세요.
        </p>
        <Link to="/" className="btn">
          홈으로 돌아가기
        </Link>
      </div>
    </section>
  );
}
