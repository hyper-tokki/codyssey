import ContactForm from '../components/ContactForm.jsx';
import { profile } from '../data/profile.js';
import styles from './Pages.module.css';

export default function ContactPage() {
  return (
    <section className="section">
      <div className="container">
        <h1 className="sectionTitle">연락</h1>
        <p className="sectionLead">
          궁금한 점이 있으면 폼을 채워 보세요. 데모 폼이라 실제로 전송되지는
          않아요.
        </p>

        <div className={styles.contactGrid}>
          <aside className={styles.infoCard}>
            <h2>찾아오는 길</h2>
            <ul className={styles.infoList}>
              <li>
                <strong>이름</strong> · {profile.name}
              </li>
              <li>
                <strong>과정</strong> · {profile.course}
              </li>
              <li>
                <strong>GitHub</strong> ·{' '}
                <a href={profile.githubUrl} target="_blank" rel="noopener noreferrer">
                  github.com/{profile.githubUsername}
                </a>
              </li>
              <li>
                <strong>저장소</strong> ·{' '}
                <a href={profile.repoUrl} target="_blank" rel="noopener noreferrer">
                  hyper-tokki/codyssey
                </a>
              </li>
              <li>
                <strong>이메일</strong> · 공개 이메일은 두지 않았어요
              </li>
            </ul>
          </aside>

          <ContactForm />
        </div>
      </div>
    </section>
  );
}
