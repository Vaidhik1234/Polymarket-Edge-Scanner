"use client";
import {useActionState} from "react";
import {updateWatch} from "./actions";
export function Watch({address,watched}:{address:string;watched:boolean}){
  const [state,action,pending]=useActionState(updateWatch,"");
  return <form action={action} className="my-2"><input type="hidden" name="address" value={address}/>
    <button disabled={pending} name="action" value={watched?"remove":"add"}>{watched?"Stop watching":"Watch activity"}</button> <small role="status">{state}</small></form>;
}
