# Alaska Citation Check: website

The page people use to check their family-court papers. It sends the document to the API in `api/` and shows the report.

## Run locally

Start the API first (from the repository root, see `api/README.md`):

```
python -m uvicorn api.app:app --port 8000 --no-access-log
```

Then the site (first time only: `npm install --prefix web`):

```
npm --prefix web run dev
```

Open http://localhost:5173. If PowerShell blocks `npm`, use `npm.cmd`.

The site expects the API at `http://localhost:8000`. To use another address, copy `.env.example` to `.env.local` and change `VITE_API_URL`.

## Commands

| | |
|---|---|
| `npm run dev` | dev server with reload |
| `npm test` | unit tests (`src/report.test.ts`) |
| `npm run build` | type-check and build static files into `dist/` |

## Where things are

| File | What |
|---|---|
| `src/copy.ts` | **every sentence the site shows**. Change wording here, and translate from here later. |
| `src/api.ts` | calls the API; types for the report |
| `src/report.ts` | grouping findings and splitting paragraphs into highlights (tested) |
| `src/pages/Landing.tsx` | the splash page at `#/` |
| `src/effects.ts` | scroll effects: reveal on scroll, blur-into-focus preview, floating button |
| `src/components/Upload.tsx` | the checker at `#/check`: drop a file or paste text |
| `src/components/Results.tsx` | verdict, issue cards, highlighted document |
| `src/pages/Info.tsx` | How it works, Privacy |
| `src/styles.css` | all styles, including the print layout |

## Choices to keep

- **Plain words, no legal advice.** Cards say what the law says, never what to file.
- **Only red problems decide the verdict.** "Worded differently" items are collapsed, because most are paraphrase.
- **Privacy.**
  - Only the file type is sent, never the name.
  - Results live in memory, so reload forgets them.
  - No analytics, outside fonts or scripts.
- **Look.**
  - Break Through Tech palette: navy `#002D45`, lime `#C1F400`, teal `#064D73`.
  - Slanted parallelogram buttons and shapes.
  - Frosted glass over soft color glows.
  - Montserrat font, bundled with the site rather than loaded from Google.
- **Motion respects the device setting.** With "reduce motion" on, nothing moves or blurs; content just appears.
- **Color always comes with an icon and a word**, for color-blind users and printing.
- **Hash links** (`#/how`, `#/privacy`), so the built `dist/` folder works on any static host without server settings.
