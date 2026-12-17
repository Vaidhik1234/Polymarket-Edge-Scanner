"use server";
import { revalidatePath } from "next/cache";
export async function submit(_: string, form: FormData) {
  const ids = String(form.get("markets") || "").split(",").map(id => id.trim()).filter(Boolean);
  const markets = Object.fromEntries(ids.map(id => [id, form.get("role")]));
  try {
    const response = await fetch((process.env.API_BASE_URL || "http://127.0.0.1:8000") + "/evidence", {
      method: "POST", headers: {"Content-Type":"application/json"}, signal: AbortSignal.timeout(10000),
      body: JSON.stringify({url:form.get("url"), title:form.get("title"), excerpt:form.get("excerpt"),
        published_at:form.get("published_at") || null, markets})
    });
    if (!response.ok) {
      const data = await response.json();
      return typeof data.detail === "string" ? data.detail : "Check the source URL, timestamp and market IDs.";
    }
    revalidatePath("/evidence");
    return "Evidence saved.";
  } catch { return "Evidence service unavailable."; }
}

export async function classify(_:string, form:FormData) {
  const id=encodeURIComponent(String(form.get("id")));
  const market=encodeURIComponent(String(form.get("market")));
  try {
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/evidence/"+id+"/markets/"+market,{
      method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({role:form.get("role")}),signal:AbortSignal.timeout(8000)});
    if(!res.ok)return "Classification update failed.";
    revalidatePath("/evidence");
    return "Classification saved.";
  }catch{return "Evidence service unavailable."}
}

export async function suggest(excerpt:string,url:string){
  try {
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/source-matches",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({excerpt,url}),signal:AbortSignal.timeout(50000)});
    if(res.ok){
      const data=await res.json();
      return {ids:data.market_ids as string[],method:data.method as string};
    }
  }catch{}
  return {ids:[],method:"Matching unavailable"};
}
