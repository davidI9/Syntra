import React, { useContext, useState } from 'react';
import { KeyInputForm, ContactFormModal } from '../components/landing/landing-components';
import { AppContext } from '../context/AppContext';

export const LandingView: React.FC<{ onEnterChat: () => void }> = ({ onEnterChat }) => {
  const [showContactModal, setShowContactModal] = useState(false);
  const { setSessionToken } = useContext(AppContext);

  return (
    <div className="min-h-screen bg-[#050816] text-white">
      <div className="pointer-events-none fixed inset-0 bg-[radial-gradient(circle_at_top,_rgba(99,102,241,0.18),_transparent_35%),radial-gradient(circle_at_bottom_right,_rgba(14,165,233,0.14),_transparent_30%)]" />
      <div className="relative mx-auto flex min-h-screen max-w-6xl flex-col items-center justify-center px-6 py-12">
        <div className="mb-10 text-center">
          <p className="mb-4 inline-flex rounded-full border border-white/10 bg-white/5 px-4 py-1 text-xs uppercase tracking-[0.3em] text-slate-300">Minimal workspace</p>
          <h1 className="text-4xl font-black tracking-tight md:text-6xl">Chatbot IA para digitalización</h1>
          <p className="mt-4 max-w-2xl text-slate-300">Accede con tu clave, conecta tus automatizaciones y empieza a construir contextos, proyectos y planes de implementación.</p>
        </div>

        <div className="grid w-full gap-6 md:grid-cols-2">
          <div className="rounded-[28px] border border-white/10 bg-white/[0.05] p-6 shadow-2xl shadow-indigo-950/20 backdrop-blur">
            <h2 className="mb-4 text-xl font-semibold">Acceso</h2>
            <KeyInputForm
              onSuccess={(token) => {
                setSessionToken(token);
                sessionStorage.setItem('sessionToken', token);
                onEnterChat();
              }}
            />
          </div>

          <div className="rounded-[28px] border border-white/10 bg-white/[0.05] p-6 shadow-2xl shadow-indigo-950/20 backdrop-blur">
            <h2 className="mb-4 text-xl font-semibold">Contacto</h2>
            <p className="text-slate-300">Si quieres que te ayudemos a integrar tu negocio, déjanos tus datos.</p>
            <button className="mt-6 rounded-2xl bg-indigo-500 px-5 py-3 font-semibold text-white transition hover:bg-indigo-400" onClick={() => setShowContactModal(true)}>
              Abrir formulario
            </button>
          </div>
        </div>
      </div>

      <ContactFormModal open={showContactModal} onClose={() => setShowContactModal(false)} />
    </div>
  );
};
