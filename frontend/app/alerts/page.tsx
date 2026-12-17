import Link from "next/link";
import { Card } from "@/components/ui/card";
export const dynamic="force-dynamic";
type Alert={id:string;market_id:string;question:string;text:string;created_at:string;source_url:string};
export default async function Alerts({searchParams}:{searchParams:Promise<{offset?:string}>}){
  const offset=Math.max(0,Number((await searchParams).offset)||0);
  let alerts:Alert[]|undefined;
  try{const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/clarifications/alerts?offset="+offset,{cache:"no-store",signal:AbortSignal.timeout(5000)});if(res.ok)alerts=await res.json()}catch{}
  return <><header><h1>Alerts</h1></header><Card>{!alerts?<p>Alert history unavailable.</p>:alerts.length===0?<p>No clarification alerts recorded.</p>:alerts.map(a=><article key={a.id} className="py-3 border-b border-white/10"><Link href={"/markets/"+a.market_id}>{a.question}</Link><p>{a.text}</p><small>{a.created_at}</small><p><a href={a.source_url}>Source message</a></p></article>)}{alerts?.length===50 && <Link href={"/alerts?offset="+(offset+50)}>Next page</Link>}</Card></>;
}
