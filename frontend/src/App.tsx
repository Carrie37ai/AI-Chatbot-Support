import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  createSession,
  deleteDocument,
  listDocuments,
  listMessages,
  listSessions,
  sendMessage,
  uploadDocument,
} from "@/api/client";
import { ThemeToggle, initTheme } from "@/components/ThemeToggle";
import { TypingDots } from "@/components/TypingDots";
import { TypewriterText } from "@/components/TypewriterText";
import type { ChatMessage, ChatSession, DocumentItem } from "@/types";

export default function App() {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [typewriterId, setTypewriterId] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const scrollToBottom = useCallback(() => {
    requestAnimationFrame(() => bottomRef.current?.scrollIntoView({ behavior: "smooth" }));
  }, []);

  useEffect(() => {
    initTheme();
  }, []);

  const bootstrap = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sess, docs] = await Promise.all([listSessions(), listDocuments()]);
      let sid = sess[0]?.id;
      if (!sid) {
        const created = await createSession();
        sid = created.id;
        setSessions([created]);
      } else {
        setSessions(sess);
      }
      setSessionId(sid);
      const msgs = await listMessages(sid);
      setMessages(msgs);
      setDocuments(docs);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load app.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void bootstrap();
  }, [bootstrap]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, sending, scrollToBottom]);

  const selectSession = async (id: string) => {
    setError(null);
    setTypewriterId(null);
    setSessionId(id);
    setSidebarOpen(false);
    try {
      const msgs = await listMessages(id);
      setMessages(msgs);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load messages.");
    }
  };

  const handleNewChat = async () => {
    setError(null);
    try {
      const s = await createSession();
      setSessions((prev) => [s, ...prev]);
      setSessionId(s.id);
      setMessages([]);
      setTypewriterId(null);
      setSidebarOpen(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start a new chat.");
    }
  };

  const handleSend = async () => {
    if (!sessionId || !input.trim() || sending) return;
    const text = input.trim();
    setInput("");
    setSending(true);
    setError(null);
    try {
      const turn = await sendMessage(sessionId, text);
      setMessages((prev) => [...prev, turn.user_message, turn.assistant_message]);
      setTypewriterId(turn.assistant_message.id);
      const sess = await listSessions();
      setSessions(sess);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to send message.");
    } finally {
      setSending(false);
    }
  };

  const handleUpload = async (file: File | null) => {
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const uploaded = await uploadDocument(file);
      const docs = await listDocuments();
      setDocuments(docs);
      if (uploaded.status === "failed") {
        setError(uploaded.error_message ?? "Document could not be indexed (no usable text).");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteDoc = async (id: string) => {
    setError(null);
    try {
      await deleteDocument(id);
      setDocuments((prev) => prev.filter((d) => d.id !== id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed.");
    }
  };

  const title = useMemo(() => sessions.find((s) => s.id === sessionId)?.title ?? "RAG Chat", [sessions, sessionId]);

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center bg-surface text-ink-muted">
        Loading workspace…
      </div>
    );
  }

  return (
    <div className="flex h-full bg-surface text-ink">
      {/* Mobile overlay */}
      {sidebarOpen ? (
        <button
          type="button"
          className="fixed inset-0 z-30 bg-black/40 md:hidden"
          aria-label="Close sidebar"
          onClick={() => setSidebarOpen(false)}
        />
      ) : null}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 max-w-[85vw] flex-col border-r border-slate-200 bg-surface-muted transition-transform dark:border-slate-700 dark:bg-slate-900 md:static md:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0"
        }`}
      >
        <div className="flex items-center justify-between gap-2 border-b border-slate-200 p-3 dark:border-slate-700">
          <div className="text-sm font-semibold text-ink">Chats</div>
          <button
            type="button"
            className="rounded-md bg-accent px-2 py-1 text-xs font-medium text-white hover:bg-accent-hover"
            onClick={() => void handleNewChat()}
          >
            New chat
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-2">
          {sessions.map((s) => (
            <button
              key={s.id}
              type="button"
              onClick={() => void selectSession(s.id)}
              className={`mb-1 w-full rounded-lg px-3 py-2 text-left text-sm transition ${
                s.id === sessionId
                  ? "bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-50"
                  : "text-slate-700 hover:bg-white/70 dark:text-slate-200 dark:hover:bg-slate-800/80"
              }`}
            >
              <div className="line-clamp-2 font-medium">{s.title}</div>
            </button>
          ))}
        </div>
        <div className="border-t border-slate-200 p-3 dark:border-slate-700">
          <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-muted">Documents</div>
          <label className="mb-2 block">
            <input
              type="file"
              accept=".pdf,.docx,.txt,application/pdf,text/plain"
              className="hidden"
              disabled={uploading}
              onChange={(e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                void handleUpload(f ?? null);
              }}
            />
            <span className="flex cursor-pointer items-center justify-center rounded-lg border border-dashed border-slate-300 bg-white px-3 py-2 text-center text-xs font-medium text-slate-700 hover:border-accent hover:text-accent dark:border-slate-600 dark:bg-slate-800 dark:text-slate-200">
              {uploading ? "Uploading…" : "Upload PDF, DOCX, or TXT"}
            </span>
          </label>
          <div className="max-h-40 space-y-1 overflow-y-auto text-xs">
            {documents.length === 0 ? (
              <p className="text-ink-muted">No documents yet.</p>
            ) : (
              documents.map((d) => (
                <div
                  key={d.id}
                  className="flex items-start justify-between gap-2 rounded-md bg-white/80 px-2 py-1 dark:bg-slate-800/80"
                >
                  <div className="min-w-0">
                    <div className="truncate font-medium text-slate-800 dark:text-slate-100">{d.filename}</div>
                    <div
                      className={
                        d.status === "indexed"
                          ? "text-emerald-700 dark:text-emerald-400"
                          : d.status === "failed"
                            ? "text-rose-600 dark:text-rose-400"
                            : "text-ink-muted"
                      }
                    >
                      {d.status}
                      {d.chunk_count ? ` · ${d.chunk_count} chunks` : ""}
                    </div>
                    {d.status === "failed" && d.error_message ? (
                      <div className="mt-0.5 text-[11px] leading-snug text-rose-600 dark:text-rose-300">
                        {d.error_message}
                      </div>
                    ) : null}
                  </div>
                  <button
                    type="button"
                    className="shrink-0 text-rose-600 hover:underline"
                    onClick={() => void handleDeleteDoc(d.id)}
                    aria-label={`Delete ${d.filename}`}
                  >
                    Remove
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </aside>

      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b border-slate-200 px-3 py-3 dark:border-slate-700 md:px-6">
          <button
            type="button"
            className="rounded-md border border-slate-200 px-2 py-1 text-sm md:hidden dark:border-slate-600"
            onClick={() => setSidebarOpen(true)}
          >
            Menu
          </button>
          <div className="min-w-0 flex-1">
            <h1 className="truncate text-lg font-semibold text-ink">{title}</h1>
            <p className="truncate text-xs text-ink-muted">Answers use your uploaded documents (RAG).</p>
          </div>
          <ThemeToggle />
        </header>

        {error ? (
          <div className="mx-3 mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800 dark:border-rose-900/50 dark:bg-rose-950/40 dark:text-rose-100 md:mx-6">
            {error}
          </div>
        ) : null}

        <div className="flex-1 overflow-y-auto px-3 py-4 md:px-6">
          <div className="mx-auto flex max-w-3xl flex-col gap-4">
            {messages.length === 0 ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 text-sm text-slate-600 shadow-sm dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
                <p className="mb-2 font-medium text-slate-900 dark:text-slate-100">Get started</p>
                <ul className="list-disc space-y-1 pl-5">
                  <li>Upload a PDF, DOCX, or TXT from the sidebar.</li>
                  <li>Ask questions about the content.</li>
                  <li>Sources appear under assistant replies.</li>
                </ul>
              </div>
            ) : null}

            {messages.map((m) => (
              <article
                key={m.id}
                className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div
                  className={`max-w-[90%] rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm ${
                    m.role === "user"
                      ? "bg-accent text-white"
                      : "border border-slate-200 bg-white text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                  }`}
                >
                  {m.role === "assistant" && m.id === typewriterId ? (
                    <TypewriterText
                      text={m.content}
                      msPerChar={8}
                      onComplete={() => setTypewriterId(null)}
                    />
                  ) : (
                    <p className="whitespace-pre-wrap">{m.content}</p>
                  )}

                  {m.role === "assistant" && m.sources && m.sources.length > 0 && m.id !== typewriterId ? (
                    <div className="mt-3 border-t border-slate-200 pt-3 text-xs text-slate-600 dark:border-slate-700 dark:text-slate-300">
                      <div className="mb-1 font-semibold text-slate-800 dark:text-slate-100">Sources</div>
                      <ul className="space-y-2">
                        {m.sources.map((s, idx) => (
                          <li key={`${s.document_id}-${s.chunk_index}-${idx}`} className="rounded-md bg-slate-50 p-2 dark:bg-slate-800/80">
                            <div className="font-medium text-slate-800 dark:text-slate-100">
                              {s.filename} · chunk {s.chunk_index}
                            </div>
                            <div className="mt-1 text-ink-muted">{s.excerpt}</div>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                </div>
              </article>
            ))}

            {sending ? (
              <div className="flex justify-start">
                <div className="rounded-2xl border border-slate-200 bg-white px-4 py-2 dark:border-slate-700 dark:bg-slate-900">
                  <TypingDots />
                </div>
              </div>
            ) : null}

            <div ref={bottomRef} />
          </div>
        </div>

        <footer className="border-t border-slate-200 bg-surface-muted/80 p-3 backdrop-blur dark:border-slate-700 dark:bg-slate-900/80 md:px-6">
          <div className="mx-auto flex max-w-3xl gap-2">
            <textarea
              rows={1}
              className="max-h-40 min-h-[44px] flex-1 resize-none rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-inner outline-none ring-accent focus:ring-2 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100"
              placeholder="Message your documents…"
              value={input}
              disabled={sending || !sessionId}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  void handleSend();
                }
              }}
            />
            <button
              type="button"
              className="rounded-xl bg-accent px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
              disabled={sending || !input.trim() || !sessionId}
              onClick={() => void handleSend()}
            >
              Send
            </button>
          </div>
        </footer>
      </main>
    </div>
  );
}
