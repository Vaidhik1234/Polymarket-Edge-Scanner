import Link from "next/link";
import {Card} from "@/components/ui/card";
import {LiveAlerts} from "@/components/live-alerts";
import {SignalQuote} from "./quote";
export const dynamic="force-dynamic";
type Signal={id:string;market_id:string;kind:string;question:string;outcome:string|null;detected_at:string;criteria:string;reasoning:string;confidence:string;details:{sources?:string[];risk?:string;liquidity?:string}};
export default async function Opportunities({searchParams}:{searchParams:Promise<{offset?:string}>}){
  const offset=Math.max(0,Number((await searchParams).offset)||0);
  let signals:Signal[]|undefined;
  try{const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/opportunities?offset="+offset,{cache:"no-store",signal:AbortSignal.timeout(8000)});if(res.ok)signals=await res.json()}catch{}
  return <><LiveAlerts/><header><h1>Opportunities</h1></header>{signals?.length?signals.map(s=><Card key={s.id} className="mb-4"><small>{s.kind} · {s.detected_at}</small><h2><Link href={"/markets/"+s.market_id}>{s.question}</Link></h2><p>{s.reasoning}</p><p>{s.outcome||"Market-level signal"} · {s.confidence} · Liquidity {s.details.liquidity==null?"unavailable":"$"+Number(s.details.liquidity).toLocaleString("en-US")}</p>
    <SignalQuote market={s.market_id}/><details><summary>Criteria and counterarguments</summary><p className="rule-copy">{s.criteria}</p><p>{s.details.risk}</p>{s.details.sources?.map(u=><p key={u}><a href={u}>{u}</a></p>)}</details></Card>):<Card>{signals?"No research candidates recorded.":"Research candidates unavailable."}</Card>}
    {signals?.length===50&&<Link href={"/opportunities?offset="+(offset+50)}>Next page →</Link>}</>;
}
