# Site text


Clear, impactful, and trustworthy website copy—structured page by page to instantly engage visitors and build confidence.


**How to rewrite:**
- Edit the **Text** column directly in this file. When you're done, I'll put your wording into the code.
- The **Key** column is where each line lives in `web/src/copy.ts`. Leave it as is.
- Text in `{curly braces}` is filled in automatically, for example `{n}` is a number.
- Lines marked *(other file)* aren't in `copy.ts`; their location is given.


**Core Messaging Principles:**
- Clear & Direct: Plain language that builds trust immediately without confusing legal jargon.
- High Impact: Focus on protecting users, saving time, and ensuring total accuracy before filing.


---


## Every page


### Header and footer


| Where | Text | Key |
|---|---|---|
| Site name (header, footer) | ProseAI | `SITE_NAME` |
| Header link | How it works | `footer.how` |
| Header link | Privacy | `footer.privacy` |
| Header button | Check document | `nav.cta` |
| Footer line | This tool checks citations. It is not legal advice. | `footer.notAdvice` |
| Footer line | Alaska law as of {August 2026}. | `footer.lawAsOf`, date in `LAW_AS_OF` |
| Footer links | How it works · Privacy | `footer.how`, `footer.privacy` |


### Search engines and link previews *(other file: `web/index.html`)*


| Where | Text |
|---|---|
| Browser tab title | ProseAI · Alaska Citation Check |
| Description shown in search results | Instantly verify legal citations in your Alaska family court documents. Protect your case by catching incorrect quotes and invalid citations before filing. |


---


## 1. Landing page (`#/`)


### Hero


| Where | Text | Key |
|---|---|---|
| Small label above headline | Confidential • Alaska Family Court | `landing.eyebrow` |
| Headline, line 1 (white) | File with confidence | `landing.title[0]` |
| Headline, line 2 (lime) | Catch citation errors in seconds | `landing.title[1]` |
| Paragraph | AI and manual drafting can introduce faulty case law or altered quotes. Instantly verify your custody, divorce, or support papers against Alaska statutes, court rules and cases before you submit them. | `landing.lead` |
| Main button | Check my document | `landing.cta` |
| Second button | How it works | `landing.secondary` |
| Glass badge | Checked against Alaska law | `landing.badge` |


### Scroll preview (the sample results screen that sharpens as you scroll)


| Where | Text | Key |
|---|---|---|
| Sample verdict | 3 problems found | `landing.mock.verdict` |
| Sample card 1 | Not found / AS 25.24.946 | `landing.mock.cards[0]` |
| Sample card 2 | Wrong citation number / Doe v. Roe, 123 P.3d 456 | `landing.mock.cards[1]` |
| Sample card 3 | Quote doesn't match the law / "… ~~may~~ shall consider …" | `landing.mock.cards[2]` |
| Sample document, paragraph 1 | Custody is decided in the best interests of the child under **AS 25.24.946**. The court **"may consider the child's preference"** when the child is old enough. | *(other file: `web/src/pages/Landing.tsx`)* |
| Sample document, paragraph 2 | In **Doe v. Roe, 123 P.3d 456**, the supreme court held that shared custody requires parents who can cooperate. | *(other file: `web/src/pages/Landing.tsx`)* |
| Heading under the preview | See every problem, right on the page. | `landing.showcaseTitle` |
| Paragraph under the preview | Problems are highlighted in your own document, with the real law beside them. | `landing.showcaseLead` |


**Bold** marks the highlighted parts. The sample is made up for illustration.


### What it catches


| Where | Text | Key |
|---|---|---|
| Section heading | What it catches | `landing.catchesTitle` |
| Card 01 title | Made-up cases and laws | `landing.catches[0].title` |
| Card 01 text | Citations that don't exist in Alaska law. | `landing.catches[0].text` |
| Card 01 example | Smith v. Jones, 512 P.3d 88 | `landing.catches[0].example` |
| Card 02 title | Wrong citation numbers | `landing.catches[1].title` |
| Card 02 text | Real cases with the wrong number, and the right one to copy. | `landing.catches[1].text` |
| Card 02 example | 123 P.3d 456 → 141 P.3d 719 | `landing.catches[1].example` |
| Card 03 title | Changed quotes | `landing.catches[2].title` |
| Card 03 text | Quoted law with words added, swapped or left out. | `landing.catches[2].text` |
| Card 03 example | "shall decide" → "may decide" | `landing.catches[2].example` |


### Lime stats band


