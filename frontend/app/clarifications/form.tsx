"use client";
import {useActionState} from "react";
import {submit} from "./actions";
export function Form({market}:{market?:string}){
  const [state,action,pending]=useActionState(submit,"");
  return <details className="mt-3"><summary>Record a Discord clarification</summary>
    <form action={action} className="grid gap-3 mt-3 max-w-xl">
    <label>Discord message link<input required name="source_url" type="url" className="block border rounded w-full"/></label>
    <label>Published at (ISO timestamp with timezone)<input required name="published_at" placeholder="2026-12-16T08:00:00Z" className="block border rounded w-full"/></label>
    <label>Market IDs (comma-separated)<input required name="market_ids" defaultValue={market} className="block border rounded w-full"/></label>
    <label>Clarification text<textarea required maxLength={12000} name="text" className="block border rounded w-full"/></label>
    <button disabled={pending} className="border rounded p-1">Save clarification</button><p role="status">{state}</p></form></details>;
}
