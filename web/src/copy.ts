// Every sentence the site shows, in one place. Plain language, about an
// 8th-grade reading level. Describe what the law says; never tell the user
// what to file (that would be legal advice).

import type { Finding, Report, Status } from "./api";
import { plural } from "./report";

export const SITE_NAME = "Alaska Citation Check";
export const LAW_AS_OF = "August 2026";
export const SELF_HELP_URL = "https://courts.alaska.gov/shc/family/index.htm";

export const nav = {
  cta: "Check a document",
};

export const landing = {
  eyebrow: "Free for Alaska family court",
  title: ["Catch bad law", "before the judge does."],
  lead: "AI can make up cases and change quotes. Check your custody, divorce or support papers in seconds.",
  cta: "Check my document",
  secondary: "How it works",
  badge: "Checks every citation against Alaska law",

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

  stepsTitle: "Three steps. No sign-up.",
  steps: [
    { title: "Upload", text: "A Word file, a PDF or pasted text." },
    { title: "We check", text: "Every statute, rule, case and quote, against Alaska law." },
    { title: "You fix", text: "See each problem in your document, with the real law beside it." },
  ],

  privacyTitle: "Your case stays yours.",
  privacy: [
    "Your document is never saved.",
    "We never see your file's name.",
    "No account, no ads, no tracking.",
  ],

  finalTitle: "Ready when you are.",
  finalLead: "It's free, and it takes seconds.",
  pill: "Free. Private. Seconds.",
  pillCta: "Check now",
};

export const home = {
  title: "Check your court papers.",
  lead: "Find made-up cases, wrong citations and changed quotes. For Alaska family law.",
  drop: "Drop your document here",
  choose: "Choose a file",
  types: "Word, PDF or text · up to 5 MB",
  pasteToggle: "Paste text instead",
  fileToggle: "Upload a file instead",
  pasteLabel: "Paste your document",
  pastePlaceholder: "Paste the text of your court papers here.",
  check: "Check",
  trust: ["Free", "No sign-up", "Your document is never saved"],
};

export const checking = {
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
  copyLaw: "Copy the law's wording",
  copied: "Copied",
  yourDocument: "Your document",
  lawSays: "The law says",
  added: "not in the law",
  missing: "left out",
};

export const STATUS_LABEL: Record<Status, string> = {
  not_found: "Not found",
  wrong_number: "Wrong citation number",
  quote_changed: "Quote doesn't match the law",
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
