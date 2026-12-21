import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// GitHub Pages 하위 경로 배포:
// https://hyper-tokki.github.io/codyssey/missions/01-2-react-portfolio/dist/
// 빌드 산출물(dist)을 저장소에 커밋해 그대로 서빙하므로 base를 해당 경로로 고정한다.
export default defineConfig({
  plugins: [react()],
  base: '/codyssey/missions/01-2-react-portfolio/dist/',
});
