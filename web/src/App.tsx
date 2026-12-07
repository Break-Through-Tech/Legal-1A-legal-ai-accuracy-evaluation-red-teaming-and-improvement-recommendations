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
  | { phase: "checking" }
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

  async function run(check: () => Promise<Report>) {
    setState({ phase: "checking" });
    window.scrollTo(0, 0);
    try {
      setState({ phase: "done", report: await check() });
    } catch (err) {
      const message = err instanceof CheckError ? err.message : "Something went wrong. Try again.";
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
        <Upload onFile={(file) => run(() => checkFile(file))} onText={(text) => run(() => checkText(text))} />
      )}
      {state.phase === "checking" && (
        <section className="status glass" role="status" aria-live="polite">
          <div className="spinner" aria-hidden="true" />
          <h1>{checking.title}</h1>
          <p className="muted">{checking.detail}</p>
        </section>
      )}
      {state.phase === "error" && (
        <section className="status glass" role="alert">
          <h1>{errors.title}</h1>
          <p>{state.message}</p>
          <button type="button" className="button lime" onClick={reset}>{errors.retry}</button>
        </section>
      )}
      {state.phase === "done" && <Results report={state.report} onReset={reset} />}
    </Page>
  );
}
