import { Link } from 'react-router-dom';
import About from '../components/About.jsx';
import Hero from '../components/Hero.jsx';
import ProjectList from '../components/ProjectList.jsx';
import Skills from '../components/Skills.jsx';
import { aboutCards, profile, skills, typingPhrases } from '../data/profile.js';
import { useGitHubRepos } from '../hooks/useGitHubRepos.js';

export default function Home() {
  const { data, loading, error, refetch } = useGitHubRepos(profile.githubUsername);
  const featured = data.slice(0, 3);

  return (
    <>
      <Hero profile={profile} phrases={typingPhrases} />

      <section className="section">
        <div className="container">
          <h2 className="sectionTitle">소개</h2>
          <p className="sectionLead">지금 배우고 있는 것과, 앞으로 만들어 가고 싶은 것</p>
          <About cards={aboutCards} />
        </div>
      </section>

      <section className="section">
        <div className="container">
          <h2 className="sectionTitle">기술</h2>
          <p className="sectionLead">
            현재 학습 중이거나 사용해 본 기술들 (숙련도는 학습 단계 기준이에요)
          </p>
          <Skills skills={skills} />
        </div>
      </section>

      <section className="section">
        <div className="container">
          <h2 className="sectionTitle">최근 프로젝트</h2>
          <p className="sectionLead">
            GitHub API로{' '}
            <a href={profile.githubUrl} target="_blank" rel="noopener noreferrer">
              @{profile.githubUsername}
            </a>
            의 저장소를 불러와 보여 줍니다.
          </p>
          <ProjectList
            repos={featured}
            loading={loading}
            error={error}
            onRetry={refetch}
          />
          <p style={{ marginTop: '1.6rem' }}>
            <Link to="/projects" className="btn btnGhost">
              모든 프로젝트 보기 →
            </Link>
          </p>
        </div>
      </section>
    </>
  );
}
