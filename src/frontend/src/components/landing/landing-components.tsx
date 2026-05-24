import React, { useState } from 'react';
import { authApi } from '../../api/authApi';
import { contactApi } from '../../api/contactApi';

export const KeyInputForm: React.FC<{ onSuccess: (token: string) => void }> = ({ onSuccess }) => {
  const [key, setKey] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const result = await authApi.validateKey(key);
      if (result.valid && result.session_token) {
        sessionStorage.setItem('sessionToken', result.session_token);
        onSuccess(result.session_token);
      } else {
        setError(result.message || 'Clave inválida');
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Error al validar la clave');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 rounded-2xl bg-white/10 p-6 backdrop-blur">
      <input
        type="password"
        className="w-full rounded-xl border border-white/20 bg-slate-900/60 px-4 py-3 text-white outline-none"
        value={key}
        onChange={(e) => setKey(e.target.value)}
        placeholder="Introduce tu clave"
      />
      {error && <p className="text-sm text-red-300">{error}</p>}
      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-xl bg-indigo-500 px-4 py-3 font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
      >
        {loading ? 'Validando...' : 'Acceder'}
      </button>
    </form>
  );
};

export const ContactFormModal: React.FC<{ open: boolean; onClose: () => void }> = ({ open, onClose }) => {
  const [form, setForm] = useState({ full_name: '', phone_number: '', email: '', address: '' });
  const [message, setMessage] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const response = await contactApi.register(form);
      setMessage(response.message);
      setTimeout(onClose, 3000);
    } catch (err: any) {
      setMessage(err?.response?.data?.detail || 'Error al enviar contacto');
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-[28px] border border-white/10 bg-slate-950 p-6 text-white shadow-2xl shadow-black/40">
        <h3 className="mb-4 text-xl font-bold">Contacto</h3>
        <form onSubmit={handleSubmit} className="space-y-3">
          {(['full_name', 'phone_number', 'email', 'address'] as const).map((field) => (
            <input
              key={field}
              className="w-full rounded-2xl border border-white/10 bg-slate-900/70 px-4 py-3 outline-none transition placeholder:text-slate-500 focus:border-indigo-400/70 focus:ring-2 focus:ring-indigo-500/20"
              value={form[field]}
              onChange={(e) => setForm((prev) => ({ ...prev, [field]: e.target.value }))}
              placeholder={field}
            />
          ))}
          {message && <p className="text-sm text-emerald-300">{message}</p>}
          <div className="flex gap-3 pt-2">
            <button type="button" onClick={onClose} className="rounded-2xl border border-white/10 px-4 py-2.5 text-sm text-slate-200 transition hover:bg-white/5">Cerrar</button>
            <button type="submit" className="rounded-2xl bg-indigo-500 px-4 py-2.5 font-semibold text-white transition hover:bg-indigo-400">Enviar</button>
          </div>
        </form>
      </div>
    </div>
  );
};

export const FeedbackMessage: React.FC<{ success: boolean; message: string }> = ({ success, message }) => (
  <div className={`rounded-xl px-4 py-3 text-sm ${success ? 'bg-emerald-500/20 text-emerald-200' : 'bg-red-500/20 text-red-200'}`}>
    {message}
  </div>
);
