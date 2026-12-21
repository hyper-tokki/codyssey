import { memo } from 'react';
import { Link } from 'react-router-dom';
import styles from './ProjectCard.module.css';

function formatDate(iso) {
  if (!iso) return '-';
  return new Intl.DateTimeFormat('ko-KR', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  }).format(new Date(iso));
}

// React.memo: props(repo)가 그대로면 목록이 다시 렌더링돼도 카드는 건너뛴다.
const ProjectCard = memo(function ProjectCard({ repo }) {
  return (
    <article className={styles.card}>
      <div className={styles.head}>
        <h3 className={styles.name}>{repo.name}</h3>
        {repo.language && <span className={styles.language}>{repo.language}</span>}
      </div>
      <p className={styles.description}>
        {repo.description || '설명이 아직 없는 저장소예요.'}
      </p>
      <ul className={styles.meta}>
        <li>⭐ {repo.stargazers_count ?? 0}</li>
        <li>🍴 {repo.forks_count ?? 0}</li>
        <li>🕒 {formatDate(repo.updated_at)}</li>
      </ul>
      <div className={styles.actions}>
        {/* 내부 이동은 Link, 외부(GitHub)는 a 태그 */}
        <Link to={`/projects/${repo.id}`} className={styles.detailLink}>
          자세히 보기 →
        </Link>
        <a
          href={repo.html_url}
          target="_blank"
          rel="noopener noreferrer"
          className={styles.githubLink}
        >
          GitHub에서 열기
        </a>
      </div>
    </article>
  );
});

export default ProjectCard;
