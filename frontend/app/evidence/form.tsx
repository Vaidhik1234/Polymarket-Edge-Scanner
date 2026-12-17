"use client";
import { useActionState, useState } from "react";
import { submit, classify, suggest } from "./actions";
export function EntryForm({market}:{market?:string}) {
  const [state,action,pending]=useActionState(submit,"");
  const [suggestions,setSuggestions]=useState("");
  const [matching,setMatching]=useState(false);
  return <details><summary>Record evidence</summary><form action={action} className="grid gap-3 mt-3 max-w-xl">
    <label>Source URL<input required type="url" name="url" className="block w-full"/></label>
    <label>Title<input required name="title" maxLength={500} className="block w-full"/></label>
    <label>Relevant excerpt<textarea required name="excerpt" maxLength={8000} className="block w-full"/></label>
    <label>Published at (optional, include timezone)<input name="published_at" className="block w-full"/></label>
    <button type="button" disabled={matching} onClick={async e=>{
      const form=e.currentTarget.form;
      if(!form)return;
      const values=new FormData(form);
      setMatching(true);
      try{const data=await suggest(String(values.get("excerpt")||""),String(values.get("url")||""));
        setSuggestions(data.ids.length?data.method+" · "+data.ids.join(", "):"No market suggestions available.");}
      finally{setMatching(false)}
    }}>{matching?"Matching…":"Suggest related market IDs"}</button><small role="status">{suggestions}</small>
    <label>Market IDs (comma-separated)<input required name="markets" defaultValue={market} className="block w-full"/></label>
    <label>Evidence for these markets <select name="role"><option>unreviewed</option><option>supporting</option><option>contradictory</option></select></label>
    <button disabled={pending}>Save evidence</button><p role="status">{state}</p>
  </form></details>;
}

export function Review({id,market,role}:{id:string;market:string;role:string}){
  const [state,action,pending]=useActionState(classify,"");
  return <details><summary>Review classification</summary><form action={action} className="flex flex-wrap items-center gap-2 my-2">
    <input type="hidden" name="id" value={id}/><input type="hidden" name="market" value={market}/>
    <select aria-label="Classification for this market" name="role" defaultValue={role}><option>unreviewed</option><option>supporting</option><option>contradictory</option></select>
    <button disabled={pending}>Save</button><small role="status">{state}</small></form></details>;
}
