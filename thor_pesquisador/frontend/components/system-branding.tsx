"use client";
import {createContext,useContext,useEffect,useState} from "react";
import {request} from "@/lib/api";
import {defaults,normalizeConfig,PortalConfig,portalStyle} from "@/lib/portal";

const Context=createContext(normalizeConfig(defaults));
export function useSystemConfig(){return useContext(Context);}
export function SystemBrandingProvider({children}:{children:React.ReactNode}){
  const [config,setConfig]=useState(()=>normalizeConfig(defaults));
  useEffect(()=>{
    let live=true;
    const refresh=()=>request<PortalConfig>("/configuracao/publica",{cache:"no-store"})
      .then(value=>{if(live)setConfig(normalizeConfig(value));}).catch(()=>{});
    void refresh();
    window.addEventListener("thor:configuracao",refresh);
    window.addEventListener("focus",refresh);
    return()=>{live=false;window.removeEventListener("thor:configuracao",refresh);window.removeEventListener("focus",refresh);};
  },[]);
  useEffect(()=>{
    for(const [key,value] of Object.entries(portalStyle(config.area_interna.cores)))document.documentElement.style.setProperty(key,String(value));
  },[config.area_interna.cores]);
  return <Context.Provider value={config}>{children}</Context.Provider>;
}
