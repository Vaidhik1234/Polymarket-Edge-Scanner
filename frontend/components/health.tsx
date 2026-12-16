"use client";
import { useEffect, useState } from "react";
export function Health() {
  const [state, setState] = useState("Checking");
  useEffect(() => {
    let active = true;
    async function check() {
      let next = "Unavailable";
      try {
        const response = await fetch("/api/health", { cache: "no-store" });
        if (response.ok && (await response.json()).status === "ok") next = "Connected";
      } catch { /* Network failures share the unavailable state. */ }
      if (active) setState(next);
    }
    void check();
    const timer = setInterval(check, 15000);
    return () => { active = false; clearInterval(timer); };
  }, []);
  return <span role="status" className="health" data-state={state}><i/>API · {state}</span>;
}
