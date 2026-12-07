// Every sentence the site shows, in one place. Plain language, about an
// 8th-grade reading level. Describe what the law says; never tell the user
// what to file (that would be legal advice).

import type { Finding, Report, Status } from "./api";
import { plural } from "./report";

export const SITE_NAME = "ProseAI";
export const LAW_AS_OF = "August 2026";
export const SELF_HELP_URL = "https://courts.alaska.gov/shc/family/index.htm";

export const nav = {
  cta: "Check document",
};

export const landing = {
  eyebrow: "Confidential • Alaska Family Court",
  title: ["File with confidence", "Catch citation errors in seconds"],
  lead: "AI and manual drafting can introduce faulty case law or altered quotes. Instantly verify your custody, divorce, or support papers against Alaska statutes, court rules and cases before you submit them.",
  cta: "Check my document",
  secondary: "How it works",
  badge: "Checked against Alaska law",

  showcaseTitle: "See every problem, right on the page.",
  showcaseLead: "Problems are highlighted in your own document, with the real law beside them.",

  catchesTitle: "What it catches",
  catches: [
    {
      title: "Made-up cases and laws",
      text: "Citations that don't exist in Alaska law.",
      example: "Smith v. Jones, 512 P.3d 88",
    },
    {
      title: "Wrong citation numbers",
      text: "Real cases with the wrong number, and the right one to copy.",
      example: "123 P.3d 456 → 141 P.3d 719",
    },
    {
      title: "Changed quotes",
      text: "Quoted law with words added, swapped or left out.",
      example: "“shall decide” → “may decide”",
    },
  ],

  stats: [
    { value: "103/103", label: "test documents with bad citations caught" },
    { value: "Seconds", label: "to check a full filing" },
    { value: "0", label: "documents ever saved" },
  ],

  stepsTitle: "Three steps.",
  steps: [
    { title: "Upload", text: "A Word file, a PDF or pasted text." },
    { title: "We check", text: "Every statute, rule, case and quote, against Alaska law." },
    { title: "You fix", text: "See each problem in your document, with the real law beside it." },
  ],

  privacyTitle: "Your legal papers stay private.",
  privacy: [
    "Your document is never saved.",
    "We never see your file's name.",
    "No ads, no tracking.",
  ],

  privacyLink: "Read our privacy promise",

  finalTitle: "Ready when you are.",
  finalLead: "It takes seconds.",
  pill: "Confidential. Fast.",
  pillCta: "Check now",

  // The sample results screen in the scroll preview (made-up example).
  mock: {
    verdict: "3 problems found",
    cards: [
      { label: "Not found", cite: "AS 25.24.946" },
      { label: "Wrong citation number", cite: "Doe v. Roe, 123 P.3d 456" },
      { label: "Quote doesn't match the law", cite: "" }, // shows: "… may shall consider …"
    ],
  },
};

export const howPage = {
  eyebrow: "How it works",
  title: ["From upload", "to answer in seconds"],
  lead: "Here's what happens to your papers, and what you'll see.",

  stepsTitle: "Three steps",
  steps: [
    {
      title: "Upload your papers",
      text: "Drop in a Word file or PDF, or paste the text. Up to 25 MB.",
    },
    {
      title: "We look up every citation",
      text: "Each statute, court rule and case is checked against Alaska law.",
    },
    {
      title: "We compare every quote",
      text: "Quoted law is compared word by word with the real text.",
    },
  ],

  seeTitle: "What you'll see",
  see: [
    { tone: "problem", label: "Not found", text: "The law or case isn't in Alaska law. It may be made up." },
    { tone: "problem", label: "Wrong citation number", text: "The case is real, but its number is wrong. We show the right one." },
    { tone: "problem", label: "Quote doesn't match", text: "Words in quotation marks differ from the law. We show both." },
    { tone: "problem", label: "Changes what the law says", text: "Copied law with a change that alters the rule, like a dropped “not”." },
    { tone: "review", label: "Worded differently", text: "Copied wording with small changes. Usually fine." },
    { tone: "info", label: "Couldn't check", text: "Outside Alaska family law, so not checked." },
  ],

  coverTitle: "What it covers",
  coverLead: `Alaska family law, as of ${LAW_AS_OF}.`,
  cover: [
    "Alaska Statutes Title 25",
    "Domestic violence: AS 18.65 and 18.66",
    "Alaska Civil Rules",
    "Alaska Evidence Rules",
    "Alaska family-law court decisions",
  ],

  accuracyTitle: "How well it works",
  accuracyLead: "We tested it on 200 sample family-court documents.",
  accuracy: [
    { value: "103/103", label: "documents with bad citations flagged" },
    { value: "2/97", label: "clean documents flagged by mistake" },
  ],
  accuracyNote: "Changed words inside quotation marks are flagged in red. Law copied without quotation marks is flagged in red when a change alters the rule, like a dropped “not” or “shall” turned into “may”. Smaller rewording shows under “Worded differently.”",

  limitsTitle: "What it doesn't do",
  limits: [
    "Check whether the law supports your argument.",
    "Check law from other states, or federal law.",
    "Give legal advice.",
  ],
  helpText: "For help with your case, the Family Law Self-Help Center has free forms and guidance.",

  finalTitle: "Try it on your papers.",
  cta: "Check my document",
};

