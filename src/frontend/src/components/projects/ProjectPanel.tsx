import React, { useEffect, useState } from 'react';
import { projectApi } from '../../api/projectApi';
import { Project } from '../../types';

export const ProjectPanel: React.FC<{
  sessionToken: string | null;
  activeProjectId: string | null;
  onSelectProject: (projectId: string) => void;
}> = ({ sessionToken, activeProjectId, onSelectProject }) => {
  const [projects, setProjects] = useState<Project[]>([]);
  const [newName, setNewName] = useState('');

  useEffect(() => {
    if (!sessionToken) {
      setProjects([]);
      return;
    }

    const load = async () => {
      try {
        const data = await projectApi.list();
        setProjects(data);
      } catch {
        setProjects([]);
      }
    };

    load();
  }, [sessionToken]);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    const created = await projectApi.create(newName.trim());
    setProjects((prev) => [...prev, created]);
    onSelectProject(created.project_id);
    setNewName('');
  };

  const handleDelete = async (projectId: string) => {
    await projectApi.delete(projectId);
    setProjects((prev) => prev.filter((project) => project.project_id !== projectId));
  };

  return (
    <div className="flex h-full min-h-0 min-w-0 flex-col rounded-[32px] border border-white/10 bg-white/[0.04] p-4 text-white shadow-[0_40px_120px_rgba(2,6,23,0.45)] backdrop-blur-xl lg:sticky lg:top-4">
      <div className="mb-4 flex gap-2">
        <input
          className="min-w-0 flex-1 rounded-2xl border border-white/10 bg-slate-900/70 px-3 py-2.5 outline-none transition placeholder:text-slate-500 focus:border-indigo-400/70 focus:ring-2 focus:ring-indigo-500/20"
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          placeholder="Nuevo proyecto"
        />
        <button className="shrink-0 rounded-2xl bg-indigo-500 px-4 py-2.5 font-semibold shadow-lg shadow-indigo-500/25 transition hover:bg-indigo-400" onClick={handleCreate} type="button">
          +
        </button>
      </div>
      <div className="min-h-0 space-y-2 overflow-y-auto pr-1">
        {projects.map((project) => (
          <div
            key={project.project_id}
            className={`flex items-center justify-between rounded-2xl border px-3 py-2.5 transition ${activeProjectId === project.project_id ? 'border-indigo-400 bg-indigo-500/30 ring-1 ring-indigo-400/50' : 'border-white/5 bg-slate-900/60 hover:bg-slate-900/80'}`}
          >
            <button className="min-w-0 flex-1 text-left" onClick={() => onSelectProject(project.project_id)} type="button">
              <div className={`truncate font-medium ${activeProjectId === project.project_id ? 'text-white' : ''}`}>{project.name}</div>
              <div className="text-xs text-slate-400">{project.message_count} mensajes</div>
            </button>
            <button className="shrink-0 text-red-300 transition hover:text-red-200" onClick={() => handleDelete(project.project_id)} type="button">
              ×
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
