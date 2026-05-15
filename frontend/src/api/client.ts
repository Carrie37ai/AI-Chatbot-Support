import type {
  ChatMessage,
  ChatSession,
  ChatTurnResponse,
  DocumentItem,
  DocumentUploadResult,
} from "@/types";

function buildUrl(path: string): string {
  const base = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "");
  if (base && base.length > 0) {
    return `${base}${path}`;
  }
  return path;
}

async function parseError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) return body.detail.map((d: { msg?: string }) => d.msg ?? "").join(", ");
    return res.statusText;
  } catch {
    return res.statusText;
  }
}

export async function healthCheck(): Promise<boolean> {
  const res = await fetch(buildUrl("/health"));
  return res.ok;
}

export async function listDocuments(): Promise<DocumentItem[]> {
  const res = await fetch(buildUrl("/api/documents"));
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function uploadDocument(file: File): Promise<DocumentUploadResult> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(buildUrl("/api/documents"), {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function deleteDocument(id: string): Promise<void> {
  const res = await fetch(buildUrl(`/api/documents/${id}`), { method: "DELETE" });
  if (!res.ok && res.status !== 204) throw new Error(await parseError(res));
}

export async function listSessions(): Promise<ChatSession[]> {
  const res = await fetch(buildUrl("/api/chat/sessions"));
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function createSession(title?: string): Promise<ChatSession> {
  const res = await fetch(buildUrl("/api/chat/sessions"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: title ?? null }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function listMessages(sessionId: string): Promise<ChatMessage[]> {
  const res = await fetch(buildUrl(`/api/chat/sessions/${sessionId}/messages`));
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function sendMessage(sessionId: string, content: string): Promise<ChatTurnResponse> {
  const res = await fetch(buildUrl(`/api/chat/sessions/${sessionId}/messages`), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ content }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}
