"use server";
export async function runAnalysis(action: "extract" | "evaluate", id: string, payload?: string) {
  if (!/^\d+$/.test(id)) return { error: "Enter a numeric market ID." };
  const base = process.env.API_BASE_URL || "http://127.0.0.1:8000";
  try {
    const path = action === "extract" ? "/rules/" + id + "/extract" : "/rules/evaluate";
    const response = await fetch(base + path, { method: "POST", cache: "no-store",
      headers: {"Content-Type":"application/json"}, body: action === "evaluate" ? payload : undefined,
      signal: AbortSignal.timeout(50000) });
    const data = await response.json();
    if (!response.ok) return {error: typeof data.detail === "string" ? data.detail : "Check the expression and findings against the required schema."};
    return {result:JSON.stringify(data,null,2)};
  } catch { return {error:"Could not reach the analysis service."}; }
}
