import { useCallback, useEffect, useState } from "react";

import { checkHealth, type HealthState } from "../api/health";

const MESSAGES: Record<HealthState | "checking", string> = {
  checking: "Checking the connection…",
  ok: "Everything is running. The app and its database are connected.",
  database_unavailable:
    "The app is running, but it can't reach its database. Start Docker Desktop, then check again.",
  unreachable: "Can't reach the app's server. Make sure it is running, then check again.",
};

export function App() {
  const [health, setHealth] = useState<HealthState | "checking">("checking");

  const check = useCallback(async () => {
    setHealth("checking");
    setHealth(await checkHealth());
  }, []);

  useEffect(() => {
    void check();
  }, [check]);

  const failed = health === "database_unavailable" || health === "unreachable";

  return (
    <main className="min-h-dvh bg-concrete p-6 text-ink">
      <div className="mx-auto max-w-xl">
        <h1 className="text-3xl font-bold">Window Locator</h1>
        <p
          role="status"
          className={`mt-6 border-l-8 bg-frame p-4 text-lg ${failed ? "border-signal" : "border-glass"}`}
        >
          {MESSAGES[health]}
        </p>
        <button
          type="button"
          onClick={() => void check()}
          disabled={health === "checking"}
          className="mt-4 min-h-11 rounded border-2 border-ink bg-frame px-5 text-lg font-bold disabled:opacity-50"
        >
          Check again
        </button>
      </div>
    </main>
  );
}
