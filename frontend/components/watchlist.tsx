"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
type Entry = { id:string; question:string };
const key = "edge-scanner:watchlist";
function read(): Entry[] {
  const data: unknown = JSON.parse(localStorage.getItem(key) || "[]");
  return Array.isArray(data) ? data.filter(x=>typeof x?.id === "string" && typeof x?.question === "string") : [];
}
export function Watchlist({market}:{market?:Entry}) {
  const [rows,setRows] = useState<Entry[]>([]);
  const [error,setError] = useState(false);
  useEffect(()=>{function load(){try{setRows(read())}catch{setError(true)}}load(); window.addEventListener("storage",load);return ()=>window.removeEventListener("storage",load)},[]);
  function toggle(item:Entry) {
    try {const current=read(); const next=current.some(x=>x.id===item.id)?current.filter(x=>x.id!==item.id):[...current,item];localStorage.setItem(key,JSON.stringify(next));setRows(next)}catch{setError(true)}
  }
  if(error) return <p>Browser storage is unavailable.</p>;
  if(market) return <button className="border rounded px-3 py-1 my-3" onClick={()=>toggle(market)}>{rows.some(x=>x.id===market.id)?"Remove from watchlist":"Add to watchlist"}</button>;
  return <>{rows.length===0?<p>Your watchlist is empty. Save a market from its detail page.</p>:rows.map(x=><p key={x.id}><Link href={"/markets/"+x.id}>{x.question}</Link> <button onClick={()=>toggle(x)}>Remove</button></p>)}<small>Saved in this browser</small></>;
}
