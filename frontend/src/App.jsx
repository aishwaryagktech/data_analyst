import { useState, useCallback, useRef, useEffect } from "react";
import { useDropzone } from "react-dropzone";
import ReactMarkdown from "react-markdown";
import axios from "axios";

const API = "/api";

/* ── Icons (Inline SVGs) ────────────────────────────────────────────────── */
const Icon = {
  Upload: () => (
    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
    </svg>
  ),
  Chart: () => (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 013 19.875v-6.75zM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V8.625zM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V4.125z" />
    </svg>
  ),
  Sparkles: () => (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
    </svg>
  ),
  Code: () => (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M17.25 6.75L22.5 12l-5.25 5.25m-10.5 0L1.5 12l5.25-5.25m7.5-3l-4.5 16.5" />
    </svg>
  ),
  File: () => (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
    </svg>
  ),
  Trash: () => (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" />
    </svg>
  ),
  Send: () => (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L6 12zm0 0h7.5" />
    </svg>
  ),
  Schema: () => (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M3.375 19.5h17.25m-17.25-3h17.25m-17.25-3h17.25m-17.25-3h17.25m-17.25-3h17.25M3.75 6h.008v.008H3.75V6zm.375 0a.375.375 0 11-.75 0 .375.375 0 01.75 0zM3.75 12h.008v.008H3.75V12zm.375 0a.375.375 0 11-.75 0 .375.375 0 01.75 0zm-.375 6h.008v.008H3.75V18zm.375 0a.375.375 0 11-.75 0 .375.375 0 01.75 0z" />
    </svg>
  ),
  Database: () => (
    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M20.25 6.375c0 2.278-3.694 4.125-8.25 4.125S3.75 8.653 3.75 6.375m16.5 0c0-2.278-3.694-4.125-8.25-4.125S3.75 4.097 3.75 6.375m16.5 0v11.25c0 2.278-3.694 4.125-8.25 4.125s-8.25-1.847-8.25-4.125V6.375m16.5 0v3.75m-16.5-3.75v3.75m16.5 0v3.75C20.25 16.153 16.556 18 12 18s-8.25-1.847-8.25-4.125v-3.75m16.5 0v3.75m-16.5-3.75v3.75" />
    </svg>
  ),
  ChevronRight: () => (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
    </svg>
  ),
  Spinner: () => (
    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
  ),
  Console: () => (
    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 17.25v1.007a3 3 0 01-.879 2.122L7.5 21h9l-.621-.621A3 3 0 0115 18.257V17.25m6-12V15a2.25 2.25 0 01-2.25 2.25H5.25A2.25 2.25 0 013 15V5.25m18 0A2.25 2.25 0 0018.75 3H5.25A2.25 2.25 0 003 5.25m18 0V12a2.25 2.25 0 01-2.25 2.25H5.25A2.25 2.25 0 013 12V5.25" />
    </svg>
  ),
};

