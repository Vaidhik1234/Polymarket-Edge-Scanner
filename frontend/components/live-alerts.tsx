"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
export function LiveAlerts(){
  const router=useRouter();
  useEffect(()=>{
    const events=new EventSource("/api/updates");
    let previous:string|undefined;
    events.onmessage=e=>{
      if(previous!==undefined && previous!==e.data)router.refresh();
      previous=e.data;
    };
    return ()=>events.close();
  },[router]);
  return null;
}
