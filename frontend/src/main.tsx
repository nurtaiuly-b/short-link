import { createRoot } from 'react-dom/client';
import App from './App.tsx';
import './index.css';

// "!" tells TS the element definitely exists (it's in index.html)
createRoot(document.getElementById('root')!).render(<App />);
