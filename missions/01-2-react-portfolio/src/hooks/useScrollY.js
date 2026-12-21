import { useEffect, useState } from 'react';

// 현재 세로 스크롤 위치(px)를 상태로 돌려주는 훅.
// 헤더 배경 변경(60px), 맨 위로 버튼(300px) 등에 쓴다.
export function useScrollY() {
  const [scrollY, setScrollY] = useState(() => window.scrollY);

  useEffect(() => {
    const handleScroll = () => setScrollY(window.scrollY);
    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll();
    // cleanup: 이벤트 리스너 해제
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return scrollY;
}
