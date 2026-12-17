import { Card } from "@/components/ui/card";
import { Editor } from "./editor";
export const dynamic="force-dynamic";
export default async function Rules({searchParams}:{searchParams:Promise<{market?:string}>}) {
  const {market}=await searchParams;
  let data, error;
  if(market && /^\d+$/.test(market)){
    try{
      const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/rules/"+market,{cache:"no-store",signal:AbortSignal.timeout(5000)});
      if(res.ok)data=await res.json();else error=res.status===404?"No rules collected for this market.":"Analysis service unavailable.";
    }catch{error="Analysis service unavailable."}
  }
  return <><header><h1>Rule Analyzer</h1></header><Card><form><label>Market ID <input name="market" pattern="[0-9]+" required defaultValue={market} className="border rounded p-1"/></label> <button className="border rounded p-1">Load rules</button></form>
    {error && <p>{error}</p>}{data && <><h2>Original rules · version {data.version}</h2><p className="whitespace-pre-wrap">{data.original}</p>
    <Editor version={data.version} key={market} id={market!} initial={JSON.stringify(data.expression || {criteria:[],mode:"all",review_notes:[]},null,2)}/></>}</Card></>;
}
