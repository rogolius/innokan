import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, api, getToken, setToken } from "./api";

function mockFetch(status: number, body: unknown) {
  const fn = vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    statusText: status === 204 ? "No Content" : "OK",
    json: () => Promise.resolve(body),
  });
  vi.stubGlobal("fetch", fn);
  return fn;
}

beforeEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
});

describe("token storage", () => {
  it("salvează și citește token-ul", () => {
    expect(getToken()).toBeNull();
    setToken("abc123");
    expect(getToken()).toBe("abc123");
    setToken(null);
    expect(getToken()).toBeNull();
  });
});

describe("api.get", () => {
  it("trimite headerul Authorization când există token", async () => {
    setToken("tokenul-meu");
    const fetchMock = mockFetch(200, []);
    await api.get("/projects");
    const [, init] = fetchMock.mock.calls[0];
    expect(init.headers.Authorization).toBe("Bearer tokenul-meu");
  });

  it("parsează JSON-ul răspunsului", async () => {
    mockFetch(200, [{ id: 1, name: "P" }]);
    const data = await api.get<{ id: number; name: string }[]>("/projects");
    expect(data[0].name).toBe("P");
  });
});

describe("erori", () => {
  it("aruncă ApiError cu detail-ul de la server", async () => {
    mockFetch(404, { detail: "Proiect inexistent" });
    await expect(api.get("/projects/999")).rejects.toThrow("Proiect inexistent");
    await expect(api.get("/projects/999")).rejects.toBeInstanceOf(ApiError);
  });

  it("aruncă ApiError cu status corect", async () => {
    mockFetch(403, { detail: "Permisiuni insuficiente" });
    try {
      await api.get("/x");
      expect.unreachable();
    } catch (e) {
      expect((e as ApiError).status).toBe(403);
    }
  });

  it("la 401 șterge token-ul și emite evenimentul de logout", async () => {
    setToken("expirat");
    const events: string[] = [];
    window.addEventListener("innokan-logout", () => events.push("logout"));
    mockFetch(401, { detail: "Token invalid" });
    await expect(api.get("/auth/me")).rejects.toBeInstanceOf(ApiError);
    expect(getToken()).toBeNull();
    expect(events).toContain("logout");
  });
});

describe("api.post", () => {
  it("serializează JSON și setează Content-Type", async () => {
    const fetchMock = mockFetch(201, { id: 5 });
    await api.post("/projects", { name: "Nou" });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/projects");
    expect(init.body).toBe(JSON.stringify({ name: "Nou" }));
    expect(init.headers["Content-Type"]).toBe("application/json");
  });

  it("trimite FormData fără Content-Type forțat (upload)", async () => {
    const fetchMock = mockFetch(201, { id: 1 });
    const fd = new FormData();
    fd.append("file", new Blob(["x"]), "x.txt");
    await api.upload("/upload", fd);
    const [, init] = fetchMock.mock.calls[0];
    expect(init.body).toBe(fd);
    expect(init.headers["Content-Type"]).toBeUndefined();
  });
});

describe("api.del", () => {
  it("folosește DELETE și ignoră răspunsul 204", async () => {
    mockFetch(204, undefined);
    const result = await api.del("/projects/1");
    expect(result).toBeUndefined();
  });
});
