"use client";
import { useEffect, useState } from "react";
type Book = {bid:number|null;ask:number|null;spread:number|null;bid_depth:number;ask_depth:number;timestamp:number};
type Data = {book:Book|null; history:{price:number;timestamp:number}[]|null};
export function Quotes({id,outcomes}:{id:string;outcomes:{label:string;token_id:string}[]}) {
  const [token,setToken]=useState(outcomes[0]?.token_id || "");
  const [data,setData]=useState<Data|null>(null);
  useEffect(()=>{
    if(!token)return;
    const controller=new AbortController();
    async function refresh(){
      try{
        const res=await fetch("/api/markets/"+id+"/quotes/"+token,{signal:controller.signal});
        if(!res.ok)throw Error();
        const result=await res.json();
        if(!controller.signal.aborted)setData(result);
      }catch{if(!controller.signal.aborted)setData({book:null,history:null})}
    }
    void refresh();const timer=setInterval(refresh,60000);
    return ()=>{controller.abort();clearInterval(timer)};
  },[id,token]);
  if(!token)return <p>No order-book tokens available.</p>;
  const points=data?.history || [];
  const start=points[0]?.timestamp || 0;
  const span=Math.max(1,(points.at(-1)?.timestamp || start)-start);
  return <section><h2>Outcome pricing</h2><select aria-label="Outcome" value={token} onChange={e=>{setData(null);setToken(e.target.value)}}>{outcomes.map(o=><option key={o.token_id} value={o.token_id}>{o.label}</option>)}</select>
    {!data?<p>Loading quote…</p>:<>{data.book?<><p>Best bid · {data.book.bid??"Unavailable"}　Best ask · {data.book.ask??"Unavailable"}　Spread · {data.book.spread??"Unavailable"}</p><p>Book depth · bids ${data.book.bid_depth.toFixed(2)}　asks ${data.book.ask_depth.toFixed(2)}</p><p>Quoted {new Date(data.book.timestamp).toLocaleString()}</p></>:<p>Order book unavailable.</p>}
    {points.length>1?<><h3 className="mt-3">Price over the past week</h3><svg viewBox="0 0 500 100" role="img" aria-label="Outcome price history, vertical range zero to one" className="w-full max-w-xl"><polyline fill="none" stroke="var(--accent)" strokeWidth="1" points={points.map(p=>((p.timestamp-start)/span*500)+","+(100-Number(p.price)*100)).join(" ")}/></svg></>:<p>Price history unavailable.</p>}</>}</section>
}
