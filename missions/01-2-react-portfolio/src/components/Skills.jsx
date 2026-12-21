import Reveal from './Reveal.jsx';
import styles from './Skills.module.css';

// 기술 카드 + 숙련도 막대. 막대 너비는 props의 percent로 정한다.
export default function Skills({ skills }) {
  return (
    <div className={styles.grid}>
      {skills.map((skill) => (
        <Reveal key={skill.id} as="article" className={styles.card}>
          <div className={styles.head}>
            <h3 className={styles.name}>{skill.name}</h3>
            <span className={styles.level}>{skill.level}</span>
          </div>
          <div
            className={styles.bar}
            role="progressbar"
            aria-valuenow={skill.percent}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label={`${skill.name} 숙련도`}
          >
            <span className={styles.fill} style={{ width: `${skill.percent}%` }} />
          </div>
          <p className={styles.body}>{skill.description}</p>
        </Reveal>
      ))}
    </div>
  );
}
