import { useEffect, useState } from "react";
import { CheckError, checkFile, checkText, type Report } from "./api";
import { checking, errors } from "./copy";
import { Page } from "./components/Layout";
import { Results } from "./components/Results";
import { Upload } from "./components/Upload";
import { HowItWorks, Privacy } from "./pages/Info";
import { Landing } from "./pages/Landing";

type State =
  | { phase: "idle" }
  | { phase: "checking"; sent?: number } // sent: share of a file uploaded, 0 to 1
  | { phase: "done"; report: Report }
  | { phase: "error"; message: string };

function useRoute(): string {
  const [route, setRoute] = useState(window.location.hash);
  useEffect(() => {
    const update = () => { setRoute(window.location.hash); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  return route;
}

export function App() {
  const route = useRoute();
  // Results live only in memory: a reload or close forgets them.
  const [state, setState] = useState<State>({ phase: "idle" });

  // Only show the bar for uploads still under way; a fast one goes straight to "Checking".
  const onProgress = (sent: number) =>
    setState((s) => (s.phase === "checking" ? { phase: "checking", sent } : s));

  async function run(check: () => Promise<Report>) {
    setState({ phase: "checking" });
    window.scrollTo(0, 0);
    try {
      setState({ phase: "done", report: await check() });
    } catch (err) {
      const message = err instanceof CheckError ? err.message : "An unexpected error occurred. Please try again.";
      setState({ phase: "error", message });
    }
  }

  const reset = () => { setState({ phase: "idle" }); window.scrollTo(0, 0); };

  if (route === "#/how") return <Page tone="dark"><HowItWorks /></Page>;
  if (route === "#/privacy") return <Page tone="dark"><Privacy /></Page>;
  if (route !== "#/check") return <Page tone="dark"><Landing /></Page>;

  return (
    <Page>
      {state.phase === "idle" && (
        <Upload onFile={(file) => run(() => checkFile(file, onProgress))} onText={(text) => run(() => checkText(text))} />
      )}
      {state.phase === "checking" && (
        <section className="status glass" role="status" aria-live="polite">
          <div className="spinner" aria-hidden="true" />
          {state.sent !== undefined && state.sent < 1 ? (
            <>
              <h1>{checking.uploading(Math.round(state.sent * 100))}</h1>
              <div className="progress" role="progressbar" aria-valuemin={0} aria-valuemax={100}
                aria-valuenow={Math.round(state.sent * 100)}>
                <span style={{ width: `${state.sent * 100}%` }} />
              </div>
              <p className="muted">{checking.uploadingDetail}</p>
            </>
          ) : (
            <>
              <h1>{checking.title}</h1>
              <p className="muted">{checking.detail}</p>
            </>
          )}
        </section>
      )}
      {state.phase === "error" && (
        <section className="status glass" role="alert">
          <h1>{errors.title}</h1>
          <p>{state.message}</p>
          <button type="button" className="button lime" onClick={reset}>{errors.retry}</button>
        </section>
      )}
      {state.phase === "done" && <Results report={state.report} onReset={reset} onRecheck={(text) => run(() => checkText(text))} />}
    </Page>
  );
}
