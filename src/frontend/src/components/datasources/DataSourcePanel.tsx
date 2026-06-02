import React, { useEffect, useMemo, useState } from 'react';
import { datasourceApi } from '../../api/datasourceApi';
import { ContextItem } from '../../types';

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
  const [gdriveConnected, setGdriveConnected] = useState(false);
  const [contextItems, setContextItems] = useState<ContextItem[]>([]);
  const [loadingContext, setLoadingContext] = useState(false);
  const [loadingDrive, setLoadingDrive] = useState(false);
  const [sessionToken, setSessionToken] = useState<string | null>(null);

  const projectLabel = useMemo(() => (projectId ? 'Proyecto activo' : 'Sin proyecto seleccionado'), [projectId]);

  const requireProject = () => {
    if (!projectId) {
      setStatus('Selecciona un proyecto primero');
      return false;
    }
    return true;
  };

  // Escuchar si Google Drive se conectó exitosamente (redirecto desde callback)
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('gdrive') === 'connected') {
      setGdriveConnected(true);
      setStatus('✓ Google Drive conectado exitosamente');
      // Limpiar el query param de la URL
      window.history.replaceState({}, '', window.location.pathname);
    }
  }, []);

  // Obtener session token del sessionStorage
  useEffect(() => {
    const token = sessionStorage.getItem('sessionToken');
    setSessionToken(token);
  }, []);

  // Cargar contexto y estado de Google Drive
  useEffect(() => {
    const load = async () => {
      if (!projectId) {
        setContextItems([]);
        setGdriveConnected(false);
        return;
      }

      setLoadingContext(true);
      try {
        // Cargar contexto
        const contextResponse = await datasourceApi.listContext(projectId);
        setContextItems(contextResponse.items ?? []);
        
        // Verificar estado real de Google Drive desde el backend
        const statusResponse = await fetch(`/api/auth/google/status/${projectId}`);
        if (statusResponse.ok) {
          const statusData = await statusResponse.json();
          setGdriveConnected(statusData.connected ?? false);
        }
      } catch (error) {
        console.error('Error al cargar estado de Google Drive:', error);
        setGdriveConnected(false);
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

  const handleConnectGoogle = async () => {
    if (!requireProject() || !sessionToken) {
      setStatus('Error: No se encontró sesión válida');
      return;
    }

    try {
      // Hacer POST a /api/auth/google/start para obtener la URL de autorización
      const response = await fetch(`/api/auth/google/start?project_id=${projectId}`, {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${sessionToken}`,
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error('Error al iniciar flujo de OAuth2');
      }

      const data = await response.json();
      const authUrl = data.auth_url;

      // Abrir URL de Google en popup
      const popup = window.open(authUrl, 'google_auth', 'width=500,height=600');

      if (!popup) {
        setStatus('El navegador bloqueó el popup. Activa los popups.');
        return;
      }

      // Escuchar cuando el popup se cierre
      const interval = setInterval(() => {
        if (popup.closed) {
          clearInterval(interval);
          setStatus('Ventana de autorización cerrada. Verifica si se conectó.');
        }
      }, 500);

    } catch (error: any) {
      setStatus(error?.message || 'Error al conectar con Google');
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
        subtitle={gdriveConnected ? '✓ Conectado exitosamente' : 'Autoriza acceso a tu Google Drive para importar documentos automáticamente.'}
        action={
          !gdriveConnected && (
            <button 
              className="rounded-full border border-white/10 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-white/5" 
              onClick={handleConnectGoogle}
              type="button"
            >
              Conectar
            </button>
          )
        }
      >
        <div className="flex gap-2">
          <button
            className="flex-1 rounded-2xl bg-white px-4 py-3 text-sm font-semibold text-slate-950 transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            onClick={handleImportDrive}
            disabled={!projectId || loadingDrive || !gdriveConnected}
            title={!gdriveConnected ? 'Conecta Google Drive primero' : ''}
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
    </div>
  );
};
