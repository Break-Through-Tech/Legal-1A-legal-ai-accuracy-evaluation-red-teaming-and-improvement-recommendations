// Every sentence the site shows, in one place. Business-professional tone in
// plain language (no slang, no contractions), readable by a self-represented
// litigant. Describe what the law says; never tell the user what to file
// (that would be legal advice).

import type { Finding, Report, Status } from "./api";
import { plural } from "./report";

export const SITE_NAME = "ProseAI";
export const LAW_AS_OF = "August 2026";
export const SELF_HELP_URL = "https://courts.alaska.gov/shc/family/index.htm";
/** Linked to SELF_HELP_URL wherever it appears. */
export const SELF_HELP_NAME = "Alaska Court System's Family Law Self-Help Center";

export const nav = {
  cta: "Check document",
};

export const landing = {
  eyebrow: "Confidential • Alaska Family Court",
  title: ["File with confidence", "Verify citations in seconds"],
  lead: "AI tools and manual drafting can introduce invalid case law and altered quotations. Verify your custody, divorce or support filing against Alaska statutes, court rules and case law before you submit it.",
  cta: "Check a document",
  secondary: "How it works",
  badge: "Checked against Alaska law",

  showcaseTitle: "Every issue, highlighted in your document",
  showcaseLead: "Each issue is marked where it appears, alongside the text of the law.",

  catchesTitle: "What ProseAI detects",
  catches: [
    {
      title: "Nonexistent citations",
      text: "Statutes, rules and cases that do not exist in Alaska law.",
      example: "Smith v. Jones, 512 P.3d 88",
    },
    {
      title: "Incorrect citation numbers",
      text: "Real cases cited with the wrong number, with the correct citation provided.",
      example: "123 P.3d 456 → 141 P.3d 719",
    },
    {
      title: "Altered quotations",
      text: "Quoted law with words added, substituted or omitted.",
      example: "“shall decide” → “may decide”",
    },
  ],

  stats: [
    { value: "103/103", label: "test documents with citation errors detected" },
    { value: "Seconds", label: "to review a complete filing" },
    { value: "0", label: "documents retained" },
  ],

  stepsTitle: "A three-step process",
  steps: [
    { title: "Upload", text: "Submit a Word file, a PDF or pasted text." },
    { title: "Verify", text: "Every statute, rule, case and quotation is checked against Alaska law." },
    { title: "Review", text: "Each issue is shown in your document, alongside the text of the law." },
  ],

  privacyTitle: "Your legal documents remain confidential",
  privacy: [
    "Documents are never stored.",
    "File names are never transmitted.",
    "No advertising or tracking.",
  ],

  privacyLink: "Read our privacy commitments",

  finalTitle: "Verify your filing before you submit it",
  finalLead: "Results in seconds.",
  pillCta: "Check now",

  // The sample results screen in the scroll preview (made-up example).
  mock: {
    verdict: "3 issues found",
    cards: [
      { label: "Not found", cite: "AS 25.24.946" },
      { label: "Incorrect citation number", cite: "Doe v. Roe, 123 P.3d 456" },
      { label: "Quotation does not match the law", cite: "" }, // shows: "… may shall consider …"
    ],
  },
};

