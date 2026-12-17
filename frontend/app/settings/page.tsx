import {Card} from "@/components/ui/card";
export const dynamic="force-dynamic";
type Config={llm:boolean;worker:{telegram?:boolean;discord?:boolean;x?:boolean;scan_seconds?:number;batch_size?:number;x_budget?:string};x_usage:{requests:number;reserved_usd:string}};
export default async function Settings(){
  let config:Config|undefined;
  try{const res=await fetch((process.env.API_BASE_URL||"http://127.0.0.1:8000")+"/settings",{cache:"no-store",signal:AbortSignal.timeout(8000)});if(res.ok)config=await res.json()}catch{}
  return <><header><h1>Settings</h1></header><Card>{config?<><h2>Integrations</h2>{Object.entries({LLM:config.llm,Telegram:config.worker.telegram,Discord:config.worker.discord,X:config.worker.x}).map(([name,on])=><p className="market-row" key={name}><strong>{name}</strong>{on?"Configured":"Unconfigured"}</p>)}<h2>Worker</h2><p>Event scan every {config.worker.scan_seconds??"—"} seconds · batch {config.worker.batch_size??"—"}</p><p>X requests today · {config.x_usage.requests}</p><p>Reserved X read cost · ${config.x_usage.reserved_usd} / ${config.worker.x_budget??"0"} UTC daily budget</p><p>Configure integrations in the deployment environment and recreate the services to apply changes.</p></>:<p>Settings unavailable.</p>}</Card></>;
}
