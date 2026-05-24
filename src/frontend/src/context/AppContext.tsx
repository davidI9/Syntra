import React, { createContext, useState, ReactNode } from 'react';
import { AppContextType } from '../types';

export const AppContext = createContext<AppContextType>({
  sessionToken: null,
  activeProjectId: null,
  setSessionToken: () => {},
  setActiveProjectId: () => {},
});

export const AppContextProvider: React.FC<{ children: ReactNode }> = ({
  children,
}) => {
  const [sessionToken, setSessionToken] = useState<string | null>(
    sessionStorage.getItem('sessionToken')
  );
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);

  return (
    <AppContext.Provider
      value={{
        sessionToken,
        activeProjectId,
        setSessionToken,
        setActiveProjectId,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};
