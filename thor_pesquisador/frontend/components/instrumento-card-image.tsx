"use client";
import { useEffect,useState } from "react";
import { API_BASE_URL } from "@/lib/config";
import { usePortal } from "./portal-shell";
import { request } from "@/lib/api";
import { defaults,PortalConfig } from "@/lib/portal";

export const DEFAULT_INSTRUMENTO_IMAGE="/images/login-digital-archive.png";
export function InstrumentoCardImage({src,alt=""}:{src?:string|null;alt?:string}) {
  const {config}=usePortal();
  const [internalDefault,setInternalDefault]=useState<string|null>(null);
  useEffect(()=>{
    if(config!==defaults)return;
    let live=true;
    request<PortalConfig>("/publico/configuracao",{cache:"no-store"}).then(value=>{if(live)setInternalDefault(value.imagens?.instrumento||null);}).catch(()=>{});
    return()=>{live=false;};
  },[config]);
  const [failed,setFailed]=useState(false);
  useEffect(()=>setFailed(false),[src]);
  const url=!src||failed?(config.imagens?.instrumento||internalDefault||DEFAULT_INSTRUMENTO_IMAGE):src.startsWith("/")?API_BASE_URL+src:src;
  return <img className="instrumento-cover" src={url} alt={alt} width={960} height={540}
    loading="lazy" onError={()=>{if(!failed)setFailed(true);}}/>;
}
