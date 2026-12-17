import Link from "next/link";
import { ArrowRight, ArrowUpRight } from "lucide-react";
export const dynamic = "force-dynamic";
type Row = {id:string; question:string; event:string; volume_usd:number; deadline:string};
type Summary = {markets:number; events:number; active:number; last_scan:string|null; volume:Row[]; deadlines:Row[]};
const dollars = new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",notation:"compact",maximumFractionDigits:1});
const date = new Intl.DateTimeFormat("en-GB",{day:"2-digit",month:"short",year:"numeric",timeZone:"UTC"});
export default async function Overview() {
  let data: Summary | undefined;
  try {
    const response=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/overview",{cache:"no-store",signal:AbortSignal.timeout(8000)});
    if(response.ok)data=await response.json();
  }catch{/* Render the service state below. */}
  return <><header><div><div className="eyebrow">Research workspace</div><h1>Market overview</h1></div><Link className="action" href="/markets">Browse markets <ArrowRight size={15}/></Link></header>
    {!data && <p role="status">Scanner data is unavailable. Reload to retry.</p>}
    <dl className="metrics">{[["Collected markets",data?.markets],["Active markets",data?.active],["Tracked events",data?.events]].map(([label,value])=><div key={label}><dt>{label}</dt><dd>{value?.toLocaleString()??"—"}</dd></div>)}</dl>
    <div className="desk"><section className="panel"><h2>Volume leaders</h2><p className="caption">Lifetime volume · active markets</p>
    {data?.volume.map(r=><Link className="market-row" href={"/markets/"+r.id} key={r.id}><span><small>{r.event}</small><strong>{r.question}</strong></span><span className="amount">{dollars.format(r.volume_usd)}<i style={{width:Math.max(1,100*r.volume_usd/(data.volume[0].volume_usd||1))+"%"}}/></span></Link>)}
    {data && !data.volume.length && <p>No active markets with volume collected.</p>}</section>
    <section className="panel"><h2>Upcoming deadlines</h2><p className="caption">Earliest first · UTC</p>{data?.deadlines.map(r=><Link className="deadline" href={"/markets/"+r.id} key={r.id}><time>{date.format(new Date(r.deadline))}</time><strong>{r.question}</strong></Link>)}{data && !data.deadlines.length && <p>No upcoming deadlines collected.</p>}</section></div>
    <footer><span>Last completed scan · {data?.last_scan?new Date(data.last_scan).toISOString().replace("T"," ").slice(0,19)+" UTC":"Unavailable"}</span><Link href="/clarifications">Clarifications <ArrowUpRight size={14}/></Link></footer></>;
}
