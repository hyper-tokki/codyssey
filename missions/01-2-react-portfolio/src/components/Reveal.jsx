import { useEffect, useRef, useState } from 'react';
import styles from './Reveal.module.css';

// IntersectionObserver로 화면에 들어올 때 스르륵 나타나는 래퍼 컴포넌트.
export default function Reveal({ children, as: Tag = 'div', className = '' }) {
  const ref = useRef(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const element = ref.current;
    if (!element) return undefined;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setVisible(true);
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.2 },
    );
    observer.observe(element);

    // cleanup: 옵저버 해제
    return () => observer.disconnect();
  }, []);

  const classes = [styles.reveal, visible ? styles.visible : '', className]
    .filter(Boolean)
    .join(' ');

  return (
    <Tag ref={ref} className={classes}>
      {children}
    </Tag>
  );
}
