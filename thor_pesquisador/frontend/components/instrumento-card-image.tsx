"use client";
import { useEffect,useState } from "react";
import { API_BASE_URL } from "@/lib/config";
import { usePortal } from "./portal-shell";
import { defaults } from "@/lib/portal";
import { useSystemConfig } from "./system-branding";

export const DEFAULT_INSTRUMENTO_IMAGE="/images/login-digital-archive.png";
export function InstrumentoCardImage({src,alt=""}:{src?:string|null;alt?:string}) {
  const {config}=usePortal();
  const system=useSystemConfig();
  const fallback=config===defaults?system.area_interna.imagens.instrumento:config.imagens?.instrumento;
  const [failed,setFailed]=useState(false);
  useEffect(()=>setFailed(false),[src]);
  const url=!src||failed?(fallback||DEFAULT_INSTRUMENTO_IMAGE):src.startsWith("/")?API_BASE_URL+src:src;
  return <img className="instrumento-cover" src={url} alt={alt} width={960} height={540}
    loading="lazy" onError={()=>{if(!failed)setFailed(true);}}/>;
}
