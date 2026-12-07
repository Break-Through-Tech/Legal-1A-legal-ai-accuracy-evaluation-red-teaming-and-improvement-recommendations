// Talks to the API (api/app.py). The report shape is documented in
// src/citation_extractor/check.py.

export type Status =
  | "not_found"
  | "wrong_number"
  | "quote_changed"
  | "possibly_changed"
  | "cannot_check"
  | "verified";

export type Severity = "problem" | "review" | "info" | "ok";

export interface DiffOp {
  op: "same" | "added" | "missing";
  text: string;
}

export interface Finding {
  id: string;
  kind: "statute" | "rule" | "case" | "quote";
  status: Status;
  severity: Severity;
  paragraph_index: number;
  start: number;
  end: number;
  text: string;
  citation?: string | null;
  case_name?: string | null;
  reporter?: string | null;
  quoted?: boolean;
  source?: { citation: string; text: string } | null;
  correct?: { case_name: string; reporter: string; year: number | null }[];
  diff?: DiffOp[];
}

export interface Report {
  summary: {
    verdict: "problems" | "clear" | "nothing_found";
    problems: number;
    to_review: number;
    cannot_check: number;
    verified: number;
    citations_checked: number;
    quotes_checked: number;
  };
  paragraphs: string[];
  findings: Finding[];
  coverage: { jurisdiction: string; areas: string };
}

export const MAX_UPLOAD_MB = 5;
export const MAX_TEXT_CHARS = 200_000;
export const FILE_TYPES = ["docx", "pdf", "txt"] as const;

const API_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000";

/** An error whose message can be shown to the user as is. */
export class CheckError extends Error {}

export function fileType(name: string): string | null {
  const ext = name.split(".").pop()?.toLowerCase() ?? "";
  return (FILE_TYPES as readonly string[]).includes(ext) ? ext : null;
}

async function post(path: string, init: RequestInit): Promise<Report> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { method: "POST", ...init });
  } catch {
    throw new CheckError("We couldn't reach the checker. Check your internet connection and try again.");
  }
  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    // fall through to the generic message
  }
  if (!response.ok) {
    const message = (body as { error?: { message?: string } } | null)?.error?.message;
    throw new CheckError(message ?? "Something went wrong. Try again.");
  }
  return body as Report;
}

/** Check a file. Only its type is sent, never its name. */
export function checkFile(file: File): Promise<Report> {
  const type = fileType(file.name);
  if (!type) return Promise.reject(new CheckError("Upload a Word (.docx), PDF or text file."));
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
    return Promise.reject(new CheckError(`The file is too big. The limit is ${MAX_UPLOAD_MB} MB.`));
  }
  if (file.size === 0) return Promise.reject(new CheckError("The file is empty."));
  return post(`/check/file?type=${type}`, {
    body: file,
    headers: { "Content-Type": "application/octet-stream" },
  });
}

export function checkText(text: string): Promise<Report> {
  if (!text.trim()) return Promise.reject(new CheckError("Paste the text of your document."));
  if (text.length > MAX_TEXT_CHARS) {
    return Promise.reject(
      new CheckError(`The text is too long. The limit is ${MAX_TEXT_CHARS.toLocaleString()} characters.`),
    );
  }
  return post("/check/text", {
    body: JSON.stringify({ text }),
    headers: { "Content-Type": "application/json" },
  });
}