export const howPage = {
  eyebrow: "How it works",
  title: ["From upload", "to results in seconds"],
  lead: "How your document is reviewed, and what the results show.",

  stepsTitle: "Three steps",
  steps: [
    {
      title: "Upload your document",
      text: "Submit a Word file or PDF, or paste the text. Up to 25 MB.",
    },
    {
      title: "Every citation is verified",
      text: "Each statute, court rule and case is checked against Alaska law.",
    },
    {
      title: "Every quotation is compared",
      text: "Quoted law is compared word for word with the source text.",
    },
  ],

  seeTitle: "Understanding your results",
  see: [
    { tone: "problem", label: "Not found", text: "The statute, rule or case does not appear in Alaska law and may be fabricated." },
    { tone: "problem", label: "Incorrect citation number", text: "The case exists, but its citation number is incorrect. The correct citation is provided." },
    { tone: "problem", label: "Quotation does not match", text: "Words in quotation marks differ from the law. Both versions are shown." },
    { tone: "problem", label: "Alters the meaning of the law", text: "Copied text with a change that alters the rule, such as an omitted “not”." },
    { tone: "review", label: "Worded differently", text: "Text that closely follows the law with minor changes. Typically acceptable." },
    { tone: "info", label: "Could not be checked", text: "Outside the scope of Alaska family law." },
  ],

  coverTitle: "Scope of coverage",
  coverLead: `Alaska family law, current as of ${LAW_AS_OF}.`,
  cover: [
    "Alaska Statutes Title 25",
    "Domestic violence: AS 18.65 and 18.66",
    "Alaska Civil Rules",
    "Alaska Evidence Rules",
    "Alaska family-law court decisions",
  ],

  accuracyTitle: "Accuracy",
  accuracyLead: "Tested on 200 sample family-court documents.",
  accuracy: [
    { value: "103/103", label: "documents with citation errors flagged" },
    { value: "2/97", label: "error-free documents flagged in error" },
  ],
  accuracyNote: "Altered wording inside quotation marks is flagged in red. Law copied without quotation marks is flagged in red when a change alters the rule, such as an omitted “not” or “shall” changed to “may”. Minor rewording is listed under “Worded differently.”",

  limitsTitle: "Limitations",
  limits: [
    "It does not evaluate whether the law supports your argument.",
    "It does not cover the law of other states or federal law.",
    "It does not provide legal advice.",
  ],
  help: ["For assistance with your case, the ", " offers free forms and guidance."],

  finalTitle: "Verify your filing",
  cta: "Check a document",
};

export const privacyPage = {
  eyebrow: "Privacy",
  title: ["Your information", "remains confidential"],
  lead: "Family court filings contain highly sensitive personal information. ProseAI is designed never to retain it.",

  promises: [
    { title: "Never stored", text: "Your document is processed in memory and discarded immediately afterward." },
    { title: "No file names", text: "Only the file type (Word, PDF or text) is transmitted, never the file name." },
    { title: "No tracking", text: "No advertising or analytics, and no third-party fonts or scripts." },
    { title: "Cleared when you leave", text: "Results are cleared when you close or reload the page." },
  ],

  flowTitle: "How your document is handled",
  flow: [
    { title: "Your device", text: "You select a file." },
    { title: "Verification", text: "Processed in memory and never written to disk." },
    { title: "Your results", text: "Returned to your screen." },
    { title: "Deleted", text: "Nothing is retained." },
  ],

  logsTitle: "What our server records",
  logged: {
    title: "Recorded",
    items: ["File type and size", "Processing time", "Whether issues were found"],
  },
  notLogged: {
    title: "Never recorded",
    items: ["Any text from your document", "Names, addresses or case details", "File names"],
  },
  ipNote: "To prevent abuse, your IP address is held in memory for approximately 10 minutes to count checks. It is never recorded.",

  finalTitle: "Verify your filing with confidence",
  cta: "Check a document",
};

export const home = {
  title: "Verify your court filing",
  lead: "Detect invalid statutes, misquoted passages and nonexistent cases before you submit your Alaska family law filing.",
  drop: "Drag and drop your document here",
  choose: "Select a file",
  types: "Word, PDF or text · up to 25 MB",
  pasteToggle: "Paste text instead",
  fileToggle: "Upload a file instead",
  pasteLabel: "Paste your document text",
  pastePlaceholder: "Paste the text of your court filing here.",
  check: "Check document",
  trust: ["Confidential", "Checked Against Alaska Law", "Transparent Findings"],
};

export const checking = {
  uploading: (percent: number) => `Uploading… ${percent}%`,
  uploadingDetail: "Large files may take up to a minute on slower connections. Pasting the text is faster.",
  title: "Checking your document…",
  detail: "Verifying each citation and quotation against Alaska law.",
};

