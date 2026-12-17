"use client";
import {useState} from "react";
import {loadQuotes} from "./actions";
export function SignalQuote({market}:{market:string}){
  const [text,setText]=useState("");
  const [busy,setBusy]=useState(false);
  return <div className="my-3"><button disabled={busy} onClick={async()=>{setBusy(true);try{setText(await loadQuotes(market))}finally{setBusy(false)}}}>Check executable quotes</button><p role="status">{busy?"Checking order books…":text}</p></div>;
}
