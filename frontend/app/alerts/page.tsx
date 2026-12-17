import Link from "next/link";
import { Card } from "@/components/ui/card";
export const dynamic="force-dynamic";
type Alert={id:string;market_id:string;question:string;text:string;created_at:string;source_url:string};
export default async function Alerts({searchParams}:{searchParams:Promise<{offset?:string}>}){
  const offset=Math.max(0,Number((await searchParams).offset)||0);
  let alerts:Alert[]|undefined;
  try{const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/clarifications/alerts?offset="+offset,{cache:"no-store",signal:AbortSignal.timeout(5000)});if(res.ok)alerts=await res.json()}catch{}
  let activity:{wallet_address:string;kind:string;side:string|null;occurred_at:string;tx_hash:string|null}[]|undefined;
  try {
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/wallet-watches/activity",{cache:"no-store",signal:AbortSignal.timeout(6000)});
    if(res.ok)activity=await res.json();
  }catch{/* Clarification alerts are independently available. */}
  return <><header><h1>Alerts</h1></header><Card><h2>Watched wallet activity</h2>{activity===undefined?<p>Wallet alerts unavailable.</p>:activity.length===0?<p>No watched wallet activity recorded.</p>:activity.map((a,i)=><article key={i} className="py-2"><Link href={{pathname:"/wallets",query:{account:a.wallet_address,view:"activity"}}}>{a.side||a.kind} · {a.wallet_address}</Link><p>{a.occurred_at}</p></article>)}</Card><Card className="mt-4"><h2>Clarifications</h2>{!alerts?<p>Alert history unavailable.</p>:alerts.length===0?<p>No clarification alerts recorded.</p>:alerts.map(a=><article key={a.id} className="py-3 border-b border-white/10"><Link href={"/markets/"+a.market_id}>{a.question}</Link><p>{a.text}</p><small>{a.created_at}</small><p><a href={a.source_url}>Source message</a></p></article>)}{alerts?.length===50 && <Link href={"/alerts?offset="+(offset+50)}>Next page</Link>}</Card></>;
}
