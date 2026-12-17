"use server";
type Quote={outcome:string;ask:string|null;spread:string|null;timestamp:number|null};
export async function loadQuotes(market:string){
  if(!/^\d+$/.test(market))return "Unknown market.";
  try{
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/opportunities/"+market+"/books",{cache:"no-store",signal:AbortSignal.timeout(30000)});
    if(!res.ok)return "Order books unavailable.";
    const rows:Quote[]=await res.json();
    return rows.map(r=>r.outcome+" · ask "+(r.ask??"unavailable")+" · spread "+(r.spread??"unavailable")+(r.timestamp?" · "+new Date(r.timestamp).toISOString():"")).join(" | ")||"No outcomes collected.";
  }catch{return "Order books unavailable."}
}
