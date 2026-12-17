import { MarketTimeline } from "@/components/market-timeline";
import { Quotes } from "@/components/quotes";
import { Watchlist } from "@/components/watchlist";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Card } from "@/components/ui/card";
export const dynamic = "force-dynamic";
export default async function Detail({params}:{params:Promise<{id:string}>}) {
  const {id} = await params;
  const res = await fetch((process.env.API_BASE_URL || "http://127.0.0.1:8000")+"/markets/"+encodeURIComponent(id),{cache:"no-store",signal:AbortSignal.timeout(6000)}).catch(()=>null);
  if (res?.status === 404) notFound();
  if (!res?.ok) return <Card>Market details are unavailable. Reload to retry.</Card>;
  const market = await res.json();
  const usd = (amount:string|null) => amount === null ? "Unavailable" : new Intl.NumberFormat("en-US",{style:"currency",currency:"USD"}).format(Number(amount));
  return <>
    <header><div><div className="eyebrow">Market detail · {market.status}</div><h1>{market.question}</h1></div></header>
    <dl className="metrics detail-metrics">{[["Volume",usd(market.volume)],["Liquidity",usd(market.liquidity)],["Deadline · UTC",market.deadline?new Date(market.deadline).toISOString().slice(0,10):"Unavailable"]].map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
    <div className="desk"><Card><Quotes id={id} outcomes={market.outcomes}/><Watchlist market={{id,question:market.question}}/></Card>
    <Card><h2>Related markets</h2>{market.related?.length?market.related.map((row:{id:string;question:string})=><p className="related" key={row.id}><Link href={"/markets/"+row.id}>{row.question}</Link></p>):<p>No related markets collected.</p>}</Card></div>
    <Card className="mt-4"><h2>Resolution rules</h2><p className="rule-copy">{market.rules||"No rules collected."}</p><div className="detail-links"><Link href={"/rules?market="+id}>Open Rule Analyzer →</Link><Link href={"/clarifications?market="+id}>Clarification timeline →</Link><Link href={"/evidence?market="+id}>Evidence timeline →</Link></div></Card>
    <p className="mt-4"><small>Created {market.created_at||"unknown"} · Resolution timestamp {market.resolved_at||"unavailable"}</small></p>
    <MarketTimeline id={id}/>
  </>;
}
