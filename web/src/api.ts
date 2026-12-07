// Talks to the API (api/app.py). The report shape is documented in
// src/citation_extractor/check.py.

export type Status =
  | "not_found"
  | "wrong_number"
  | "quote_changed"
  | "meaning_changed"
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
  /** meaning_changed only: what the edit does, e.g. "leaves out “not”". */
  reason?: string;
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

export const MAX_UPLOAD_MB = 25;
export const MAX_TEXT_CHARS = 200_000;
export const FILE_TYPES = ["docx", "pdf", "txt"] as const;

const API_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000";

/** An error whose message can be shown to the user as is. */
export class CheckError extends Error {}

export function fileType(name: string): string | null {
  const ext = name.split(".").pop()?.toLowerCase() ?? "";
  return (FILE_TYPES as readonly string[]).includes(ext) ? ext : null;
}

export const PASTE_TIP = "Open the file, copy all of its text, and choose “Paste text instead.”";

/** Called with the share of the upload sent so far, from 0 to 1. */
export type OnProgress = (sent: number) => void;

// XMLHttpRequest rather than fetch: only it reports upload progress.
function post(path: string, body: Blob | string, contentType: string, onProgress?: OnProgress): Promise<Report> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_URL}${path}`);
    xhr.setRequestHeader("Content-Type", contentType);
    xhr.responseType = "text";
    if (onProgress) {
      xhr.upload.onprogress = (e) => { if (e.lengthComputable) onProgress(e.loaded / e.total); };
      xhr.upload.onload = () => onProgress(1);
    }
    xhr.onerror = () =>
      reject(new CheckError("The service could not be reached. Please check your internet connection and try again."));
    xhr.onload = () => {
      let parsed: unknown = null;
      try {
        parsed = JSON.parse(xhr.responseText);
      } catch {
        // fall through to the generic message
      }
      if (xhr.status < 200 || xhr.status >= 300) {
        const message = (parsed as { error?: { message?: string } } | null)?.error?.message;
        reject(new CheckError(message ?? "An unexpected error occurred. Please try again."));
      } else {
        resolve(parsed as Report);
      }
    };
    xhr.send(body);
  });
}

/** Check a file. Only its type is sent, never its name. */
export function checkFile(file: File, onProgress?: OnProgress): Promise<Report> {
  const type = fileType(file.name);
  if (!type) return Promise.reject(new CheckError("Upload a Word (.docx), PDF or text file."));
  if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
    return Promise.reject(new CheckError(`The file is too big. The limit is ${MAX_UPLOAD_MB} MB. ${PASTE_TIP}`));
  }
  if (file.size === 0) return Promise.reject(new CheckError("The file is empty."));
  return post(`/check/file?type=${type}`, file, "application/octet-stream", onProgress);
}

export function checkText(text: string): Promise<Report> {
  if (!text.trim()) return Promise.reject(new CheckError("Paste the text of your document."));
  if (text.length > MAX_TEXT_CHARS) {
    return Promise.reject(
      new CheckError(`The text is too long. The limit is ${MAX_TEXT_CHARS.toLocaleString()} characters.`),
    );
  }
  return post("/check/text", JSON.stringify({ text }), "application/json");
}
