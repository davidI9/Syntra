import React, { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { chatApi } from '../../api/chatApi';
import { Message } from '../../types';

export const MessageBubble: React.FC<{ message: Message }> = ({ message }) => (
  <div className={`max-w-[85%] rounded-2xl px-4 py-3 ${message.role === 'user' ? 'ml-auto bg-indigo-500 text-white' : 'mr-auto bg-slate-800 text-slate-100'}`}>
    <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
  </div>
);

export const MessageInput: React.FC<{ onSend: (message: string) => void; disabled?: boolean }> = ({ onSend, disabled }) => {
  const [value, setValue] = useState('');
  return (
    <form
      className="flex gap-3 border-t border-white/10 p-4"
      onSubmit={(e) => {
        e.preventDefault();
        if (value.trim()) {
          onSend(value.trim());
          setValue('');
        }
      }}
    >
      <input
        className="flex-1 rounded-xl border border-white/10 bg-slate-900 px-4 py-3 text-white"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder="Escribe tu mensaje..."
        disabled={disabled}
      />
      <button className="rounded-xl bg-indigo-500 px-5 py-3 font-semibold text-white disabled:opacity-50" disabled={disabled} type="submit">
        Enviar
      </button>
    </form>
  );
};

export const ChatPanel: React.FC<{ activeProjectId: string | null }> = ({ activeProjectId }) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    setMessages([]);
    setErrorMessage(null);
  }, [activeProjectId]);

  const handleSend = async (content: string) => {
    if (!activeProjectId) return;
    setErrorMessage(null);
    const userMessage: Message = { id: crypto.randomUUID(), role: 'user', content, timestamp: new Date() };
    setMessages((prev) => [...prev, userMessage]);
    setLoading(true);
    try {
      const response = await chatApi.sendMessage(activeProjectId, content);
      const assistantMessage: Message = { id: crypto.randomUUID(), role: 'assistant', content: response.response, timestamp: new Date() };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error: any) {
      const detail = error?.response?.data?.detail ?? error?.response?.data?.message ?? 'No se pudo enviar el mensaje';
      setErrorMessage(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-full min-h-0 min-w-0 flex-col rounded-2xl bg-white/5">
      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {errorMessage && <div className="rounded-2xl border border-rose-400/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-100">{errorMessage}</div>}
        {messages.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-white/10 p-6 text-center text-slate-400">
            Selecciona un proyecto y empieza a conversar.
          </div>
        ) : (
          messages.map((message) => <MessageBubble key={message.id} message={message} />)
        )}
      </div>
      <MessageInput onSend={handleSend} disabled={!activeProjectId || loading} />
    </div>
  );
};
