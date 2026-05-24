import React, { useContext } from 'react';
import { AppContext } from '../context/AppContext';
import { ChatPanel } from '../components/chat/ChatPanel';
import { ProjectPanel } from '../components/projects/ProjectPanel';
import { DataSourcePanel } from '../components/datasources/DataSourcePanel';

export const ChatView: React.FC = () => {
  const { sessionToken, activeProjectId, setActiveProjectId } = useContext(AppContext);

  return (
    <div className="min-h-screen bg-[#050816] p-4 text-white">
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_top,_rgba(99,102,241,0.16),_transparent_35%),radial-gradient(circle_at_bottom_left,_rgba(14,165,233,0.12),_transparent_30%)]" />
      <div className="relative grid min-h-[calc(100vh-2rem)] grid-cols-1 gap-4 lg:grid-cols-[18rem_minmax(0,1fr)_20rem]">
        <ProjectPanel sessionToken={sessionToken} activeProjectId={activeProjectId} onSelectProject={setActiveProjectId} />
        <ChatPanel activeProjectId={activeProjectId} />
        <DataSourcePanel projectId={activeProjectId} />
      </div>
    </div>
  );
};
