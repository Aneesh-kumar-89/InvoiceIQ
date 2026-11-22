import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, setOrg, setToken } from "./api";
import { fmtMap } from "./ui";

describe("ApiError", () => { it("carries status", () => { expect(new ApiError(404, "x").status).toBe(404); }); });

describe("fmtMap", () => {
  it("shows currencies separately, never summed", () => { expect(fmtMap({ INR: "10.00", USD: "5.00" })).toBe("INR 10.00 · USD 5.00"); });
  it("shows a dash for empty or missing data (no fabricated numbers)", () => { expect(fmtMap({})).toBe("—"); expect(fmtMap(undefined)).toBe("—"); });
});

describe("api()", () => {
  let calls: any[] = [];
  const reply = (status: number, body: any) => vi.fn(async (url: string, init: any) => { calls.push({ url, init }); return { ok: status < 400, status, statusText: "err", json: async () => body } as any; });
  beforeEach(() => { calls = []; setToken("tok"); setOrg("org-1"); });
  afterEach(() => { vi.restoreAllMocks(); });

  it("sends bearer token and organization header", async () => {
    (globalThis as any).fetch = reply(200, { ok: 1 });
    await api("/api/x");
    expect(calls[0].init.headers.Authorization).toBe("Bearer tok");
    expect(calls[0].init.headers["X-Organization-Id"]).toBe("org-1");
  });
  it("serialises json bodies", async () => {
    (globalThis as any).fetch = reply(200, {});
    await api("/api/x", { method: "POST", json: { a: 1 } });
    expect(calls[0].init.body).toBe('{"a":1}');
    expect(calls[0].init.headers["Content-Type"]).toBe("application/json");
  });
  it("throws ApiError with the server detail", async () => {
    (globalThis as any).fetch = reply(409, { detail: "Cannot approve" });
    await expect(api("/api/x")).rejects.toMatchObject({ status: 409, message: "Cannot approve" });
  });
  it("clears the token on 401", async () => {
    (globalThis as any).fetch = reply(401, { detail: "Invalid" });
    await expect(api("/api/x")).rejects.toBeInstanceOf(ApiError);
    calls = []; (globalThis as any).fetch = reply(200, {}); await api("/api/y");
    expect(calls[0].init.headers.Authorization).toBeUndefined();
  });
});
