/**
 * This file is the entry point for the React app, it sets up the root
 * element and renders the App component to the DOM.
 *
 * It is included in `src/index.html`.
 */

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

function loadRuntimeEnv(): Promise<void> {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "/env.js";
    script.onload = () => resolve();
    script.onerror = () => reject(new Error("Failed to load /env.js"));
    document.head.appendChild(script);
  });
}

async function bootstrap() {
  await loadRuntimeEnv();
  const { App } = await import("./App");

  const elem = document.getElementById("root")!;
  const app = (
    <StrictMode>
      <App />
    </StrictMode>
  );

  // https://bun.com/docs/bundler/hot-reloading#import-meta-hot-data
  const root =
    import.meta.hot != null
      ? (import.meta.hot.data.root ??= createRoot(elem))
      : createRoot(elem);
  root.render(app);
}

void bootstrap();
