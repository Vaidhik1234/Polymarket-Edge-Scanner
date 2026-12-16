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
  return <><header><h1>{market.question}</h1></header><Card><p>Status · {market.status}</p><p>Volume · {usd(market.volume)}</p><p>Liquidity · {usd(market.liquidity)}</p><p>Deadline · {market.deadline || "Unavailable"}</p><p>Outcomes · {market.outcomes.map((o:{label:string})=>o.label).join(", ") || "Unavailable"}</p><Watchlist market={{id,question:market.question}}/><Quotes id={id} outcomes={market.outcomes}/><h2>Resolution rules</h2><p className="whitespace-pre-wrap">{market.rules || "No rules collected."}</p><h2>Related markets</h2>{market.related?.length ? market.related.map((row:{id:string;question:string})=><p key={row.id}><Link href={"/markets/"+row.id}>{row.question}</Link></p>):<p>No related markets collected.</p>}</Card></>;
}
