import { useEffect } from 'react';
import { useLocation } from 'react-router-dom';

// 라우트가 바뀔 때마다 스크롤을 맨 위로 되돌린다(SPA 기본 동작 보완).
export default function ScrollToTop() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [pathname]);

  return null;
}