| Where | Text | Key |
|---|---|---|
| Stat 1 | **103/103** test documents with bad citations caught | `landing.stats[0]` |
| Stat 2 | **Seconds** to check a full filing | `landing.stats[1]` |
| Stat 3 | **0** documents ever saved | `landing.stats[2]` |


### Steps


| Where | Text | Key |
|---|---|---|
| Section heading | Three steps. | `landing.stepsTitle` |
| Step 1 | **Upload**: A Word file, a PDF or pasted text. | `landing.steps[0]` |
| Step 2 | **We check**: Every statute, rule, case and quote, against Alaska law. | `landing.steps[1]` |
| Step 3 | **You fix**: See each problem in your document, with the real law beside it. | `landing.steps[2]` |


### Privacy card


| Where | Text | Key |
|---|---|---|
| Heading | Your legal papers stay private. | `landing.privacyTitle` |
| Point 1 | Your document is never saved. | `landing.privacy[0]` |
| Point 2 | We never see your file's name. | `landing.privacy[1]` |
| Point 3 | No ads, no tracking. | `landing.privacy[2]` |
| Link | Read our privacy promise | `landing.privacyLink` |


### Closing section and floating button


| Where | Text | Key |
|---|---|---|
| Heading | Ready when you are. | `landing.finalTitle` |
| Paragraph | It takes seconds. | `landing.finalLead` |
| Button | Check my document | `landing.cta` |
| Floating pill text | Confidential. Fast. | `landing.pill` |
| Floating pill button | Check now | `landing.pillCta` |


---


## 2. Checker (`#/check`)


### Upload


| Where | Text | Key |
|---|---|---|
| Headline | Verify your court document in seconds. | `home.title` |
| Paragraph | Catch invalid statutes, misquoted passages, and non-existent cases automatically before submitting your Alaska family law filing. | `home.lead` |
| Drop area | Drop your document here | `home.drop` |
| Button | Choose a file | `home.choose` |
| Small print | Word, PDF or text · up to 25 MB | `home.types` |
| Link (upload mode) | Paste text instead | `home.pasteToggle` |
| Link (paste mode) | Upload a file instead | `home.fileToggle` |
| Text box placeholder | Paste the text of your court papers here. | `home.pastePlaceholder` |
| Text box label (screen readers only) | Paste your document | `home.pasteLabel` |
| Button (paste mode) | Check | `home.check` |
| Three ticks | Confidential · Results in Seconds · Files Never Saved | `home.trust` |


### While checking


| Where | Text | Key |
|---|---|---|
| Heading while a file uploads | Uploading… {n}% | `checking.uploading` |
| Paragraph while a file uploads | Large files can take a minute on a slow connection. Pasting the text is faster. | `checking.uploadingDetail` |
| Heading | Checking your document… | `checking.title` |
| Paragraph | Looking up every citation and quote in Alaska law. | `checking.detail` |


### Results: verdict (one of three)


| When | Heading | Paragraph | Key |
|---|---|---|---|
| Problems found | {n} problem(s) found | We checked {n} citations and {n} quotes. | `verdictTitle`, `verdictDetail` |
| No problems | No problems found | We checked {n} citations and {n} quotes. Each one we could check exists, and quoted law matches. | `verdictTitle`, `verdictDetail` |
| Nothing to check | No Alaska citations found | We check Alaska family-law statutes, court rules and cases. Nothing in this document matched. | `verdictTitle`, `verdictDetail` |


### Results: everything else


| Where | Text | Key |
|---|---|---|
| Note under the verdict | This checks that cited law exists and is quoted correctly. It doesn't check whether the law supports your case. | `results.scopeNote` |
| Button | Check another document | `results.again` |
| Button | Print or save as PDF | `results.print` |
| Collapsed section | Worded differently from the law | `results.reviewTitle` |
| Its explanation | These words look copied from the law, with some changes. Without quotation marks, this is usually fine. | `results.reviewNote` |
| Collapsed section | Couldn't check | `results.infoTitle` |
| Collapsed section | Found in Alaska law | `results.okTitle` |
| Document heading | Your document · {n} marks | `results.documentTitle`, `results.mark(s)` |
| Card link | Show in document | `results.showInDocument` |
| Card note | Appears {n} times | `results.appears` |
| Copy button (correct case citation) | Copy | `results.copy` |
| Copy button (quote) | Copy the law's wording | `results.copyLaw` |
| After copying | Copied | `results.copied` |
| Comparison label | Your document | `results.yourDocument` |
| Comparison label | The law says ({citation}) | `results.lawSays` |
| Legend: red words | not in the law | `results.added` |
| Legend: green words | left out | `results.missing` |
| Help box heading | Need help with your case? | `results.helpTitle` |
| Help box text | The Alaska Court System's Family Law Self-Help Center has free forms and guidance. | `results.helpText` |
| Help box link | Family Law Self-Help Center | `results.helpLink` |


