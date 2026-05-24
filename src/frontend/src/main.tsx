import React, { useState } from 'react';
import ReactDOM from 'react-dom/client';
import { AppContextProvider } from './context/AppContext';
import { LandingView } from './views/LandingView';
import { ChatView } from './views/ChatView';
import './globals.css';

const App: React.FC = () => {
  const [authenticated, setAuthenticated] = useState(Boolean(sessionStorage.getItem('sessionToken')));

  return authenticated ? <ChatView /> : <LandingView onEnterChat={() => setAuthenticated(true)} />;
};

ReactDOM.createRoot(document.getElementById('root') as HTMLElement).render(
  <React.StrictMode>
    <AppContextProvider>
      <App />
    </AppContextProvider>
  </React.StrictMode>,
);