/* ── UploadZone Component ───────────────────────────────────────────────── */
function UploadZone({ onUploadSuccess }) {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  const onDrop = useCallback(async (accepted) => {
    if (!accepted[0]) return;
    const selectedFile = accepted[0];
    setFile(selectedFile);
    setUploading(true);
    setError("");

    const form = new FormData();
    form.append("file", selectedFile);

    try {
      const res = await axios.post(`${API}/upload`, form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      onUploadSuccess(res.data);
    } catch (err) {
      setError(err.response?.data?.detail ?? "Upload failed. Is the backend server running?");
      setFile(null);
    } finally {
      setUploading(false);
    }
  }, [onUploadSuccess]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "text/csv": [".csv"] },
    maxFiles: 1,
    disabled: uploading,
  });

  return (
    <div className="space-y-6 max-w-xl mx-auto py-8 animate-slide-up">
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-3xl p-12 text-center cursor-pointer transition-all duration-300 relative overflow-hidden
          ${isDragActive
            ? "border-brand-500 bg-brand-950/20 scale-[1.01]"
            : file
              ? "border-emerald-500/50 bg-emerald-950/5"
              : "border-slate-800 hover:border-brand-500/40 hover:bg-slate-900/30"
          }`}
      >
        <input {...getInputProps()} />
        {uploading ? (
          <div className="space-y-4">
            <div className="w-16 h-16 bg-brand-600/10 border-2 border-brand-500 border-t-transparent rounded-full animate-spin flex items-center justify-center mx-auto" />
            <div>
              <p className="text-brand-300 font-semibold text-base animate-pulse">Uploading & Profiling Dataset</p>
              <p className="text-slate-500 text-xs mt-1">We are analyzing your CSV structure and caching metadata...</p>
            </div>
          </div>
        ) : file ? (
          <div className="space-y-3">
            <div className="w-14 h-14 bg-emerald-500/10 rounded-2xl flex items-center justify-center mx-auto text-emerald-400">
              <Icon.File />
            </div>
            <div>
              <p className="text-emerald-400 font-semibold text-base">{file.name}</p>
              <p className="text-slate-500 text-xs mt-1">{(file.size / 1024).toFixed(1)} KB · File uploaded successfully</p>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="w-14 h-14 bg-slate-900 border border-slate-800 rounded-2xl flex items-center justify-center mx-auto text-slate-400 hover:text-slate-300 transition-colors">
              <Icon.Upload />
            </div>
            <div>
              <p className="text-slate-200 font-semibold text-base">Drop your CSV file here</p>
              <p className="text-slate-400 text-xs mt-1.5">or click to browse local files</p>
            </div>
            <p className="text-slate-500 text-[11px] uppercase tracking-wider font-semibold">Supports CSV files · No size limit</p>
          </div>
        )}
      </div>

      {error && (
        <div className="bg-red-950/30 border border-red-800/40 rounded-2xl p-4 animate-shake">
          <p className="text-red-400 text-sm font-medium text-center">{error}</p>
        </div>
      )}
    </div>
  );
}

/* ── ChatBubble Component ───────────────────────────────────────────────── */
function ChatBubble({ msg }) {
  const isUser = msg.role === "user";
  const [openSection, setOpenSection] = useState(null); // 'plan' | 'code' | 'output' | null

  return (
    <div className={`flex flex-col max-w-3xl w-full ${isUser ? "items-end" : "items-start"} gap-2`}>
      {/* Bubble container */}
      <div
        className={`rounded-3xl px-6 py-4 text-sm leading-relaxed max-w-full relative shadow-sm
          ${isUser
            ? "bg-brand-600 text-white rounded-br-none"
            : "bg-slate-900/60 border border-slate-800/60 text-slate-200 rounded-bl-none prose-styling"
          }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap font-medium">{msg.content}</p>
        ) : (
          <div className="prose prose-invert prose-sm max-w-none
                          prose-headings:text-slate-100 prose-headings:font-bold prose-headings:mb-3
                          prose-p:text-slate-300 prose-p:mb-4 prose-p:leading-relaxed
                          prose-strong:text-slate-100 prose-strong:font-bold
                          prose-ul:list-disc prose-ul:pl-5 prose-ul:mb-4
                          prose-li:text-slate-300 prose-li:mb-1.5
                          prose-code:text-brand-300 prose-code:bg-slate-950 prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded prose-code:font-mono">
            <ReactMarkdown>{msg.content}</ReactMarkdown>
          </div>
        )}
      </div>

      {/* Inline assistant details & charts */}
      {!isUser && (
        <div className="w-full max-w-full space-y-4 pl-3">
          {/* Charts container */}
          {msg.charts && msg.charts.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-2">
              {msg.charts.map((chartName, i) => (
                <div key={chartName} className="glass rounded-2xl overflow-hidden border border-slate-800/60 shadow-md">
                  <div className="px-4 py-2.5 bg-slate-900/40 border-b border-slate-800/50 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div className="w-2 h-2 rounded-full bg-brand-500 animate-pulse" />
                      <span className="text-slate-400 text-xs font-semibold uppercase tracking-wider">
                        {msg.chart_types?.[i] || "Visualisation"}
                      </span>
                    </div>
                    <span className="text-slate-600 text-[10px] font-mono">{chartName}</span>
                  </div>
                  <img
                    src={`${API}/charts/${chartName}`}
                    alt={chartName}
                    className="w-full bg-slate-950/20 object-contain hover:scale-[1.02] transition-transform duration-300 cursor-zoom-in"
                    onClick={() => window.open(`${API}/charts/${chartName}`, "_blank")}
                  />
                </div>
              ))}
            </div>
          )}

          {/* Technical Details Accordion */}
          <div className="flex flex-wrap gap-2 pt-1.5">
            {[
              { key: "plan", label: "Analysis Plan", icon: <Icon.Schema /> },
              { key: "code", label: "Python Code", icon: <Icon.Code /> },
              { key: "output", label: "Console Output", icon: <Icon.Console /> },
            ].map((section) => {
              const data = msg[section.key];
              if (!data) return null;
              const isOpen = openSection === section.key;
              return (
                <div key={section.key} className="flex flex-col w-full">
                  <button
                    onClick={() => setOpenSection(isOpen ? null : section.key)}
                    className={`flex items-center gap-2 text-xs font-semibold px-4 py-2 border rounded-full transition-all duration-200 w-max
                      ${isOpen
                        ? "bg-slate-800 border-slate-700 text-brand-300"
                        : "bg-slate-900 border-slate-800/80 text-slate-500 hover:text-slate-300 hover:border-slate-700"
                      }`}
                  >
                    {section.icon}
                    {section.label}
                    <Icon.ChevronRight />
                  </button>
                  {isOpen && (
                    <div className="mt-2.5 w-full bg-slate-900/40 border border-slate-800 rounded-2xl p-4.5 overflow-hidden animate-slide-down shadow-inner">
                      {section.key === "code" ? (
                        <pre className="text-xs font-mono text-emerald-400/90 whitespace-pre overflow-x-auto">
                          {data}
                        </pre>
                      ) : section.key === "output" ? (
                        <pre className="text-xs font-mono text-slate-400 whitespace-pre-wrap leading-relaxed">
                          {data}
                        </pre>
                      ) : (
                        <p className="text-xs text-slate-300 whitespace-pre-wrap leading-relaxed">
                          {data}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Error Message */}
          {msg.error && (
            <div className="bg-red-950/20 border border-red-800/40 rounded-2xl p-4.5">
              <div className="flex items-center gap-2 text-red-400 font-semibold text-xs uppercase tracking-wider mb-2">
                <div className="w-1.5 h-1.5 rounded-full bg-red-500" />
                Execution Error Encountered
              </div>
              <pre className="text-red-300/80 text-xs font-mono whitespace-pre-wrap max-h-40 overflow-y-auto">
                {msg.error}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/* ── Main App ───────────────────────────────────────────────────────────── */
export default function App() {
  const [session, setSession] = useState(null); // { session_id, filename, summary, column_info }
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [chatError, setChatError] = useState("");

  const chatEndRef = useRef(null);

  const suggestions = [
    "What are the top 5 product categories by units sold?",
    "Calculate the total revenue by store location.",
    "Give me the average customer rating for each product.",
    "Plot a bar chart of units sold by product.",
  ];

  // Auto-scroll to chat bottom
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const handleUploadSuccess = (sessionData) => {
    setSession(sessionData);
    setChatError("");
    setMessages([
      {
        role: "assistant",
        content: `👋 **Welcome!** I've uploaded and profiled your dataset: \`${sessionData.filename}\`.\n\nI've loaded it as a Pandas DataFrame \`df\`. What would you like to analyze or visualize today?`,
      },
    ]);
  };

  const handleSend = async (textQuery) => {
    const query = textQuery || input;
    if (!query.trim() || sending || !session) return;

    // Add user message
    const userMsg = { role: "user", content: query };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setSending(true);
    setChatError("");

    try {
      const res = await axios.post(`${API}/chat`, {
        session_id: session.session_id,
        query,
      });

      // Add assistant message with results
      const assistantMsg = {
        role: "assistant",
        content: res.data.report,
        plan: res.data.plan,
        code: res.data.analysis_code,
        output: res.data.analysis_result,
        charts: res.data.charts,
        chart_types: res.data.chart_types,
        error: res.data.error,
      };

      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      setChatError(err.response?.data?.detail ?? "Request failed. Is the server running?");
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: "❌ **Error**: I failed to execute your request. Please ensure the server is online.",
        },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleReset = () => {
    setSession(null);
    setMessages([]);
    setInput("");
    setSending(false);
    setChatError("");
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200 flex flex-col font-sans">
      {/* Navbar */}
      <nav className="border-b border-slate-900/80 px-6 py-4 glass sticky top-0 z-20 flex justify-between items-center shadow-md">
        <div className="max-w-6xl mx-auto flex items-center justify-between w-full">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-brand-600 rounded-xl flex items-center justify-center text-white glow-blue shadow-lg shadow-brand-500/20">
              <Icon.Chart />
            </div>
            <div>
              <span className="font-bold text-slate-100 tracking-tight">Data Analyst Agent</span>
              <span className="ml-2.5 text-[10px] uppercase px-2 py-0.5 bg-brand-500/10 text-brand-400 font-bold rounded-full border border-brand-500/20 tracking-wider">
                Conversational
              </span>
            </div>
          </div>
          {session && (
            <button
              onClick={handleReset}
              className="flex items-center gap-2 text-xs text-slate-400 hover:text-slate-200 bg-slate-900/50 hover:bg-slate-900 border border-slate-800 hover:border-slate-700 px-3.5 py-1.5 rounded-full transition-all duration-200 font-semibold"
            >
              <Icon.Trash /> New Session
            </button>
          )}
        </div>
      </nav>

      {/* Main Panel */}
      <div className="flex-1 flex overflow-hidden">
        {session ? (
          /* Dual-Pane Chat Mode */
          <div className="flex-1 flex overflow-hidden relative">
            {/* Left Pane - Column Inspector Sidebar */}
            <aside className="w-72 border-r border-slate-900 bg-slate-950 flex flex-col overflow-y-auto shrink-0 select-none animate-fade-in p-6 space-y-6">
              <div className="space-y-1.5 border-b border-slate-900 pb-4">
                <span className="text-[10px] font-bold text-slate-500 uppercase tracking-widest block">Active Dataset</span>
                <h3 className="text-slate-100 font-bold text-sm truncate flex items-center gap-2">
                  <Icon.Database />
                  {session.filename}
                </h3>
              </div>

              {/* Column Schema Details */}
              <div className="space-y-4">
                <h4 className="text-[10px] font-bold text-slate-500 uppercase tracking-widest flex items-center gap-1.5">
                  <Icon.Schema />
                  Dataset Schema ({Object.keys(session.column_info || {}).length} columns)
                </h4>
                <div className="space-y-2">
                  {Object.entries(session.column_info || {}).map(([colName, colMeta]) => (
                    <div
                      key={colName}
                      className="group flex flex-col p-2.5 rounded-xl border border-slate-900/50 bg-slate-900/10 hover:bg-slate-900/30 hover:border-slate-800/80 transition-all duration-200"
                    >
                      <span className="text-slate-300 font-mono text-xs font-semibold truncate group-hover:text-brand-300 transition-colors">
                        {colName}
                      </span>
                      <div className="flex justify-between items-center mt-1">
                        <span className="text-[10px] text-slate-500 font-medium">Type</span>
                        <span className="text-[9px] uppercase font-bold px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                          {colMeta.dtype || colMeta}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </aside>

            {/* Right Pane - Chat Window */}
            <main className="flex-1 flex flex-col bg-slate-950/40 relative">
              {/* Scrollable messages area */}
              <div className="flex-1 overflow-y-auto px-6 py-8 space-y-8 flex flex-col items-center">
                {messages.map((msg, index) => (
                  <ChatBubble key={index} msg={msg} />
                ))}
                {sending && (
                  <div className="flex flex-col max-w-3xl w-full items-start gap-2">
                    <div className="bg-slate-900/50 border border-slate-800/60 rounded-3xl rounded-bl-none px-6 py-4.5 text-sm text-slate-400 flex items-center gap-3 animate-pulse shadow-sm shadow-brand-500/5">
                      <div className="w-4.5 h-4.5 border-2 border-brand-500 border-t-transparent rounded-full animate-spin" />
                      <span>Writing code, executing queries, and analyzing outcomes...</span>
                    </div>
                  </div>
                )}
                {chatError && (
                  <div className="w-full max-w-3xl bg-red-950/20 border border-red-800/40 rounded-2xl p-4.5">
                    <p className="text-red-400 text-sm font-medium">{chatError}</p>
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>

              {/* Chat Input & suggestions area */}
              <div className="px-6 py-4 border-t border-slate-900/80 bg-slate-950/60 flex flex-col items-center gap-3.5 z-10 sticky bottom-0 glass">
                {/* Float Suggestions above input */}
                {messages.length === 1 && !sending && (
                  <div className="flex flex-wrap gap-2 max-w-3xl w-full justify-start animate-slide-up">
                    {suggestions.map((s) => (
                      <button
                        key={s}
                        onClick={() => handleSend(s)}
                        className="text-xs font-semibold px-4 py-2 border border-slate-800/80 hover:border-brand-500/30 bg-slate-900/50 hover:bg-slate-900/80 hover:text-brand-300 text-slate-400 rounded-full transition-all duration-200 shadow-sm"
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                )}

                {/* Input form */}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    handleSend();
                  }}
                  className="w-full max-w-3xl flex items-center gap-3 bg-slate-900/40 border border-slate-800 rounded-2xl p-1.5 focus-within:border-brand-500/60 focus-within:shadow-md focus-within:shadow-brand-500/5 transition-all duration-300"
                >
                  <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    disabled={sending}
                    placeholder="Ask a question about your dataset (e.g., plot category sales in a bar chart)"
                    className="flex-1 bg-transparent px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none disabled:opacity-50"
                  />
                  <button
                    type="submit"
                    disabled={!input.trim() || sending}
                    className="w-9 h-9 shrink-0 bg-brand-600 hover:bg-brand-500 text-white rounded-xl flex items-center justify-center transition-all duration-200 disabled:opacity-30 disabled:hover:bg-brand-600 shadow-md shadow-brand-500/10 active:scale-95"
                  >
                    {sending ? <Icon.Spinner /> : <Icon.Send />}
                  </button>
                </form>
              </div>
            </main>
          </div>
        ) : (
          /* Initial Upload Mode */
          <main className="flex-1 flex flex-col justify-center items-center px-4 py-16 max-w-4xl mx-auto">
            <div className="text-center mb-10 max-w-xl animate-fade-in">
              <div className="inline-flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider px-3.5 py-1.5 bg-brand-500/10 border border-brand-500/20 text-brand-400 rounded-full mb-6">
                <Icon.Sparkles />
                Data Conversational Agent
              </div>
              <h1 className="text-4xl font-extrabold text-slate-100 tracking-tight mb-4 leading-[1.2]">
                Chat with your data.<br />Discover hidden insights.
              </h1>
              <p className="text-slate-400 text-base leading-relaxed">
                Upload any CSV dataset to start an interactive chat. Ask questions, request dynamic visualizations, and let the agent write Python code to reveal trends in plain English.
              </p>
            </div>

            <UploadZone onUploadSuccess={handleUploadSuccess} />
          </main>
        )}
      </div>

      {/* Footer */}
      <footer className="border-t border-slate-900/60 py-5 text-center bg-slate-950/20 select-none">
        <p className="text-slate-600 text-[10px] uppercase font-semibold tracking-wider">
          Data Analyst Agent · LangGraph + Google Gemini + Python REPL
        </p>
      </footer>
    </div>
  );
}
