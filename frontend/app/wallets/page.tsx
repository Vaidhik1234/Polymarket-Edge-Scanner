import { Watch } from "./watch";
import Link from "next/link";
import { Card } from "@/components/ui/card";
export const dynamic = "force-dynamic";
type Row = {event_id?:string; event_title?:string;  title:string|null; outcome:string|null; token_id?:string; status?:string; current_size?:string; avg_price?:string; entry_fees_usdc?:string; total_cost_usdc?:string; total_pnl?:string; percent_pnl?:string; percent_realized_pnl?:string; type?:string; side?:string; timestamp?:number; transaction_hash?:string; size?:string; price?:string; usdc_size?:string };
type Wallet = {address:string; rows:Row[]; page_totals:Record<string,string|null>; next_cursor:string|null};
const format = new Intl.NumberFormat("en-US",{maximumFractionDigits:4});
function amount(value:string|null|undefined){return value==null?"—":format.format(Number(value))}
export default async function Wallets({searchParams}:{searchParams:Promise<{account?:string;view?:string;cursor?:string;event?:string}>}){
  const {account,view="open",cursor,event}=await searchParams;
  let wallet:Wallet|undefined, error:string|undefined;
  let watches:string[]|undefined;
  try {
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/wallet-watches",{cache:"no-store",signal:AbortSignal.timeout(6000)});
    if(res.ok)watches=await res.json();
  }catch{/* Live lookup can still be used when watch storage is unavailable. */}
  if(account){
    const params=new URLSearchParams({view});
    if(cursor)params.set("cursor",cursor);
    try{
      const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/wallets/"+encodeURIComponent(account)+"?"+params,{cache:"no-store",signal:AbortSignal.timeout(55000)});
      const data=await res.json();
      if(res.ok)wallet=data;else error=typeof data.detail==="string"?data.detail:"Invalid wallet request.";
    }catch{error="Wallet service unavailable. Retry the lookup."}
  }
  let report:{title:string|null;covered_positions:number;complete:boolean;estimated_pnl:string|null}|undefined;
  if(wallet && event && /^\d+$/.test(event)){
    try {
      const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/wallets/"+wallet.address+"/events/"+event,{cache:"no-store",signal:AbortSignal.timeout(60000)});
      if(res.ok) report=await res.json();
    } catch { /* The report has its own availability state. */ }
  }
  return <><header><h1>Wallet Tracker</h1></header><form className="flex gap-3 flex-wrap mb-5" action="/wallets"><input className="grow" required aria-label="Public wallet address or profile handle" placeholder="Wallet address or @profile" name="account" defaultValue={account}/><button>Look up wallet</button></form>
  {!account && !!watches?.length && <Card><h2>Watched wallets</h2>{watches.map(a=><p key={a}><Link className="break-all" href={{pathname:"/wallets",query:{account:a}}}>{a}</Link></p>)}</Card>}
  {error&&<p role="alert">{error}</p>}
  {wallet&&<><p className="break-all">{wallet.address}</p>{watches&&<Watch address={wallet.address} watched={watches.includes(wallet.address)}/>}<div className="detail-links mb-4">{["open","closed","activity"].map(v=><Link aria-current={view===v?"page":undefined} key={v} href={{pathname:"/wallets",query:{account:wallet.address,view:v}}}>{v==="activity"?"Transactions":v==="closed"?"Closed positions":"Open positions"}</Link>)}</div>
  {event&&<Card><h2>Event performance</h2>{report?<><p>{report.title||event}</p><p>Estimated P&amp;L · {amount(report.estimated_pnl)} USD</p><small>{report.covered_positions} positions · {report.complete?"Available open and closed positions":"Partial coverage"}</small></>:<p>Event report unavailable.</p>}</Card>}
  {view!=="activity"&&<><p>Estimated P&amp;L · displayed positions only · USD</p><dl className="metrics detail-metrics">{[["Realized","realized_pnl"],["Unrealized","unrealized_pnl"],["Total","total_pnl"]].map(([label,key])=><div key={key}><dt>{label}</dt><dd>{amount(wallet.page_totals[key])}</dd></div>)}</dl></>}
  <Card>{wallet.rows.length===0?<p>No records returned for this selection.</p>:<div className="table-scroll"><table className="market-table"><thead><tr>{(view==="activity"?["Market","Activity","Shares","Trade price","Amount (USD)","UTC"]:["Market","Status","Shares","Avg. entry","Entry fees ($)","Cost ($)","P&L ($)",view==="closed"?"Realized return (%)":"Return (%)"]).map(h=><th key={h}>{h}</th>)}</tr></thead>
  <tbody>{wallet.rows.map((r,i)=><tr key={r.token_id||String(i)}><td>{r.title||"Unspecified market"}<small>{r.outcome}</small>{r.event_id&&<Link href={{pathname:"/wallets",query:{account:wallet.address,view,event:r.event_id,cursor}}}>Event P&amp;L</Link>}</td>{(view==="activity"?[r.side||r.type,amount(r.size),r.type==="TRADE"?amount(r.price):"—",amount(r.usdc_size),new Date((r.timestamp||0)*1000).toISOString().slice(0,19).replace("T"," ")]:[r.status,amount(r.current_size),amount(r.avg_price),amount(r.entry_fees_usdc),amount(r.total_cost_usdc),amount(r.total_pnl),amount(view==="closed"?r.percent_realized_pnl:r.percent_pnl)]).map((v,j)=><td key={j}>{v}</td>)}</tr>)}</tbody></table></div>}
  {wallet.next_cursor&&<Link href={{pathname:"/wallets",query:{account:wallet.address,view,cursor:wallet.next_cursor}}}>Next page →</Link>}</Card></>}
  </>;
}
