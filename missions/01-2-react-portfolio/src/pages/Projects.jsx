import { useMemo, useState } from 'react';
import ProjectList from '../components/ProjectList.jsx';
import { profile } from '../data/profile.js';
import { useGitHubRepos } from '../hooks/useGitHubRepos.js';
import styles from './Pages.module.css';

const ALL = '전체';
const SORT_OPTIONS = [
  { value: 'updated', label: '최근 업데이트순' },
  { value: 'stars', label: '별 많은순' },
  { value: 'name', label: '이름순' },
];

export default function Projects() {
  const { data, loading, error, refetch } = useGitHubRepos(profile.githubUsername);
  const [language, setLanguage] = useState(ALL);
  const [sortBy, setSortBy] = useState('updated');

  // 언어 목록은 데이터에서 뽑아낸다(중복 제거).
  const languages = useMemo(() => {
    const found = new Set(data.map((repo) => repo.language).filter(Boolean));
    return [ALL, ...found];
  }, [data]);

  // 필터링 + 정렬. 원본 배열을 건드리지 않도록 복사본을 정렬한다(불변성).
  const visibleRepos = useMemo(() => {
    const filtered =
      language === ALL ? data : data.filter((repo) => repo.language === language);
    return [...filtered].sort((a, b) => {
      if (sortBy === 'stars') return b.stargazers_count - a.stargazers_count;
      if (sortBy === 'name') return a.name.localeCompare(b.name);
      return new Date(b.updated_at) - new Date(a.updated_at);
    });
  }, [data, language, sortBy]);

  return (
    <section className="section">
      <div className="container">
        <h1 className="sectionTitle">프로젝트</h1>
        <p className="sectionLead">
          GitHub API로 불러온 @{profile.githubUsername}의 공개 저장소예요. 언어
          필터와 정렬을 바꿔 보세요.
        </p>

        <div className={styles.toolbar}>
          {languages.map((lang) => (
            <button
              key={lang}
              type="button"
              className={
                language === lang
                  ? `${styles.filterButton} ${styles.filterActive}`
                  : styles.filterButton
              }
              onClick={() => setLanguage(lang)}
              aria-pressed={language === lang}
            >
              {lang}
            </button>
          ))}
          <label>
            <span className="sr-only">정렬 기준</span>
            <select
              className={styles.sortSelect}
              value={sortBy}
              onChange={(event) => setSortBy(event.target.value)}
            >
              {SORT_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        </div>

        {!loading && !error && (
          <p className={styles.count}>
            {language} · 총 {visibleRepos.length}개 저장소
          </p>
        )}

        <ProjectList
          repos={visibleRepos}
          loading={loading}
          error={error}
          onRetry={refetch}
          emptyMessage={
            language === ALL
              ? '아직 공개된 저장소가 없어요.'
              : `${language} 언어로 된 저장소가 아직 없어요.`
          }
        />
      </div>
    </section>
  );
}
