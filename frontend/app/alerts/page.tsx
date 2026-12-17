import Link from "next/link";
import { Card } from "@/components/ui/card";
import { LiveAlerts } from "@/components/live-alerts";
export const dynamic="force-dynamic";
type Alert={id:string;created_at:string;channel:string;status:string;message:string|null;dedupe_key:string};
export default async function Alerts({searchParams}:{searchParams:Promise<{offset?:string}>}){
  const offset=Math.max(0,Number((await searchParams).offset)||0);
  let rows:Alert[]|undefined;
  try{
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/notifications?offset="+offset,{cache:"no-store",signal:AbortSignal.timeout(8000)});
    if(res.ok)rows=await res.json();
  }catch{}
  return <><LiveAlerts/><header><h1>Alerts</h1></header><Card>{!rows?<p>Alert history unavailable.</p>:!rows.length?<p>No alerts recorded.</p>:rows.map(r=><article className="py-3 border-b border-white/10" key={r.id}><small>{r.channel} · {r.status} · {r.created_at}</small><p>{r.message||r.dedupe_key}</p></article>)}
    {rows?.length===50&&<Link href={"/alerts?offset="+(offset+50)}>Next page →</Link>}</Card></>;
}
