import Link from "next/link";
import {Card} from "@/components/ui/card";
import {Form} from "./form";
export const dynamic="force-dynamic";
type Entry={market_id:string;question:string;message_id:string;source_url:string;text:string;published_at:string;detected_at:string};
export default async function Clarifications({searchParams}:{searchParams:Promise<{market?:string;offset?:string}>}){
  const {market,offset}=await searchParams;
  const params=new URLSearchParams();
  if(market)params.set("market_id",market);
  const start=Math.max(0,Number(offset)||0);
  params.set("offset",String(start));
  let entries:Entry[]|undefined;
  try{const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/clarifications?"+params,{cache:"no-store",signal:AbortSignal.timeout(5000)});if(res.ok)entries=await res.json()}catch{}
  type PriceContext={message_id:string;outcome:string;before:{price:string;at:string}|null;after:{price:string;at:string}|null};
  let quotes:PriceContext[]=[];
  if(market){
    try{
      const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/clarifications/"+encodeURIComponent(market)+"/price-context",{cache:"no-store",signal:AbortSignal.timeout(6000)});
      if(res.ok)quotes=await res.json();
    }catch{}
  }
  return <><header><h1>Clarifications</h1></header><Card><Form market={market}/></Card><Card className="mt-4">
    {entries===undefined?<p>Timeline unavailable.</p>:entries.length===0?<p>No recorded clarifications for this selection.</p>:entries.map(e=><article key={e.market_id+":"+e.message_id} className="py-3 border-b border-white/10"><Link href={"/markets/"+e.market_id}>{e.question}</Link><p className="whitespace-pre-wrap">{e.text}</p><small>Published {e.published_at} · Detected {e.detected_at}</small><p><a href={e.source_url}>Discord message</a> · <Link href={"/clarifications?market="+e.market_id}>Market context</Link></p>{quotes.filter(q=>q.message_id===e.message_id).map(q=><p key={q.outcome}><small>{q.outcome} · observed before {q.before?q.before.price+" at "+q.before.at:"unavailable"} · after {q.after?q.after.price+" at "+q.after.at:"unavailable"}</small></p>)}</article>)}
    {entries?.length===50 && <Link href={{pathname:"/clarifications",query:{market,offset:start+50}}}>Next page</Link>}</Card></>;
}