### Results: card labels and explanations


| Label (`STATUS_LABEL`) | Explanation (`explain()`) |
|---|---|
| Not found (a statute) | We couldn't find this law in Alaska's statutes. It may not exist. |
| Not found (a court rule) | We couldn't find this rule in the Alaska Civil or Evidence Rules. It may not exist. |
| Not found (a case) | We couldn't find this case among Alaska family-law decisions. It may not exist, or it may be outside what we check. |
| Wrong citation number | This case is real, but the citation number doesn't match. Alaska court records list it as: *(the correct citation follows)* |
| Quote doesn't match the law | The words in quotation marks don't match the law. |
| Changes what the law says | This looks copied from the law, but it {reason}, which changes what the law says. *({reason} is one of: leaves out “not”, adds “all”, changes “shall” to “may”, changes a number…)* |
| Worded differently | *(no explanation; the section explanation covers it)* |
| Couldn't check (a quote) | We couldn't find where this quote comes from, so we didn't check it. |
| Couldn't check (a citation) | This is outside Alaska family law, so we didn't check it. |
| Found | *(list only, no explanation)* |


### Error screen


| Where | Text | Key |
|---|---|---|
| Heading | We couldn't check this document | `errors.title` |
| Button | Try again | `errors.retry` |
| Message | *(one of the messages under [Error messages](#error-messages))* | |


---


## 3. How it works (`#/how`)


| Where | Text | Key |
|---|---|---|
| Small label | How it works | `howPage.eyebrow` |
| Headline, line 1 (white) | From upload | `howPage.title[0]` |
| Headline, line 2 (lime) | to answer in seconds | `howPage.title[1]` |
| Paragraph | Here's what happens to your papers, and what you'll see. | `howPage.lead` |
| Section heading | Three steps | `howPage.stepsTitle` |
| Step 1 | **Upload your papers**: Drop in a Word file or PDF, or paste the text. Up to 25 MB. | `howPage.steps[0]` |
| Step 2 | **We look up every citation**: Each statute, court rule and case is checked against Alaska law. | `howPage.steps[1]` |
| Step 3 | **We compare every quote**: Quoted law is compared word by word with the real text. | `howPage.steps[2]` |
| Section heading | What you'll see | `howPage.seeTitle` |
| Card (red) | **Not found**: The law or case isn't in Alaska law. It may be made up. | `howPage.see[0]` |
| Card (red) | **Wrong citation number**: The case is real, but its number is wrong. We show the right one. | `howPage.see[1]` |
| Card (red) | **Quote doesn't match**: Words in quotation marks differ from the law. We show both. | `howPage.see[2]` |
| Card (red) | **Changes what the law says**: Copied law with a change that alters the rule, like a dropped “not”. | `howPage.see[3]` |
| Card (amber) | **Worded differently**: Copied wording with small changes. Usually fine. | `howPage.see[4]` |
| Card (grey) | **Couldn't check**: Outside Alaska family law, so not checked. | `howPage.see[5]` |
| Card heading | What it covers | `howPage.coverTitle` |
| Card text | Alaska family law, as of {August 2026}. | `howPage.coverLead` |
| Chips | Alaska Statutes Title 25 · Domestic violence: AS 18.65 and 18.66 · Alaska Civil Rules · Alaska Evidence Rules · Alaska family-law court decisions | `howPage.cover` |
| Lime band heading | How well it works | `howPage.accuracyTitle` |
| Lime band text | We tested it on 200 sample family-court documents. | `howPage.accuracyLead` |
| Stat 1 | **103/103** documents with bad citations flagged | `howPage.accuracy[0]` |
| Stat 2 | **2/97** clean documents flagged by mistake | `howPage.accuracy[1]` |
| Note under stats | Changed words inside quotation marks are flagged in red. Law copied without quotation marks is flagged in red when a change alters the rule, like a dropped “not” or “shall” turned into “may”. Smaller rewording shows under “Worded differently.” | `howPage.accuracyNote` |
| Card heading | What it doesn't do | `howPage.limitsTitle` |
| ✕ list | Check whether the law supports your argument. · Check law from other states, or federal law. · Give legal advice. | `howPage.limits` |
| Card text + link | For help with your case, the Family Law Self-Help Center has free forms and guidance. **Family Law Self-Help Center ↗** | `howPage.helpText`, `results.helpLink` |
| Closing heading | Try it on your papers. | `howPage.finalTitle` |
| Closing button | Check my document | `howPage.cta` |


---


## 4. Privacy (`#/privacy`)


| Where | Text | Key |
|---|---|---|
| Small label | Privacy | `privacyPage.eyebrow` |
| Headline, line 1 (white) | Your case | `privacyPage.title[0]` |
| Headline, line 2 (lime) | stays yours | `privacyPage.title[1]` |
| Paragraph | Family court papers hold the most private details of your life. We built this to never keep them. | `privacyPage.lead` |
| Promise 1 | **Never saved**: Your document is checked in memory and thrown away right after. | `privacyPage.promises[0]` |
| Promise 2 | **No file name**: Only the file type (Word, PDF or text) is sent. Never its name. | `privacyPage.promises[1]` |
| Promise 3 | **No tracking**: No ads, no analytics. No outside fonts or scripts. | `privacyPage.promises[2]` |
| Promise 4 | **Gone when you leave**: Results disappear when you close or reload the page. | `privacyPage.promises[3]` |
| Section heading | What happens to your document | `privacyPage.flowTitle` |
| Flow 1 | **Your device**: You choose a file. | `privacyPage.flow[0]` |
| Flow 2 | **Our checker**: Read in memory. Never written to disk. | `privacyPage.flow[1]` |
| Flow 3 | **Your results**: Sent back to your screen. | `privacyPage.flow[2]` |
| Flow 4 | **Deleted**: Nothing is kept. | `privacyPage.flow[3]` |
| Section heading | What our server writes down | `privacyPage.logsTitle` |
| Card "Logged" | File type and size · How long the check took · Whether problems were found | `privacyPage.logged` |
| Card "Never logged" | Any text from your document · Names, addresses or case details · Your file's name | `privacyPage.notLogged` |
| Note | To stop abuse, your internet address is held in memory for about 10 minutes to count checks. It's never written down. | `privacyPage.ipNote` |
| Closing heading | Check with peace of mind. | `privacyPage.finalTitle` |
| Closing button | Check my document | `privacyPage.cta` |


**The privacy page makes promises the code must keep.** If you change what it promises, tell me, so the code can be checked against the new wording. Today:
- "Never written down" holds only when the server runs with `--no-access-log`.
- "About 10 minutes" matches the rate limiter's setting.


---


## Error messages


These appear on the error screen. Some come from the browser before anything is sent, and some from the server.


| When | Text | Where |
|---|---|---|
| Wrong file type | Upload a Word (.docx), PDF or text file. | `web/src/api.ts`, `api/app.py`, `src/citation_extractor/check.py` |
| File over 25 MB | The file is too big. The limit is 25 MB. Open the file, copy all of its text, and choose “Paste text instead.” | `web/src/api.ts`, `api/app.py` |
| Empty file | The file is empty. | `web/src/api.ts`, `api/app.py` |
| Empty paste | Paste the text of your document. | `web/src/api.ts`, `api/app.py`, `check.py` |
| Pasted text too long | The text is too long. The limit is 200,000 characters. | `web/src/api.ts`, `api/app.py` |
| Uploaded file has too much text | This document is too long to check. The limit is about 100 pages (200,000 characters). Try checking it in parts. | `api/app.py` |
| Too many people checking at once | The checker is busy. Try again in a minute. | `api/app.py` |
| Can't reach the server | We couldn't reach the checker. Check your internet connection and try again. | `web/src/api.ts` |
| Broken Word file | Couldn't open this Word file. Try saving it again, or paste the text. | `check.py` |
| Broken PDF | Couldn't open this PDF. Paste the text instead. | `check.py` |
| Scanned PDF (no text) | This PDF has no readable text. It may be scanned. Paste the text instead. | `check.py` |
| Password-protected PDF | This PDF is password-protected. Remove the password or paste the text. | `check.py` |
| File with no text | This file has no text. | `check.py` |
| Text file in an odd encoding | Couldn't read this file. Paste the text instead. | `check.py` |
| Too many checks | Too many checks. Wait a few minutes and try again. | `api/app.py` |
| Server full | The checker is busy. Try again in a minute. | `api/app.py` |
| Took too long | This document took too long to check. Try a shorter one. | `api/app.py` |
| Server bug | Something went wrong on our side. Try again. | `api/app.py` |
| Anything else | Something went wrong. Try again. | `web/src/api.ts`, `web/src/App.tsx` |