export function verdictTitle(report: Report): string {
  const { verdict, problems } = report.summary;
  if (verdict === "problems") return `${plural(problems, "issue", "issues")} found`;
  if (verdict === "clear") return "No issues found";
  return "No Alaska citations found";
}

export function verdictDetail(report: Report): string {
  const { verdict, citations_checked, quotes_checked } = report.summary;
  const checked = `${plural(citations_checked, "citation", "citations")}` +
    (quotes_checked ? ` and ${plural(quotes_checked, "quotation", "quotations")}` : "") + " reviewed.";
  if (verdict === "nothing_found") {
    return "ProseAI reviews Alaska family-law statutes, court rules and cases. No matching citations were found in this document.";
  }
  if (verdict === "clear") {
    return `${checked} Every citation that could be verified exists, and all quoted law matches the source text.`;
  }
  return checked;
}

export const results = {
  scopeNote: "This review confirms that cited law exists and is quoted accurately. It does not assess whether the law supports your case.",
  reviewTitle: "Worded differently from the law",
  reviewNote: "This text appears to be copied from the law with minor changes. Without quotation marks, this is typically acceptable.",
  infoTitle: "Could not be checked",
  okTitle: "Verified in Alaska law",
  documentTitle: "Your document",
  again: "Check another document",
  print: "Print or save as PDF",
  helpTitle: "Need assistance with your case?",
  help: ["The ", " offers free forms and guidance."],
  showInDocument: "Show in document",
  accept: "Accept correction",
  useCitation: "Use this citation",
  editHere: "Edit in document",
  corrected: "Corrected",
  edited: "Edited",
  editDocument: "Edit document",
  doneEditing: "Done editing",
  editNote: "Edits stay on this page only and are cleared when you leave. Download the document to keep them.",
  changes: (n: number) => `${n} ${n === 1 ? "change" : "changes"} made`,
  recheck: "Check edited document",
  downloadWord: "Download Word (.docx)",
  downloadText: "Download text (.txt)",
  exportNote: "Downloads contain the text only. Formatting such as bold and headings is not preserved.",
  editLabel: (n: number) => `Paragraph ${n}`,
  appears: (n: number) => `Appears ${n} times`,
  copy: "Copy",
  copyLaw: "Copy the text of the law",
  copied: "Copied",
  yourDocument: "Your document",
  lawSays: "The law states",
  added: "not in the law",
  missing: "omitted",
  mark: "mark",
  marks: "marks",
};

export const STATUS_LABEL: Record<Status, string> = {
  not_found: "Not found",
  wrong_number: "Incorrect citation number",
  quote_changed: "Quotation does not match the law",
  meaning_changed: "Alters the meaning of the law",
  possibly_changed: "Worded differently",
  cannot_check: "Could not be checked",
  verified: "Verified",
};

/** One or two sentences explaining a finding. */
export function explain(f: Finding): string {
  switch (f.status) {
    case "not_found":
      if (f.kind === "statute") return "This statute was not found in the Alaska Statutes and may not exist.";
      if (f.kind === "rule") return "This rule was not found in the Alaska Civil or Evidence Rules and may not exist.";
      return "This case was not found among Alaska family-law decisions. It may not exist, or it may fall outside the scope of this review.";
    case "wrong_number":
      return "This case exists, but the citation number is incorrect. Alaska court records list it as:";
    case "quote_changed":
      return "The quoted text does not match the law.";
    case "meaning_changed":
      return `This text appears to be copied from the law, but it ${f.reason ?? "changes a key word"}, which alters the meaning of the law.`;
    case "possibly_changed":
      return ""; // the section note already explains these
    case "cannot_check":
      if (f.kind === "quote") return "The source of this quotation could not be identified, so it was not checked.";
      return "This falls outside Alaska family law and was not checked.";
    default:
      return "";
  }
}

export const errors = {
  title: "This document could not be checked",
  retry: "Try again",
};

export const footer = {
  notAdvice: "ProseAI verifies citations. It does not provide legal advice.",
  lawAsOf: `Alaska law current as of ${LAW_AS_OF}.`,
  privacy: "Privacy",
  how: "How it works",
};
