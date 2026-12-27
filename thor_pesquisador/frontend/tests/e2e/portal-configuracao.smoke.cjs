const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "@playwright/test");
const base = process.env.BASE_URL, api = process.env.API_URL;
assert.ok(base && api && process.env.THOR_E2E_ISOLATED === "true", "Use bancos isolados.");

(async()=>{
  const browser = await chromium.launch({headless:true});
  const context = await browser.newContext({viewport:{width:1440,height:1000},acceptDownloads:true});
  const page = await context.newPage(), errors=[];
  page.on("pageerror", error=>errors.push(error.message));
  const endpoint=api+"/publico/configuracao";
  let original, instrument;
  async function json(response){assert.ok(response.ok(),await response.text());return response.json();}
  async function save(){
    const pending=page.waitForResponse(r=>r.url()===endpoint+"/administracao"&&r.request().method()==="PUT");
    await page.getByRole("button",{name:"Salvar configuracao",exact:true}).click();
    return json(await pending);
  }
  try{
    await page.goto(base+"/login");
    await page.getByRole("button",{name:"Entrar em desenvolvimento",exact:true}).click();
    await page.waitForURL("**/dashboard");
    original=await json(await context.request.get(endpoint+"/administracao"));
    instrument=await json(await context.request.post(api+"/instrumentos",{data:{nome:"Portal imagens "+Date.now(),tipo:"CATALOGO",visibilidade:"PUBLICO"}}));
    const prefix=api+"/instrumentos/"+instrument.id;
    await json(await context.request.post(prefix+"/campos",{data:{nome:"Titulo",chave:"titulo",tipo:"TEXTO_CURTO",exibir_publico:true}}));
    for(const action of ["enviar-revisao","aprovar","publicar"]){
      const current=await json(await context.request.get(prefix));
      await json(await context.request.post(prefix+"/editorial/"+action,{data:{versao:current.versao??current.versao_editorial,operacao_id:crypto.randomUUID(),justificativa:"Teste isolado de configuracao"}}));
    }
    await page.goto(base+"/portal/configuracao");
    const preset=path.resolve(__dirname,"../../../configuracoes/portal/portal-apesp.json");
    const document=JSON.parse(fs.readFileSync(preset,"utf8").replace(/^\uFEFF/,""));
    const pending=page.waitForResponse(r=>r.url()===endpoint+"/validar");
    await page.getByLabel("Importar configuracao (JSON)").setInputFiles({name:"apesp.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(document))});
    await json(await pending);
    await page.getByText("Arquivo importado para a previa.",{exact:false}).waitFor();
    assert.deepEqual(await json(await context.request.get(endpoint)),original);
    // Tiny valid PNG; server verifies and strips metadata.
    const image=Buffer.from("iVBORw0KGgoAAAANSUhEUgAAABgAAAAQCAIAAACDRijCAAAAGklEQVR4nGP8z0AdwEQlc0YNGjVo1KARaxAA2D0BHwIRnKYAAAAASUVORK5CYII=","base64");
    for(const label of ["Imagem da tela de login","Imagem da tela do portal","Imagem padrao dos instrumentos"]){
      const checked=page.waitForResponse(r=>r.url()===endpoint+"/validar");
      await page.getByLabel(label,{exact:true}).setInputFiles({name:"imagem.png",mimeType:"image/png",buffer:image});
      await json(await checked);
      await page.getByText("Imagem carregada na previa.",{exact:false}).waitFor();
    }
    const saved=await save();
    assert.equal(saved.cores.primaria,"#9c441b");
    assert.ok(Object.values(saved.imagens).every(value=>value?.startsWith("data:image/png;base64,")));
    const downloadPromise=page.waitForEvent("download");
    await page.getByRole("button",{name:"Exportar configuracao salva",exact:true}).click();
    const download=await downloadPromise;
    const exported=JSON.parse(fs.readFileSync(await download.path(),"utf8"));
    assert.deepEqual(exported.configuracao,saved);
    await page.screenshot({path:path.join(process.env.TMPDIR||"/tmp","portal-configuracao.png"),fullPage:true});
    const visitor=await browser.newContext();
    const publicPage=await visitor.newPage();
    await publicPage.goto(base+"/login");
    await publicPage.waitForFunction(()=>document.querySelector(".login-hero").style.backgroundImage.includes("data:image/png;base64,"));
    await publicPage.goto(base+"/");
    await publicPage.waitForFunction(()=>document.querySelector(".portal-hero").style.backgroundImage.includes("data:image/png;base64,"));
    await publicPage.waitForFunction(()=>[...document.querySelectorAll(".instrumento-cover")].some(image=>image.src.startsWith("data:image/png;base64,")&&image.naturalWidth>0));
    await page.goto(base+"/instrumentos/"+instrument.id);
    await page.waitForFunction(()=>document.querySelector(".instrumento-cover")?.src.startsWith("data:image/png;base64,"));
    await page.goto(base+"/portal/configuracao");
    await page.getByRole("button",{name:"Remover imagem",exact:true}).first().click();
    const removed=await save();
    assert.equal(removed.imagens.login,null);
    await publicPage.goto(base+"/login");
    await publicPage.waitForFunction(()=>!document.querySelector(".login-hero").style.backgroundImage);
    assert.deepEqual(errors,[]);
    console.log("PASS: importar sem gravar, enviar tres imagens, salvar, exportar com imagens, login, portal, capa padrao publica/interna e remover imagem.");
    await visitor.close();
  }finally{
    if(original){
      const latest=await json(await context.request.get(endpoint+"/administracao"));
      await json(await context.request.put(endpoint+"/administracao",{data:{...original,versao:latest.versao}}));
    }
    if(instrument){
      const prefix=api+"/instrumentos/"+instrument.id;
      const current=await json(await context.request.get(prefix));
      await json(await context.request.post(prefix+"/editorial/arquivar",{data:{
        versao:current.versao_editorial,operacao_id:crypto.randomUUID(),justificativa:"Encerramento do teste isolado"
      }}));
    }
    await browser.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
