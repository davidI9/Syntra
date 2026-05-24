import React, { useEffect, useMemo, useState } from 'react';
import { datasourceApi } from '../../api/datasourceApi';
import { ContextItem, GdriveCredentialsState } from '../../types';

const ModalShell: React.FC<{ open: boolean; onClose: () => void; title: string; children: React.ReactNode }> = ({ open, onClose, title, children }) => {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-[28px] border border-white/10 bg-slate-950/95 p-6 text-white shadow-2xl shadow-black/40">
        <div className="mb-5 flex items-center justify-between gap-4">
          <h3 className="text-lg font-semibold">{title}</h3>
          <button className="rounded-full border border-white/10 px-3 py-1 text-sm text-slate-300 transition hover:bg-white/5" onClick={onClose} type="button">
            Cerrar
          </button>
        </div>
        {children}
      </div>
    </div>
  );
};

const SectionCard: React.FC<{ title: string; subtitle?: string; children: React.ReactNode; action?: React.ReactNode }> = ({ title, subtitle, children, action }) => (
  <section className="rounded-[24px] border border-white/10 bg-white/[0.04] p-4 shadow-[0_20px_80px_rgba(0,0,0,0.18)] backdrop-blur">
    <div className="mb-4 flex items-start justify-between gap-3">
      <div>
        <h4 className="text-sm font-semibold uppercase tracking-[0.18em] text-slate-200/90">{title}</h4>
        {subtitle && <p className="mt-1 text-sm text-slate-400">{subtitle}</p>}
      </div>
      {action}
    </div>
    {children}
  </section>
);

