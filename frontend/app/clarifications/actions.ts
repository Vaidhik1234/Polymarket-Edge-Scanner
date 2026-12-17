"use server";
import {revalidatePath} from "next/cache";
export async function submit(_:string, form:FormData) {
  const ids=String(form.get("market_ids")||"").split(",").map(x=>x.trim()).filter(Boolean);
  try {
    const response=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/clarifications",{
      method:"POST",headers:{"Content-Type":"application/json"},signal:AbortSignal.timeout(10000),
      body:JSON.stringify({source_url:form.get("source_url"),text:form.get("text"),published_at:form.get("published_at"),market_ids:ids})});
    const data=await response.json();
    if(!response.ok)return typeof data.detail==="string"?data.detail:"Check the Discord message link, timestamp with timezone, and market IDs.";
    revalidatePath("/clarifications");
    return data.created ? "Recorded for "+data.created+" market(s)." : "This message was already recorded.";
  } catch{return "Clarification service unavailable."}
}
