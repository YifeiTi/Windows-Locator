import { afterEach, expect, test, vi } from "vitest";

import { checkHealth } from "./health";

function stubFetch(respond: () => Promise<Response>) {
  const fetchMock = vi.fn(respond);
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

afterEach(() => vi.unstubAllGlobals());

test("reports ok when the API and database are up", async () => {
  const fetchMock = stubFetch(async () => Response.json({ status: "ok", database: "ok" }));
  expect(await checkHealth()).toBe("ok");
  expect(fetchMock).toHaveBeenCalledWith("/api/health");
});

test("reports the database when only it is down", async () => {
  stubFetch(async () => Response.json({ status: "ok", database: "unavailable" }));
  expect(await checkHealth()).toBe("database_unavailable");
});

test.each([
  ["an error status", async () => new Response("", { status: 500 })],
  ["a page that isn't JSON", async () => new Response("<html>")],
  ["unexpected JSON", async () => Response.json(null)],
  ["a network failure", () => Promise.reject(new TypeError("Failed to fetch"))],
])("reports unreachable on %s", async (_name, respond) => {
  stubFetch(respond);
  expect(await checkHealth()).toBe("unreachable");
});
