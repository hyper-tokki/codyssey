import LoadingSpinner from './LoadingSpinner.jsx';
import ProjectCard from './ProjectCard.jsx';
import Reveal from './Reveal.jsx';
import styles from './ProjectList.module.css';

// 로딩 / 에러(+재시도) / 빈 데이터 / 성공 네 가지 상태를 한곳에서 렌더링한다.
export default function ProjectList({
  repos,
  loading,
  error,
  onRetry,
  emptyMessage = '아직 공개된 저장소가 없어요.',
}) {
  if (loading) {
    return <LoadingSpinner message="GitHub에서 프로젝트를 불러오는 중이에요…" />;
  }

  if (error) {
    return (
      <div className={styles.stateBox} role="alert">
        <p className={styles.stateIcon} aria-hidden="true">
          😢
        </p>
        <p className={styles.stateText}>{error}</p>
        <button type="button" className="btn" onClick={onRetry}>
          다시 시도
        </button>
      </div>
    );
  }

  if (repos.length === 0) {
    return (
      <div className={styles.stateBox}>
        <p className={styles.stateIcon} aria-hidden="true">
          🗂️
        </p>
        <p className={styles.stateText}>{emptyMessage}</p>
      </div>
    );
  }

  return (
    <div className={styles.grid}>
      {repos.map((repo) => (
        <Reveal key={repo.id}>
          <ProjectCard repo={repo} />
        </Reveal>
      ))}
    </div>
  );
}
