"use client";
import Link from "next/link";
import {useEffect,useState} from "react";
import {Save,Archive} from "lucide-react";
import {AppShell} from "./app-shell";
import {Permission,usePermission} from "./permission";
import {request,downloadFile} from "@/lib/api";
import {Colors,PortalImages,PortalConfig,SystemConfig,VisualIdentity,defaults,defaultHeader,normalizeConfig,presets,portalStyle,headerStyle,imageSpecs,logoBounds} from "@/lib/portal";
import {colorErrors} from "@/lib/portal-colors.mjs";

type Scope="portal"|"area_interna";
const labels:Record<keyof Colors,string>={primaria:"Primaria",secundaria:"Secundaria",destaque:"Destaque",fundo:"Fundo",texto:"Texto"};
export function PortalSettings(){return <AppShell><Permission acao="portal_configuracao_consultar"><Settings/></Permission></AppShell>;}
export const SystemSettings=PortalSettings;
function Settings(){
  const canEdit=usePermission("portal_configuracao_editar");
  const [form,setForm]=useState<SystemConfig>(()=>normalizeConfig(defaults)),[saved,setSaved]=useState<SystemConfig>(()=>normalizeConfig(defaults));
  const [scope,setScope]=useState<Scope>("portal"),[loaded,setLoaded]=useState(false),[loading,setLoading]=useState(true),[busy,setBusy]=useState(false);
  const [error,setError]=useState(""),[notice,setNotice]=useState("");
  const visual:VisualIdentity=scope==="portal"?{cores:form.cores,imagens:form.imagens,cabecalho:form.cabecalho}:form.area_interna;
  const scopeName=scope==="portal"?"Portal":"Area interna";
  function updateVisual(value:VisualIdentity){setForm(current=>scope==="portal"?{...current,...value}:{...current,area_interna:value});setNotice("");}
  useEffect(()=>{
    let live=true;
    request<PortalConfig>("/configuracao").then(value=>{if(live){const config=normalizeConfig(value);setForm(config);setSaved(config);setLoaded(true);}}).catch(e=>{if(live)setError(e.message);}).finally(()=>{if(live)setLoading(false);});
    return()=>{live=false;};
  },[]);
  async function validate(value:unknown){return normalizeConfig(await request<PortalConfig>("/configuracao/validar",{method:"POST",body:JSON.stringify(value)}));}
  async function importFile(file?:File){
    if(!file)return;setBusy(true);setError("");setNotice("");
    try{if(file.size>16*1024*1024)throw new Error("O arquivo deve ter ate 16 MiB.");
      const result=await validate(JSON.parse((await file.text()).replace(/^\uFEFF/,"")));
      setForm({...result,versao:saved.versao});setNotice("Arquivo importado para a previa. Clique em Salvar configuracao para aplicar.");
    }catch(e){setError(e instanceof Error?e.message:"Arquivo invalido.");}finally{setBusy(false);}
  }
  async function uploadImage(key:keyof PortalImages,file?:File){
    if(!file)return;setBusy(true);setError("");setNotice("");
    try{
      if(file.size>1024*1024)throw new Error("A imagem deve ter ate 1 MiB.");
      const image=await new Promise<string>((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result));reader.onerror=()=>reject(new Error("Falha ao ler a imagem."));reader.readAsDataURL(file);});
      const size=await new Promise<{width:number;height:number}>((resolve,reject)=>{const decoded=new Image();decoded.onload=()=>resolve({width:decoded.naturalWidth,height:decoded.naturalHeight});decoded.onerror=()=>reject(new Error("Imagem invalida."));decoded.src=image;});
      const spec=imageSpecs[key];
      if(key==="logo"){if(size.width<logoBounds.minWidth||size.width>logoBounds.maxWidth||size.height<logoBounds.minHeight||size.height>logoBounds.maxHeight||size.width<size.height)throw new Error("Logo: recomendado 320 x 160 pixels; use imagem horizontal com largura de 64 a 2048 e altura de 32 a 512 pixels.");}else if(size.width!==spec.width||size.height!==spec.height)throw new Error(`${spec.label}: use ${spec.width} x ${spec.height} pixels. Selecionada: ${size.width} x ${size.height}.`);
      const nextVisual={...visual,imagens:{...visual.imagens,[key]:image}};
      const next=scope==="portal"?{...form,...nextVisual}:{...form,area_interna:nextVisual};
      setForm(await validate({formato:"thor-sistema",versao_arquivo:2,configuracao:next}));
      setNotice("Imagem carregada na previa. Salve a configuracao para aplicar.");
    }catch(e){setError(e instanceof Error?e.message:"Imagem invalida.");}finally{setBusy(false);}
  }
  async function save(event:React.FormEvent){
    event.preventDefault();if(busy)return;setError("");setNotice("");
    for(const [name,identity] of [["Portal",{cores:form.cores,cabecalho:form.cabecalho}],["Area interna",form.area_interna]] as const){
      if(Object.keys(colorErrors(identity.cores)).length){setError(`${name}: revise as cores e o contraste minimo de 4,5:1.`);return;}
      if(Object.keys(colorErrors({primaria:identity.cabecalho.texto,secundaria:identity.cabecalho.texto,destaque:identity.cabecalho.texto,texto:identity.cabecalho.texto,fundo:identity.cabecalho.fundo})).length){setError(`${name}: revise o contraste entre texto e fundo do cabecalho.`);return;}
    }
    setBusy(true);
    try{const result=normalizeConfig(await request<PortalConfig>("/configuracao",{method:"PUT",body:JSON.stringify({...form,nome_instituicao:form.nome_instituicao.trim()})}));setForm(result);setSaved(result);setNotice("Configuracao salva.");window.dispatchEvent(new Event("thor:configuracao"));}
    catch(e){setError(e instanceof Error?e.message:"Falha ao salvar.");}finally{setBusy(false);}
  }
  return <div className="stack">
    <div className="row"><h1>Configuracao geral do sistema</h1><Link className="button secondary" href="/dashboard">Voltar</Link></div>
    <section className="panel stack">{loading&&<p role="status">Carregando...</p>}
      {loaded&&<form className="stack" onSubmit={save}>
        <div className="actions"><button className="button secondary" type="button" disabled={busy} onClick={()=>{setError("");void downloadFile("/configuracao/exportar","configuracao-sistema.json").catch(e=>setError(e.message));}}>Exportar configuracao salva</button>
          {canEdit&&<label className="field">Importar configuracao (JSON)<input className="input" type="file" accept=".json,application/json" disabled={busy} onChange={e=>{void importFile(e.target.files?.[0]);e.target.value="";}}/></label>}</div>
        <fieldset className="stack conformidade-fields" disabled={busy||!canEdit}><label className="field"><span>Nome da instituicao *</span><input className="input" required minLength={3} maxLength={150} value={form.nome_instituicao} onChange={e=>setForm({...form,nome_instituicao:e.target.value})}/><small>Nome geral, utilizado no portal e na area interna.</small></label></fieldset>
        <nav className="actions" aria-label="Partes da configuracao"><button className={"button "+(scope==="portal"?"":"secondary")} type="button" aria-pressed={scope==="portal"} disabled={busy} onClick={()=>setScope("portal")}>Configuracao do portal</button><button className={"button "+(scope==="area_interna"?"":"secondary")} type="button" aria-pressed={scope==="area_interna"} disabled={busy} onClick={()=>setScope("area_interna")}>Configuracao da area interna</button></nav>
        <fieldset className="stack conformidade-fields" disabled={busy||!canEdit}>
          <h2>{scopeName}: identidade visual</h2>
          <label className="field">Paleta - {scopeName}<select className="select" aria-label={`Paleta - ${scopeName}`} value={Object.keys(presets).find(name=>(Object.keys(labels) as (keyof Colors)[]).every(key=>presets[name][key]===visual.cores[key]))||""} onChange={e=>{if(presets[e.target.value])updateVisual({...visual,cores:{...presets[e.target.value]}});}}><option value="">Personalizada</option>{Object.keys(presets).map(name=><option key={name}>{name}</option>)}</select></label>
          <div className="grid">{(Object.keys(labels) as (keyof Colors)[]).map(key=><ColorField key={key} label={`${scopeName} - ${labels[key]}`} value={visual.cores[key]} onChange={value=>updateVisual({...visual,cores:{...visual.cores,[key]:value}})}/>)}</div>
          <h3>Cabecalho</h3><div className="grid"><ColorField label={`${scopeName} - Fundo do cabecalho`} value={visual.cabecalho.fundo} onChange={value=>updateVisual({...visual,cabecalho:{...visual.cabecalho,fundo:value}})}/><ColorField label={`${scopeName} - Texto do cabecalho`} value={visual.cabecalho.texto} onChange={value=>updateVisual({...visual,cabecalho:{...visual.cabecalho,texto:value}})}/></div>
          <label className="branding-checkbox"><input type="checkbox" checked={visual.cabecalho.ocultar_nome} onChange={e=>updateVisual({...visual,cabecalho:{...visual.cabecalho,ocultar_nome:e.target.checked}})}/>Ocultar nome da instituicao no cabecalho - {scopeName}</label>
          <h3>Imagens</h3><p>PNG, JPEG ou WebP, ate 1 MiB por arquivo. Use as dimensoes indicadas; o logo aceita os limites informados preservando sua proporcao. As imagens sao publicas e acompanham a exportacao. Enviar ou remover so altera a previa ate salvar.</p>
          <div className="grid branding-images">{(Object.keys(imageSpecs) as (keyof PortalImages)[]).map(key=>{const spec=imageSpecs[key],src=visual.imagens[key]||((key==="login"||key==="portal")?"/images/login_pesquisador.png":key==="instrumento"?"/images/login-digital-archive.png":null);return <div className="field stack" key={key}>
            <label className="field"><span>{spec.label} - {scopeName}</span><small>{key==="logo"?"Recomendado 320 x 160 pixels; horizontal, largura 64 a 2048 e altura 32 a 512 pixels; ate 1 MiB.":`${spec.width} x ${spec.height} pixels; ate 1 MiB.`}</small><input className="input" type="file" accept="image/png,image/jpeg,image/webp" onChange={e=>{void uploadImage(key,e.target.files?.[0]);e.target.value="";}}/></label>
            {key==="portal"&&<small>{scope==="portal"?"Fundo da area principal, por tras da caixa de busca.":"Faixa visual acima do conteudo da area interna."}</small>}
            {src?<img className="branding-image-preview" src={src} alt={`${spec.label} - previa`}/>:<div className="branding-image-empty">Nenhuma imagem personalizada.</div>}
            <button className="button secondary" type="button" disabled={!visual.imagens[key]} onClick={()=>updateVisual({...visual,imagens:{...visual.imagens,[key]:null}})}>Remover {spec.label.toLowerCase()}</button>
          </div>;})}</div>
        </fieldset>
        <section className="stack"><h2>Previa - {scopeName}</h2><div className="portal portal-preview stack" style={portalStyle(visual.cores)}>
          <div className="branding-preview-header" style={headerStyle(visual.cabecalho,visual.imagens)}>{visual.imagens.logo?<img className="institution-logo" src={visual.imagens.logo} alt="Logo - previa"/>:<Archive size={24}/>}{!visual.cabecalho.ocultar_nome&&<strong>{form.nome_instituicao}</strong>}</div>
          <div className={"branding-preview-main "+(visual.imagens.portal?"has-image":"")} style={visual.imagens.portal?{backgroundImage:`linear-gradient(#0009,#0009),url("${visual.imagens.portal}")`}:undefined}><h3>{form.nome_instituicao||"Instituicao"}</h3><p>{scope==="portal"?"Instrumentos de pesquisa":"Area interna"}</p></div>
          <div className="actions"><span className="button">{scope==="portal"?"Pesquisar":"Salvar"}</span><span className="portal-text-link">{scope==="portal"?"Instrumentos publicados":"Gestao de instrumentos"}</span></div></div></section>
        {error&&<p className="error" role="alert">{error}</p>}{notice&&<p role="status">{notice}</p>}
        <div className="actions"><Permission acao="portal_configuracao_editar"><button className="button" type="submit" disabled={busy}><Save size={16}/>{busy?"Aguarde...":"Salvar configuracao"}</button><button className="button secondary" type="button" disabled={busy} onClick={()=>{if(window.confirm("Restaurar as cores desta area?"))updateVisual({...visual,cores:{...defaults.cores},cabecalho:{...defaultHeader}});}}>Restaurar cores desta area</button></Permission><button className="button secondary" type="button" disabled={busy} onClick={()=>{setForm(saved);setError("");setNotice("");}}>Cancelar</button></div>
      </form>}{!loaded&&error&&<p className="error" role="alert">{error}</p>}
    </section></div>;
}
function ColorField({label,value,onChange}:{label:string;value:string;onChange:(value:string)=>void}){
  return <div className="field"><label htmlFor={label}>{label}</label><div className="portal-color-field"><input type="color" aria-label={`Selecionar cor ${label}`} value={/^#[0-9a-f]{6}$/i.test(value)?value:"#000000"} onChange={e=>onChange(e.target.value)}/><input className="input" id={label} aria-label={label} required pattern="#[0-9a-fA-F]{6}" maxLength={7} value={value} onChange={e=>onChange(e.target.value)}/></div></div>;
}