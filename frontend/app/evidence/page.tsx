import Link from "next/link";
import { Card } from "@/components/ui/card";
import { EntryForm, Review } from "./form";
export const dynamic="force-dynamic";
type Entry={id:string;market_id:string;question:string;url:string;role:string;kind:string;observed_at:string;published_at:string|null;payload:{title:string;excerpt:string}};
export default async function Evidence({searchParams}:{searchParams:Promise<{market?:string;role?:string;offset?:string}>}){
  const {market,role,offset}=await searchParams;
  const start=Math.max(0,Number(offset)||0);
  const params=new URLSearchParams({offset:String(start)});
  if(market)params.set("market_id",market);
  if(role)params.set("role",role);
  let entries:Entry[]|undefined;
  try {
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/evidence?"+params,{cache:"no-store",signal:AbortSignal.timeout(8000)});
    if(res.ok)entries=await res.json();
  }catch{/* Show the timeline availability independently of the entry form. */}
  return <><header><h1>Evidence</h1></header><Card><EntryForm market={market}/></Card>
    <form className="flex gap-3 flex-wrap my-4"><input aria-label="Market ID" name="market" defaultValue={market} placeholder="Market ID"/>
    <select aria-label="Evidence role" name="role" defaultValue={role}><option value="">All evidence</option><option>supporting</option><option>contradictory</option><option>unreviewed</option></select><button>Filter</button></form>
    <Card>{entries===undefined?<p>Evidence timeline unavailable.</p>:!entries.length?<p>No evidence recorded for this selection.</p>:entries.map(e=><article className="py-3 border-b border-white/10" key={e.market_id+":"+e.id}><small>{e.kind} · {e.role}</small>
      <h2><a href={e.url}>{e.payload.title}</a></h2><p className="whitespace-pre-wrap">{e.payload.excerpt}</p><Link href={"/markets/"+e.market_id}>{e.question}</Link>
      <p><small>Published {e.published_at||"unknown"} · Detected {e.observed_at} · Evidence ID {e.id}</small></p><Review id={e.id} market={e.market_id} role={e.role}/></article>)}
    {entries?.length===50&&<Link href={{pathname:"/evidence",query:{market,role,offset:start+50}}}>Next page →</Link>}</Card></>;
}