export const privacyPage = {
  eyebrow: "Privacy",
  title: ["Your case", "stays yours"],
  lead: "Family court papers hold the most private details of your life. We built this to never keep them.",

  promises: [
    { title: "Never saved", text: "Your document is checked in memory and thrown away right after." },
    { title: "No file name", text: "Only the file type (Word, PDF or text) is sent. Never its name." },
    { title: "No tracking", text: "No ads, no analytics. No outside fonts or scripts." },
    { title: "Gone when you leave", text: "Results disappear when you close or reload the page." },
  ],

  flowTitle: "What happens to your document",
  flow: [
    { title: "Your device", text: "You choose a file." },
    { title: "Our checker", text: "Read in memory. Never written to disk." },
    { title: "Your results", text: "Sent back to your screen." },
    { title: "Deleted", text: "Nothing is kept." },
  ],

  logsTitle: "What our server writes down",
  logged: {
    title: "Logged",
    items: ["File type and size", "How long the check took", "Whether problems were found"],
  },
  notLogged: {
    title: "Never logged",
    items: ["Any text from your document", "Names, addresses or case details", "Your file's name"],
  },
  ipNote: "To stop abuse, your internet address is held in memory for about 10 minutes to count checks. It's never written down.",

  finalTitle: "Check with peace of mind.",
  cta: "Check my document",
};

export const home = {
  title: "Verify your court document in seconds.",
  lead: "Catch invalid statutes, misquoted passages, and non-existent cases automatically before submitting your Alaska family law filing.",
  drop: "Drop your document here",
  choose: "Choose a file",
  types: "Word, PDF or text · up to 25 MB",
  pasteToggle: "Paste text instead",
  fileToggle: "Upload a file instead",
  pasteLabel: "Paste your document",
  pastePlaceholder: "Paste the text of your court papers here.",
  check: "Check",
  trust: ["Confidential", "Results in Seconds", "Files Never Saved"],
};

export const checking = {
  uploading: (percent: number) => `Uploading… ${percent}%`,
  uploadingDetail: "Large files can take a minute on a slow connection. Pasting the text is faster.",
  title: "Checking your document…",
  detail: "Looking up every citation and quote in Alaska law.",
};

export function verdictTitle(report: Report): string {
  const { verdict, problems } = report.summary;
  if (verdict === "problems") return `${plural(problems, "problem", "problems")} found`;
  if (verdict === "clear") return "No problems found";
  return "No Alaska citations found";
}

export function verdictDetail(report: Report): string {
  const { verdict, citations_checked, quotes_checked } = report.summary;
  const checked = `We checked ${plural(citations_checked, "citation", "citations")}` +
    (quotes_checked ? ` and ${plural(quotes_checked, "quote", "quotes")}.` : ".");
  if (verdict === "nothing_found") {
    return "We check Alaska family-law statutes, court rules and cases. Nothing in this document matched.";
  }
  if (verdict === "clear") {
    return `${checked} Each one we could check exists, and quoted law matches.`;
  }
  return checked;
}

export const results = {
  scopeNote: "This checks that cited law exists and is quoted correctly. It doesn't check whether the law supports your case.",
  reviewTitle: "Worded differently from the law",
  reviewNote: "These words look copied from the law, with some changes. Without quotation marks, this is usually fine.",
  infoTitle: "Couldn't check",
  okTitle: "Found in Alaska law",
  documentTitle: "Your document",
  again: "Check another document",
  print: "Print or save as PDF",
  helpTitle: "Need help with your case?",
  helpText: "The Alaska Court System's Family Law Self-Help Center has free forms and guidance.",
  helpLink: "Family Law Self-Help Center",
  showInDocument: "Show in document",
  appears: (n: number) => `Appears ${n} times`,
  copy: "Copy",
  copyLaw: "Copy the law's wording",
  copied: "Copied",
  yourDocument: "Your document",
  lawSays: "The law says",
  added: "not in the law",
  missing: "left out",
  mark: "mark",
  marks: "marks",
};

export const STATUS_LABEL: Record<Status, string> = {
  not_found: "Not found",
  wrong_number: "Wrong citation number",
  quote_changed: "Quote doesn't match the law",
  meaning_changed: "Changes what the law says",
  possibly_changed: "Worded differently",
  cannot_check: "Couldn't check",
  verified: "Found",
};

/** One or two sentences explaining a finding. */
export function explain(f: Finding): string {
  switch (f.status) {
    case "not_found":
      if (f.kind === "statute") return "We couldn't find this law in Alaska's statutes. It may not exist.";
      if (f.kind === "rule") return "We couldn't find this rule in the Alaska Civil or Evidence Rules. It may not exist.";
      return "We couldn't find this case among Alaska family-law decisions. It may not exist, or it may be outside what we check.";
    case "wrong_number":
      return "This case is real, but the citation number doesn't match. Alaska court records list it as:";
    case "quote_changed":
      return "The words in quotation marks don't match the law.";
    case "meaning_changed":
      return `This looks copied from the law, but it ${f.reason ?? "changes a key word"}, which changes what the law says.`;
    case "possibly_changed":
      return ""; // the section note already explains these
    case "cannot_check":
      if (f.kind === "quote") return "We couldn't find where this quote comes from, so we didn't check it.";
      return "This is outside Alaska family law, so we didn't check it.";
    default:
      return "";
  }
}

export const errors = {
  title: "We couldn't check this document",
  retry: "Try again",
};

export const footer = {
  notAdvice: "This tool checks citations. It is not legal advice.",
  lawAsOf: `Alaska law as of ${LAW_AS_OF}.`,
  privacy: "Privacy",
  how: "How it works",
};
