import { createECDH, randomBytes } from "node:crypto";
import { EventEmitter } from "node:events";
import https from "node:https";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { generateVAPIDKeys } from "web-push";

// Prawdziwa biblioteka web-push (szyfrowanie i podpis), podmienione tylko połączenie i baza.
const db = vi.hoisted(() => ({ subs: [] as object[], deleted: [] as string[] }));
vi.mock("server-only", () => ({}));
vi.mock("@/lib/supabase/admin", () => ({
  admin: () => ({
    from: (table: string) => ({
      select: () => ({
        eq: async () => ({ data: [{ user_id: "u1" }] }),
        in: async () => ({ data: table === "push_subscriptions" ? db.subs : [] }),
      }),
      delete: () => ({ eq: async (_: string, endpoint: string) => void db.deleted.push(endpoint) }),
    }),
  }),
}));

function subscription(endpoint: string) {
  const ecdh = createECDH("prime256v1");
  ecdh.generateKeys();
  return { endpoint, p256dh: ecdh.getPublicKey("base64url"), auth: randomBytes(16).toString("base64url") };
}

beforeEach(() => {
  const keys = generateVAPIDKeys();
  vi.stubEnv("NEXT_PUBLIC_VAPID_PUBLIC_KEY", keys.publicKey);
  vi.stubEnv("VAPID_PRIVATE_KEY", keys.privateKey);
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
});

it("wysyła powiadomienie, a wygasłą subskrypcję usuwa", async () => {
  db.subs = [subscription("https://push.example/ok"), subscription("https://push.example/gone")];
  const request = vi.spyOn(https, "request").mockImplementation(((options: { path: string }, done: (res: unknown) => void) => {
    const req = Object.assign(new EventEmitter(), {
      write: () => true,
      end: () => {
        const res = Object.assign(new EventEmitter(), { statusCode: options.path === "/gone" ? 410 : 201, headers: {} });
        done(res);
        res.emit("end");
      },
    });
    return req;
  }) as never);
  const { notifyDevice } = await import("@/lib/push");
  expect(await notifyDevice("d1", { title: "Mama: słaba bateria", body: "" } as never)).toBe(1);
  expect(request).toHaveBeenCalledTimes(2);
  expect(db.deleted).toEqual(["https://push.example/gone"]);
});
