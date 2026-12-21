import Reveal from './Reveal.jsx';
import styles from './About.module.css';

// 소개 카드 목록. 데이터는 props(cards)로 받아 key에 고유 id를 쓴다.
export default function About({ cards }) {
  return (
    <div className={styles.grid}>
      {cards.map((card) => (
        <Reveal key={card.id} as="article" className={styles.card}>
          <p className={styles.icon} aria-hidden="true">
            {card.icon}
          </p>
          <h3>{card.title}</h3>
          <p className={styles.body}>{card.body}</p>
        </Reveal>
      ))}
    </div>
  );
}
