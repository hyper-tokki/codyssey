import { Link, useNavigate, useParams } from 'react-router-dom';
import LoadingSpinner from '../components/LoadingSpinner.jsx';
import { profile } from '../data/profile.js';
import { useGitHubRepos } from '../hooks/useGitHubRepos.js';
import styles from './Pages.module.css';

function formatDate(iso) {
  if (!iso) return '-';
  return new Intl.DateTimeFormat('ko-KR', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).format(new Date(iso));
}

// 보너스 라우트: /projects/:id — useParams로 id를 읽어 해당 저장소를 찾는다.
export default function ProjectDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data, loading, error, refetch } = useGitHubRepos(profile.githubUsername);
  const repo = data.find((item) => String(item.id) === id);

  if (loading) {
    return (
      <section className="section">
        <div className="container">
          <LoadingSpinner message="프로젝트 정보를 불러오는 중이에요…" />
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="section">
        <div className="container">
          <h1 className="sectionTitle">프로젝트를 불러오지 못했어요</h1>
          <p className="sectionLead">{error}</p>
          <div className={styles.actions}>
            <button type="button" className="btn" onClick={refetch}>
              다시 시도
            </button>
            <Link to="/projects" className="btn btnGhost">
              목록으로 돌아가기
            </Link>
          </div>
        </div>
      </section>
    );
  }

  if (!repo) {
    return (
      <section className="section">
        <div className="container">
          <h1 className="sectionTitle">저장소를 찾을 수 없어요</h1>
          <p className="sectionLead">
            id가 {id}인 공개 저장소가 목록에 없어요. 주소가 바뀌었을 수 있습니다.
          </p>
          <Link to="/projects" className="btn">
            프로젝트 목록으로
          </Link>
        </div>
      </section>
    );
  }

  return (
    <section className="section">
      <div className="container">
        <p>
          <Link to="/projects">← 프로젝트 목록</Link>
        </p>
        <article className={styles.detailCard}>
          <h1 className="sectionTitle">{repo.name}</h1>
          <p className="sectionLead">
            {repo.description || '설명이 아직 없는 저장소예요.'}
          </p>

          <ul className={styles.detailMeta}>
            <li>
              <strong>주 언어</strong>
              <span>{repo.language || '표시 없음'}</span>
            </li>
            <li>
              <strong>별 / 포크</strong>
              <span>
                ⭐ {repo.stargazers_count ?? 0} · 🍴 {repo.forks_count ?? 0}
              </span>
            </li>
            <li>
              <strong>만든 날</strong>
              <span>{formatDate(repo.created_at)}</span>
            </li>
            <li>
              <strong>최근 업데이트</strong>
              <span>{formatDate(repo.updated_at)}</span>
            </li>
            <li>
              <strong>기본 브랜치</strong>
              <span>{repo.default_branch || '-'}</span>
            </li>
            {repo.homepage && (
              <li>
                <strong>홈페이지</strong>
                <a href={repo.homepage} target="_blank" rel="noopener noreferrer">
                  {repo.homepage}
                </a>
              </li>
            )}
            {repo.topics?.length > 0 && (
              <li>
                <strong>토픽</strong>
                <span className={styles.topics}>
                  {repo.topics.map((topic) => (
                    <span key={topic} className={styles.topic}>
                      {topic}
                    </span>
                  ))}
                </span>
              </li>
            )}
          </ul>

          <div className={styles.actions}>
            <a
              href={repo.html_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn"
            >
              GitHub에서 열기
            </a>
            {/* useNavigate로 이전 페이지로 돌아가기 */}
            <button
              type="button"
              className="btn btnGhost"
              onClick={() => navigate(-1)}
            >
              뒤로 가기
            </button>
          </div>
        </article>
      </div>
    </section>
  );
}
