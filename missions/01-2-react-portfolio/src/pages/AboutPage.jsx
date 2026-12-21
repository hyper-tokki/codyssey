import { Link } from 'react-router-dom';
import About from '../components/About.jsx';
import Reveal from '../components/Reveal.jsx';
import Skills from '../components/Skills.jsx';
import { aboutCards, profile, skills, timeline } from '../data/profile.js';
import styles from './Pages.module.css';

export default function AboutPage() {
  return (
    <>
      <section className="section">
        <div className="container">
          <h1 className="sectionTitle">소개</h1>
          <p className="sectionLead">
            {profile.tagline} · {profile.course}에서 배우고 있는 {profile.name}
            입니다.
          </p>
          <About cards={aboutCards} />
        </div>
      </section>

      <section className="section">
        <div className="container">
          <h2 className="sectionTitle">미션 여정</h2>
          <p className="sectionLead">하나씩 수행해서 저장소에 쌓아 가는 중이에요.</p>
          <div className={styles.timeline}>
            {timeline.map((item) => (
              <Reveal key={item.id} as="article" className={styles.timelineItem}>
                <p className={styles.period}>{item.period}</p>
                <h3>{item.title}</h3>
                <p className={styles.timelineBody}>{item.body}</p>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="container">
          <h2 className="sectionTitle">기술</h2>
          <p className="sectionLead">숙련도는 학습 단계 기준이에요.</p>
          <Skills skills={skills} />
          <p style={{ marginTop: '1.6rem' }}>
            <Link to="/projects" className="btn">
              프로젝트 보러 가기
            </Link>
          </p>
        </div>
      </section>
    </>
  );
}