export const DataSourcePanel: React.FC<{ projectId: string | null }> = ({ projectId }) => {
  const [mapsUrl, setMapsUrl] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [gdriveOpen, setGdriveOpen] = useState(false);
  const [gdriveConnected, setGdriveConnected] = useState<GdriveCredentialsState>({ connected: false, client_id: null });
  const [gdriveForm, setGdriveForm] = useState({ client_id: '', client_secret: '' });
  const [contextItems, setContextItems] = useState<ContextItem[]>([]);
  const [loadingContext, setLoadingContext] = useState(false);
  const [loadingDrive, setLoadingDrive] = useState(false);

  const projectLabel = useMemo(() => (projectId ? 'Proyecto activo' : 'Sin proyecto seleccionado'), [projectId]);

  const requireProject = () => {
    if (!projectId) {
      setStatus('Selecciona un proyecto primero');
      return false;
    }
    return true;
  };

  useEffect(() => {
    const load = async () => {
      if (!projectId) {
        setContextItems([]);
        setGdriveConnected({ connected: false, client_id: null });
        return;
      }

      setLoadingContext(true);
      try {
        const [credentials, contextResponse] = await Promise.allSettled([
          datasourceApi.getGdriveCredentials(),
          datasourceApi.listContext(projectId),
        ]);

        if (credentials.status === 'fulfilled') {
          const payload = credentials.value as GdriveCredentialsState;
          setGdriveConnected(payload);
          setGdriveForm({
            client_id: payload.client_id ?? '',
            client_secret: '',
          });
        }

        if (contextResponse.status === 'fulfilled') {
          setContextItems(contextResponse.value.items ?? []);
        }
      } finally {
        setLoadingContext(false);
      }
    };

    load();
  }, [projectId]);

  const refreshContext = async () => {
    if (!projectId) return;
    const response = await datasourceApi.listContext(projectId);
    setContextItems(response.items ?? []);
  };

  const handleSaveDrive = async () => {
    if (!requireProject()) return;
    if (!gdriveForm.client_id.trim() || !gdriveForm.client_secret.trim()) {
      setStatus('Completa client ID y client secret');
      return;
    }

    setLoadingDrive(true);
    try {
      await datasourceApi.saveGdriveCredentials(gdriveForm.client_id.trim(), gdriveForm.client_secret.trim());
      setGdriveConnected({ connected: true, client_id: gdriveForm.client_id.trim() });
      setStatus('Google Drive conectado y guardado');
      setGdriveOpen(false);
    } catch (error: any) {
      setStatus(error?.response?.data?.detail || 'No se pudieron guardar las credenciales');
    } finally {
      setLoadingDrive(false);
    }
  };

  const handleImportDrive = async () => {
    if (!requireProject()) return;
    setLoadingDrive(true);
    try {
      const res = await datasourceApi.importGdrive(projectId!);
      setStatus(res.message || 'Importación de Drive lanzada');
      await refreshContext();
    } catch (error: any) {
      setStatus(error?.response?.data?.detail || 'No se pudo iniciar la importación');
    } finally {
      setLoadingDrive(false);
    }
  };

  const handleDeleteContext = async (chunkId: string) => {
    if (!requireProject()) return;
    try {
      await datasourceApi.deleteContext(projectId!, chunkId);
      setContextItems((prev) => prev.filter((item) => item.chunk_id !== chunkId));
      setStatus('Contexto eliminado');
    } catch (error: any) {
      setStatus(error?.response?.data?.detail || 'No se pudo eliminar el contexto');
    }
  };

  return (
    <div className="flex h-full min-h-0 min-w-0 flex-col gap-4 rounded-[32px] border border-white/10 bg-slate-950/80 p-4 text-white shadow-[0_40px_120px_rgba(2,6,23,0.45)] backdrop-blur-xl lg:sticky lg:top-4 lg:max-h-[calc(100vh-2rem)] lg:overflow-y-auto">
      <div className="rounded-[24px] border border-white/10 bg-white/[0.04] p-4">
        <div className="flex items-center justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.24em] text-slate-400">Data sources</p>
            <h3 className="mt-1 text-lg font-semibold">{projectLabel}</h3>
          </div>
          <span className={`rounded-full px-3 py-1 text-xs font-medium ${projectId ? 'bg-emerald-500/15 text-emerald-200' : 'bg-white/5 text-slate-400'}`}>
            {projectId ? 'Activo' : 'Inactivo'}
          </span>
        </div>
      </div>

      <SectionCard
        title="Google Drive"
        subtitle={gdriveConnected.connected ? `Conectado${gdriveConnected.client_id ? ` · ${gdriveConnected.client_id}` : ''}` : 'Guarda credenciales una vez y luego importa archivos cuando quieras.'}
        action={
          <button className="rounded-full border border-white/10 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-white/5" onClick={() => setGdriveOpen(true)} type="button">
            Configurar
          </button>
        }
      >
        <div className="flex gap-2">
          <button
            className="flex-1 rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-slate-950 transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            onClick={handleImportDrive}
            disabled={!projectId || loadingDrive || !gdriveConnected.connected}
            type="button"
          >
            {loadingDrive ? 'Procesando…' : 'Importar archivos'}
          </button>
        </div>
      </SectionCard>

      <SectionCard title="Google Maps" subtitle="Pega la URL de reseñas y lanza la automatización de n8n.">
        <div className="space-y-3">
          <input
            className="w-full rounded-2xl border border-white/10 bg-slate-900/70 px-4 py-3 text-sm text-white outline-none transition placeholder:text-slate-500 focus:border-indigo-400/70 focus:ring-2 focus:ring-indigo-500/20"
            placeholder="URL de reseñas de Google Maps"
            value={mapsUrl}
            onChange={(e) => setMapsUrl(e.target.value)}
          />
          <button
            className="w-full rounded-2xl bg-indigo-500 px-4 py-3 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-50"
            onClick={async () => {
              if (!requireProject()) return;
              const res = await datasourceApi.addGmaps(projectId!, mapsUrl);
              setStatus(res.message);
              await refreshContext();
            }}
            disabled={!projectId}
            type="button"
          >
            Procesar reseñas
          </button>
        </div>
      </SectionCard>

      <SectionCard title="Documento" subtitle="Sube PDF, DOCX, TXT o MD al contexto del proyecto.">
        <div className="space-y-3">
          <input
            className="block w-full cursor-pointer rounded-2xl border border-white/10 bg-slate-900/70 px-4 py-3 text-sm text-slate-300 file:mr-4 file:rounded-xl file:border-0 file:bg-white file:px-4 file:py-2 file:text-sm file:font-semibold file:text-slate-950"
            type="file"
            accept=".pdf,.docx,.txt,.md"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
          <button
            className="w-full rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-slate-950 transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            onClick={async () => {
              if (!requireProject() || !file) return;
              const res = await datasourceApi.uploadDocument(projectId!, file);
              setStatus(res.message);
              await refreshContext();
            }}
            disabled={!projectId || !file}
            type="button"
          >
            Subir documento
          </button>
        </div>
      </SectionCard>

      <SectionCard title="Contexto IA" subtitle={loadingContext ? 'Cargando contexto…' : 'JSONs guardados en Mongo y visibles por proyecto.'}>
        <div className="max-h-[22rem] space-y-3 overflow-y-auto pr-1">
          {contextItems.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-white/10 px-4 py-6 text-sm text-slate-400">
              No hay contexto todavía.
            </div>
          ) : (
            contextItems.map((item) => (
              <article key={item.chunk_id} className="rounded-2xl border border-white/10 bg-slate-900/55 p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-white">{item.title}</p>
                    <p className="mt-1 text-xs uppercase tracking-[0.16em] text-slate-400">{item.source_type}</p>
                  </div>
                  <button className="rounded-full border border-rose-400/20 px-3 py-1 text-xs font-medium text-rose-200 transition hover:bg-rose-500/10" onClick={() => handleDeleteContext(item.chunk_id)} type="button">
                    Eliminar
                  </button>
                </div>
                <p className="mt-3 line-clamp-4 text-sm leading-6 text-slate-300">
                  {item.content}
                </p>
              </article>
            ))
          )}
        </div>
      </SectionCard>

      {status && <div className="rounded-2xl border border-white/10 bg-white/[0.05] px-4 py-3 text-sm text-slate-200">{status}</div>}

      <ModalShell open={gdriveOpen} onClose={() => setGdriveOpen(false)} title="Conectar Google Drive">
        <div className="space-y-3">
          <input
            className="w-full rounded-2xl border border-white/10 bg-slate-900/70 px-4 py-3 text-sm outline-none placeholder:text-slate-500 focus:border-indigo-400/70 focus:ring-2 focus:ring-indigo-500/20"
            placeholder="Client ID"
            value={gdriveForm.client_id}
            onChange={(e) => setGdriveForm((prev) => ({ ...prev, client_id: e.target.value }))}
          />
          <input
            className="w-full rounded-2xl border border-white/10 bg-slate-900/70 px-4 py-3 text-sm outline-none placeholder:text-slate-500 focus:border-indigo-400/70 focus:ring-2 focus:ring-indigo-500/20"
            placeholder="Client Secret"
            type="password"
            value={gdriveForm.client_secret}
            onChange={(e) => setGdriveForm((prev) => ({ ...prev, client_secret: e.target.value }))}
          />
          <p className="text-xs leading-5 text-slate-400">Se guardan tus credenciales y luego puedes pulsar <span className="text-slate-200">Importar archivos</span> cuando quieras sincronizar Drive.</p>
          <button
            className="w-full rounded-2xl bg-indigo-500 px-4 py-3 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-50"
            onClick={handleSaveDrive}
            disabled={loadingDrive}
            type="button"
          >
            {loadingDrive ? 'Guardando…' : 'Guardar credenciales'}
          </button>
        </div>
      </ModalShell>
    </div>
  );
};
