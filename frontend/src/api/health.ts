export type HealthState = "ok" | "database_unavailable" | "unreachable";

/** Asks the API whether it and its database are running. Never throws. */
export async function checkHealth(): Promise<HealthState> {
  try {
    const response = await fetch("/api/health");
    if (!response.ok) return "unreachable";
    const body: unknown = await response.json();
    if (typeof body !== "object" || body === null || !("database" in body)) return "unreachable";
    return body.database === "ok" ? "ok" : "database_unavailable";
  } catch {
    return "unreachable";
  }
}
