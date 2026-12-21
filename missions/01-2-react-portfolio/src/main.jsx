import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App.jsx';
import { ThemeProvider } from './context/ThemeContext.jsx';
import './styles/global.css';

// GitHub Pages 하위 경로(/codyssey/missions/01-2-react-portfolio/dist/)에서
// 서빙되므로 basename을 그 경로로 맞춘다. vite.config.js의 base와 짝을 이룬다.
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter basename="/codyssey/missions/01-2-react-portfolio/dist">
      <ThemeProvider>
        <App />
      </ThemeProvider>
    </BrowserRouter>
  </StrictMode>,
);
