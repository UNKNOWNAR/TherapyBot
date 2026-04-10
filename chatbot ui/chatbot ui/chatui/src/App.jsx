import React, { useState, useEffect, useRef } from 'react';
import { Send, MessageSquare, Plus, Brain, Shield, ChevronRight, Activity, Sparkles, Trash2, RefreshCw, AlertCircle } from 'lucide-react';

const API_BASE = "http://localhost:8000";

// Simple helper to render basic markdown-style bold and newlines
const formatContent = (content) => {
  if (!content) return null;
  
  // Replace bold markers
  let formatted = content.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  // Replace lines starting with - or * with bullet points
  formatted = formatted.replace(/^\s*[-*]\s+(.*)/gm, '• $1');
  // Handle new lines
  return formatted.split('\n').map((line, i) => (
    <div key={i} dangerouslySetInnerHTML={{ __html: line }} className={line.trim() === '' ? 'h-3' : ''} />
  ));
};

function App() {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [sessions, setSessions] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showSignal, setShowSignal] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => { messagesEndRef.current?.scrollIntoView({ behavior: "smooth" }); };
  useEffect(() => { scrollToBottom(); }, [messages]);
  useEffect(() => { startNewSession(); fetchSessions(); }, []);

  const fetchSessions = async () => {
    try {
      const res = await fetch(`${API_BASE}/sessions`);
      const data = await res.json();
      setSessions(data);
    } catch (e) { console.error("Failed to fetch sessions", e); }
  };

  const startNewSession = async () => {
    const res = await fetch(`${API_BASE}/session/new`, { method: "POST" });
    const data = await res.json();
    setSessionId(data.session_id);
    setMessages([]);
    fetchSessions();
  };

  const loadSession = async (id) => {
    setIsLoading(true);
    try {
      const res = await fetch(`${API_BASE}/session/${id}`);
      const data = await res.json();
      setSessionId(data.session_id);
      setMessages(data.conversation_history);
    } catch (e) { console.error("Load failed", e); } finally { setIsLoading(false); }
  };

  const deleteSession = async (e, id) => {
    e.stopPropagation();
    if (!window.confirm("Delete this conversation?")) return;
    try {
      await fetch(`${API_BASE}/session/${id}`, { method: "DELETE" });
      if (sessionId === id) startNewSession();
      else fetchSessions();
    } catch (e) { console.error("Delete failed", e); }
  };

  const resetAll = async () => {
    if (!window.confirm("CRITICAL: This will wipe ALL conversations and ALL long-term memory. Continue?")) return;
    try {
      await fetch(`${API_BASE}/reset`, { method: "DELETE" });
      startNewSession();
    } catch (e) { console.error("Reset failed", e); }
  };

  const handleSend = async (e) => {
    e.preventDefault();
    if (!inputText.trim() || isLoading) return;

    const userMsg = { role: "user", content: inputText };
    const historyBefore = [...messages];
    setMessages(prev => [...prev, userMsg]);
    setInputText("");
    setIsLoading(true);

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: inputText, session_id: sessionId, history: historyBefore })
      });
      const data = await res.json();
      setMessages(prev => [...prev, { role: "assistant", content: data.response, signal: data.signal }]);
      fetchSessions();
    } catch (err) { console.error("Chat failed", err); } finally { setIsLoading(false); }
  };

  return (
    <div className="flex h-screen w-full bg-[#fffafa] text-slate-900 overflow-hidden font-inter antialiased">
      {/* Sidebar */}
      <aside className="w-80 glass-sidebar flex flex-col p-8 z-10">
        <div className="flex items-center gap-3.5 mb-12 px-1">
          <div className="w-10 h-10 rounded-[14px] bg-gradient-to-br from-[#e11d48] to-[#fb7185] flex items-center justify-center shadow-[0_8px_16px_rgba(225,29,72,0.25)] cursor-pointer" onClick={() => window.location.reload()}>
            <Brain className="text-white w-5.5 h-5.5" />
          </div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900">
            Therapy<span className="text-[#e11d48]">Bot</span>
          </h1>
        </div>

        <button onClick={startNewSession} className="sidebar-btn mb-12">
          <Plus size={18} />
          New Chat
        </button>

        <div className="flex-1 overflow-y-auto space-y-2 pr-2">
          <div className="flex items-center justify-between mb-4 px-1">
             <p className="text-[11px] font-black text-slate-300 uppercase tracking-widest">History</p>
             <Sparkles size={12} className="text-[#e11d48]/30" />
          </div>
          {sessions.map(sess => (
            <div 
              key={sess.session_id}
              onClick={() => loadSession(sess.session_id)}
              className={`sidebar-item group relative ${sessionId === sess.session_id ? 'sidebar-item-active' : ''}`}
            >
              <div className="flex-1 overflow-hidden">
                <p className="text-[13px] truncate pr-8 font-medium">{sess.title || "Untitled Session"}</p>
              </div>
              <button 
                onClick={(e) => deleteSession(e, sess.session_id)}
                className="absolute right-3 opacity-0 group-hover:opacity-100 p-1.5 hover:bg-red-50 hover:text-red-500 rounded-lg transition-all"
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>

        <div className="mt-8 pt-8 border-t border-[#fecaca]/30 space-y-4">
          <div className="flex items-center justify-between px-1">
            <span className="text-[10px] text-slate-400 font-bold uppercase tracking-tight">System Monitor</span>
            <button 
              onClick={() => setShowSignal(!showSignal)}
              className={`w-9 h-5 rounded-full transition-all relative ${showSignal ? 'bg-[#e11d48]' : 'bg-slate-200'}`}
            >
              <div className={`absolute top-1 w-3 h-3 rounded-full bg-white transition-all shadow-sm ${showSignal ? 'left-5' : 'left-1'}`} />
            </button>
          </div>
          
          <div onClick={resetAll} className="flex items-center gap-3 p-4 rounded-[20px] bg-red-50/50 hover:bg-red-50 border border-red-100/50 text-red-400 hover:text-red-600 transition-all cursor-pointer group shadow-sm">
            <RefreshCw size={15} className="group-hover:rotate-180 transition-all duration-500" />
            <span className="text-[11px] font-bold uppercase tracking-wider">Reset Platform</span>
          </div>

          <div className="bg-white/50 backdrop-blur-md border border-[#fecaca]/30 rounded-[20px] p-4 flex gap-3 shadow-sm">
            <Shield size={16} className="text-[#e11d48] shrink-0" />
            <p className="text-[11px] text-slate-400 leading-normal font-semibold">
              Grounding AI active. Crisis protocols standby.
            </p>
          </div>
        </div>
      </aside>

      {/* Main Experience Area */}
      <main className="flex-1 flex flex-col relative bg-gradient-to-b from-[#fff5f6] to-[#fffafa] border-none outline-none">
        <div className="flex-1 overflow-y-auto px-16 pt-20 space-y-16 pb-44 max-w-5xl mx-auto w-full relative border-none">
          {messages.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center opacity-30 mt-[-5%] message-animate">
              <div className="relative mb-10">
                <div className="absolute inset-0 bg-[#e11d48] blur-[80px] opacity-20 animate-pulse"></div>
                <Brain size={130} className="text-[#e11d48] relative stroke-[0.3]" />
              </div>
              <h2 className="text-4xl font-black text-slate-900 tracking-tighter">I'm listening.</h2>
              <p className="text-sm font-medium mt-3 tracking-wide">Tell me what's on your mind today.</p>
            </div>
          )}

          {messages.map((msg, i) => {
            const isCrisis = msg.content?.includes("National Helpline");
            
            return (
              <div key={i} className={`flex w-full message-animate ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[85%] ${msg.role === 'assistant' ? 'flex gap-8' : ''}`}>
                  {msg.role === 'assistant' && (
                    <div className={`w-11 h-11 rounded-[16px] shadow-[0_8px_20px_rgba(0,0,0,0.03)] border flex items-center justify-center shrink-0 mt-1 ${isCrisis ? 'bg-red-50 border-red-200' : 'bg-white border-[#fecaca]/30'}`}>
                      {isCrisis ? <AlertCircle className="w-5 h-5 text-red-600 animate-pulse" /> : <Activity className="w-5 h-5 text-[#e11d48]" />}
                    </div>
                  )}
                  <div className="space-y-6 flex-1">
                    <div className={msg.role === 'user' ? 'chat-bubble-user' : `chat-bubble-ai ${isCrisis ? 'bg-red-50/50 border border-red-100 p-6 rounded-[22px] rounded-tl-[4px]' : ''}`}>
                      <div className={`space-y-1 ${isCrisis ? 'text-red-900' : ''}`}>
                        {formatContent(msg.content)}
                      </div>
                    </div>
                    {msg.role === 'assistant' && showSignal && msg.signal && (
                      <div className="bg-white border-[#fecaca]/50 border-l-4 p-6 rounded-r-[24px] shadow-sm message-animate">
                        <p className="text-[11px] font-black text-[#e11d48] uppercase tracking-[0.25em] mb-4">Diagnostic Trace</p>
                        <code className="text-xs text-slate-500 font-mono leading-relaxed block bg-[#fffafa] p-4 rounded-[12px]">{msg.signal}</code>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
          
          {isLoading && (
            <div className="flex justify-start pl-[72px] message-animate">
              <div className="flex gap-2.5 items-center px-4 py-3 bg-white/50 backdrop-blur-sm rounded-full border border-red-50">
                <div className="w-2 h-2 bg-[#fb7185] rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                <div className="w-2 h-2 bg-[#fb7185] rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                <div className="w-2 h-2 bg-[#fb7185] rounded-full animate-bounce"></div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Floating Input Bar */}
        <div className="absolute bottom-12 left-0 right-0 px-16">
          <form onSubmit={handleSend} className="max-w-4xl mx-auto relative group">
            <div className="absolute inset-x-0 bottom-0 top-6 bg-[#e11d48]/5 blur-3xl opacity-0 group-focus-within:opacity-100 transition-all duration-700"></div>
            <div className="relative flex items-center bg-white border border-[#fecaca]/40 rounded-[32px] focus-within:border-[#e11d48] focus-within:ring-4 focus-within:ring-[#e11d48]/5 transition-all p-2.5 pl-10 shadow-[0_20px_50px_rgba(0,0,0,0.05)]">
              <input 
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder="Share what's on your mind..."
                className="flex-1 bg-transparent border-none focus:ring-0 text-slate-900 placeholder:text-slate-200 py-5 text-[17px] outline-none font-medium"
              />
              <button 
                type="submit"
                disabled={!inputText.trim() || isLoading}
                className="w-16 h-16 flex items-center justify-center rounded-[24px] bg-gradient-to-br from-[#e11d48] to-[#fb7185] text-white transition-all disabled:opacity-20 shadow-xl shadow-red-500/20 active:scale-90 active:rotate-[15deg]"
              >
                <Send size={24} className="ml-1" />
              </button>
            </div>
          </form>
        </div>
      </main>
    </div>
  );
}

export default App;
