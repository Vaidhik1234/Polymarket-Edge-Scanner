export const dynamic = "force-dynamic";
export async function GET() {
  try {
    const res = await fetch(new URL("/health", process.env.API_BASE_URL || "http://127.0.0.1:8000"), { cache: "no-store", signal: AbortSignal.timeout(3000) });
    if (res.ok && (await res.json()).status === "ok") return Response.json({ status: "ok" });
  } catch { /* The dashboard reports unavailable on the next response. */ }
  return Response.json({ status: "unavailable" }, { status: 503 });
}
