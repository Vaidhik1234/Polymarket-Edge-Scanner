"use client";
import { useState } from "react";
import { runAnalysis } from "./actions";

export function Editor({id,initial,version}:{id:string;initial:string;version:number}) {
  const [expression,setExpression]=useState(initial);
  const [findings,setFindings]=useState("[]");
  const [citations,setCitations]=useState("{}");
  const [result,setResult]=useState("");
  const [busy,setBusy]=useState(false);
  async function run(action:"extract"|"evaluate"|"review"|"interpret"){
    setBusy(true);setResult("");
    try {
      const body=(action==="evaluate"||action==="review")?JSON.stringify({expression:JSON.parse(expression),findings:JSON.parse(findings),...(action==="review"?{version,citations:JSON.parse(citations)}:{})}):undefined;
      const response=await runAnalysis(action,id,body);
      if(response.error)setResult(response.error);
      else if(response.result && action==="extract")setExpression(response.result);
      else setResult(response.result || "");
    }catch{setResult("Enter valid JSON in both fields.")}
    finally{setBusy(false)}
  }
  return <section><h2>Rule interpretation</h2><p>Review each condition against the original text. Scenario findings are entered manually.</p>
    <button disabled={busy} className="border rounded p-2 my-3" onClick={()=>run("extract")}>Extract conditions with configured provider</button>
    <label className="block">Rule expression (JSON)<textarea className="block w-full border rounded p-2 font-mono" rows={10} value={expression} onChange={e=>setExpression(e.target.value)}/></label>
    <label className="block mt-3">Scenario findings (JSON)<textarea className="block w-full border rounded p-2 font-mono" rows={4} value={findings} onChange={e=>setFindings(e.target.value)}/></label>
    <p>Each finding needs a criterion key and status. For time windows supply event_at. For thresholds supply value and unit.</p>
    <button disabled={busy} className="border rounded p-2 my-3" onClick={()=>run("evaluate")}>Evaluate scenario</button>
    <button className="ml-2" disabled={busy} onClick={()=>run("interpret")}>Interpret collected sources</button>
    <details><summary>Save evidence-backed review</summary><label>Citations by criterion key (JSON arrays of evidence IDs)<textarea aria-label="Evidence citations" className="block w-full" rows={3} value={citations} onChange={e=>setCitations(e.target.value)}/></label><button disabled={busy} onClick={()=>run("review")}>Save review</button></details>
    <pre role="status" className="whitespace-pre-wrap">{busy?"Processing…":result}</pre></section>
}
