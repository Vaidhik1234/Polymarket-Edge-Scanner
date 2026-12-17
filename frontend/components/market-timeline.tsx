import Link from "next/link";
import {Card} from "./ui/card";
type Timeline={
  evidence:{url:string;payload:{title:string};role:string}[];
  clarifications:{text:string;source_url:string;published_at:string}[];
  evaluations:{description:string;state:string;evaluated_at:string}[];
  wallet_activity:{wallet_address:string;kind:string;side:string|null;occurred_at:string}[];
};
export async function MarketTimeline({id}:{id:string}){
  let data:Timeline|undefined;
  try{
    const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/markets/"+encodeURIComponent(id)+"/timeline",{cache:"no-store",signal:AbortSignal.timeout(8000)});
    if(res.ok)data=await res.json();
  }catch{}
  return <Card className="mt-4"><h2>Verification history</h2>{data?<><details><summary>Condition evaluations · {data.evaluations.length}</summary>{data.evaluations.map((r,i)=><p key={i}>{r.description} · {r.state} · {r.evaluated_at}</p>)}</details>
    <details><summary>Evidence · {data.evidence.length}</summary>{data.evidence.map((r,i)=><p key={i}><a href={r.url}>{r.payload.title}</a> · {r.role}</p>)}</details>
    <details><summary>Clarifications · {data.clarifications.length}</summary>{data.clarifications.map((r,i)=><p key={i}><a href={r.source_url}>{r.published_at}</a> · {r.text}</p>)}</details>
    <details><summary>Watched wallet activity · {data.wallet_activity.length}</summary>{data.wallet_activity.map((r,i)=><p key={i}><Link href={{pathname:"/wallets",query:{account:r.wallet_address,view:"activity"}}}>{r.wallet_address}</Link> · {r.side||r.kind} · {r.occurred_at}</p>)}</details></>:<p>Verification history unavailable.</p>}</Card>;
}
