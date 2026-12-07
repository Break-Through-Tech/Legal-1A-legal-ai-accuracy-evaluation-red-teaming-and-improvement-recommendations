import { useRef, useState, type DragEvent } from "react";
import { FILE_TYPES } from "../api";
import { home } from "../copy";

interface Props {
  onFile: (file: File) => void;
  onText: (text: string) => void;
}

export function Upload({ onFile, onText }: Props) {
  const [mode, setMode] = useState<"file" | "paste">("file");
  const [dragging, setDragging] = useState(false);
  const [text, setText] = useState("");
  const input = useRef<HTMLInputElement>(null);

  function drop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files[0];
    if (file) onFile(file);
  }

  return (
    <section className="checker">
      <h1>{home.title}</h1>
      <p className="lead">{home.lead}</p>

      {mode === "file" ? (
        <div
          className={`dropzone glass${dragging ? " dragging" : ""}`}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={drop}
        >
          <svg aria-hidden="true" viewBox="0 0 24 24" width="28" height="28" className="dropzone-icon">
            <path d="M12 16V4m0 0l-4.5 4.5M12 4l4.5 4.5M4 15v3a2 2 0 002 2h12a2 2 0 002-2v-3"
              fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <p className="dropzone-title">{home.drop}</p>
          <button type="button" className="button lime" onClick={() => input.current?.click()}>
            {home.choose}
          </button>
          <p className="muted small">{home.types}</p>
          <input
            ref={input}
            type="file"
            hidden
            accept={FILE_TYPES.map((t) => `.${t}`).join(",")}
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = ""; // choosing the same file again still triggers a check
              if (file) onFile(file);
            }}
          />
        </div>
      ) : (
        <form
          className="paste glass"
          onSubmit={(e) => { e.preventDefault(); onText(text); }}
        >
          <label htmlFor="paste" className="sr-only">{home.pasteLabel}</label>
          <textarea
            id="paste"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={home.pastePlaceholder}
            rows={10}
            autoFocus
          />
          <button type="submit" className="button lime" disabled={!text.trim()}>{home.check}</button>
        </form>
      )}

      <button type="button" className="link-button" onClick={() => setMode(mode === "file" ? "paste" : "file")}>
        {mode === "file" ? home.pasteToggle : home.fileToggle}
      </button>

      <ul className="trust">
        {home.trust.map((item) => (
          <li key={item}>
            <svg aria-hidden="true" viewBox="0 0 16 16" width="14" height="14">
              <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" strokeWidth="2"
                strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            {item}
          </li>
        ))}
      </ul>
    </section>
  );
}
