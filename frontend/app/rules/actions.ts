"use server";
export async function runAnalysis(action: "extract" | "evaluate" | "review" | "interpret", id: string, payload?: string) {
  if (!/^\d+$/.test(id)) return { error: "Enter a numeric market ID." };
  const base = process.env.API_BASE_URL || "http://127.0.0.1:8000";
  try {
    const path = action === "interpret" ? "/markets/"+id+"/interpretation" : action === "extract" ? "/rules/" + id + "/extract" : action === "review" ? "/rules/"+id+"/review" : "/rules/evaluate";
    const response = await fetch(base + path, { method: "POST", cache: "no-store",
      headers: {"Content-Type":"application/json"}, body: action !== "extract" ? payload : undefined,
      signal: AbortSignal.timeout(50000) });
    const data = await response.json();
    if (!response.ok) return {error: typeof data.detail === "string" ? data.detail : "Check the expression and findings against the required schema."};
    return {result:JSON.stringify(data,null,2)};
  } catch { return {error:"Could not reach the analysis service."}; }
}
