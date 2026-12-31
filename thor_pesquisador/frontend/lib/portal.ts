import type { CSSProperties } from "react";

export type Colors={primaria:string;secundaria:string;destaque:string;fundo:string;texto:string};
export type PortalImages={login?:string|null;portal?:string|null;instrumento?:string|null;cabecalho?:string|null;logo?:string|null};
export type HeaderConfig={fundo:string;texto:string;ocultar_nome:boolean};
export type VisualIdentity={cores:Colors;imagens:PortalImages;cabecalho:HeaderConfig};
export type PortalConfig={nome_instituicao:string;cores:Colors;versao:number;imagens?:PortalImages;cabecalho?:HeaderConfig;area_interna?:VisualIdentity};
export type SystemConfig=PortalConfig&{imagens:PortalImages;cabecalho:HeaderConfig;area_interna:VisualIdentity};
export type PortalState={autenticado:boolean;nome?:string;visitante?:boolean;area_interna?:boolean;destino_interno?:string};
export type CatalogItem={id:string;nome:string;tipo:string;descricao?:string|null;imagem_card_url?:string|null};
export const defaults:PortalConfig={nome_instituicao:"Thor Pesquisador",versao:1,cores:{
  primaria:"#0e6496",secundaria:"#235347",destaque:"#8f2453",fundo:"#ffffff",texto:"#17232d"}};
export const defaultHeader:HeaderConfig={fundo:"#ffffff",texto:"#17232d",ocultar_nome:false};
export function normalizeConfig(config:PortalConfig):SystemConfig{
  return {...config,imagens:config.imagens||{},cabecalho:{...defaultHeader,...config.cabecalho},
    area_interna:{cores:{...defaults.cores,...config.area_interna?.cores},imagens:config.area_interna?.imagens||{},cabecalho:{...defaultHeader,...config.area_interna?.cabecalho}}};
}
export const imageSpecs:Record<keyof PortalImages,{label:string;width:number;height:number}>={
  login:{label:"Imagem da tela de login",width:1920,height:1080},
  portal:{label:"Imagem da area principal",width:1920,height:600},
  instrumento:{label:"Imagem padrao dos instrumentos",width:960,height:540},
  cabecalho:{label:"Imagem do cabecalho",width:1920,height:160},
  logo:{label:"Logo da instituicao",width:320,height:160}
};
export const logoBounds={minWidth:64,minHeight:32,maxWidth:2048,maxHeight:512};
export function headerStyle(header:HeaderConfig,images:PortalImages):CSSProperties{
  return {backgroundColor:header.fundo,color:header.texto,
    backgroundImage:images.cabecalho?`url("${images.cabecalho}")`:undefined,
    backgroundSize:"cover",backgroundPosition:"center","--header-text":header.texto} as CSSProperties;
}
export const types:Record<string,string>={GUIA:"Guia",INVENTARIO:"Inventario",CATALOGO:"Catalogo",INDICE:"Indice",BASE_TEMATICA:"Base tematica",OUTRO:"Outro"};
export const presets:Record<string,Colors>={
  Institucional:defaults.cores,
  APESP:{primaria:"#9c441b",secundaria:"#393f57",destaque:"#333333",fundo:"#ffffff",texto:"#262626"},
  Floresta:{primaria:"#246044",secundaria:"#344b63",destaque:"#883550",fundo:"#ffffff",texto:"#17232d"},
  Vinho:{primaria:"#842c4b",secundaria:"#345b63",destaque:"#755100",fundo:"#ffffff",texto:"#241c26"}
};

function hsl(value:string) {
  const hex=/^#[0-9a-f]{6}$/i.test(value)?value:"#0e6496";
  const [r,g,b]=[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16)/255);
  const max=Math.max(r,g,b),min=Math.min(r,g,b),delta=max-min,l=(max+min)/2;
  const s=delta===0?0:delta/(1-Math.abs(2*l-1));
  const h=delta===0?0:max===r?60*(((g-b)/delta+6)%6):max===g?60*((b-r)/delta+2):60*((r-g)/delta+4);
  return h.toFixed(2)+" "+(s*100).toFixed(2)+"% "+(l*100).toFixed(2)+"%";
}
export function portalStyle(colors:Colors):CSSProperties {
  return {"--primary":hsl(colors.primaria),"--primary-foreground":hsl(colors.fundo),
    "--secondary":hsl(colors.secundaria),"--secondary-foreground":hsl(colors.fundo),"--accent":hsl(colors.destaque),"--accent-foreground":hsl(colors.fundo),
    "--background":hsl(colors.fundo),"--card":hsl(colors.fundo),"--foreground":hsl(colors.texto),
    "--card-foreground":hsl(colors.texto),"--muted-foreground":hsl(colors.texto),
    "--ring":hsl(colors.destaque),"--portal-secondary":colors.secundaria,"--portal-accent":colors.destaque} as CSSProperties;
}
