const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||"@playwright/test");
const base=process.env.BASE_URL||"http://localhost:3002",api=process.env.API_URL||"http://localhost:8002/api/v1";
const reports=process.env.TMPDIR||"/tmp",images=process.env.TEST_IMAGES||path.join(reports,"images");
assert.equal(process.env.THOR_E2E_ISOLATED,"true","Use bancos de teste.");

(async()=>{
 const browser=await chromium.launch({headless:true});
 const context=await browser.newContext({viewport:{width:1440,height:1000},acceptDownloads:true});
 const visitor=await browser.newContext({viewport:{width:1440,height:1000}});
 context.setDefaultTimeout(20000);visitor.setDefaultTimeout(20000);
 // The same production frontend image is tested against an isolated API namespace.
 for(const ctx of [context,visitor])await ctx.addInitScript(({api})=>{
  const original=window.fetch.bind(window);
  window.fetch=(input,init)=>original(typeof input==="string"?input.replace("http://localhost:8000/api/v1",api):input,init);
 },{api});
 const page=await context.newPage(),publicPage=await visitor.newPage(),errors=[];
 for(const p of [page,publicPage])p.on("pageerror",e=>errors.push(e.message));
 let original;
 async function json(response){assert.ok(response.ok(),response.status()+": "+await response.text());return response.json();}
 async function save(){
  const pending=page.waitForResponse(r=>r.url()===api+"/configuracao"&&r.request().method()==="PUT");
  await page.getByRole("button",{name:"Salvar configuracao",exact:true}).click();return json(await pending);
 }
 async function upload(label,file){
  const pending=page.waitForResponse(r=>r.url()===api+"/configuracao/validar");
  await page.getByLabel(new RegExp("^"+label)).setInputFiles(path.join(images,file));
  await json(await pending);await page.getByText("Imagem carregada na previa.",{exact:false}).waitFor();
 }
 const specs={login:["Imagem da tela de login",1920,1080],portal:["Imagem da area principal",1920,600],instrumento:["Imagem padrao dos instrumentos",960,540],cabecalho:["Imagem do cabecalho",1920,160],logo:["Logo da instituicao",320,160]};
 try{
  await page.goto(base+"/login");await page.getByRole("button",{name:"Entrar em desenvolvimento",exact:true}).click();await page.waitForURL("**/dashboard");
  original=await json(await context.request.get(api+"/configuracao"));
  console.log("OK: login e configuracao original carregada");
  await page.goto(base+"/portal/configuracao");await page.waitForURL("**/configuracao");
  await page.getByRole("heading",{name:"Configuracao geral do sistema",exact:true}).waitFor();
  await page.getByLabel(/^Imagem da area principal - Portal/).setInputFiles(path.join(images,"invalid.png"));
  await page.getByRole("alert").filter({hasText:"1920 x 600"}).waitFor();
  assert.deepEqual(await json(await context.request.get(api+"/configuracao")),original);
  await page.getByLabel("Nome da instituicao *",{exact:false}).fill("Instituicao de teste visual");
  await page.getByLabel("Paleta - Portal",{exact:true}).selectOption("APESP");
  await page.getByLabel("Portal - Fundo do cabecalho",{exact:true}).fill("#17232d");
  await page.getByLabel("Portal - Texto do cabecalho",{exact:true}).fill("#ffffff");
  await page.getByLabel("Ocultar nome da instituicao no cabecalho - Portal",{exact:true}).check();
  for(const [key,[label,w,h]] of Object.entries(specs)){
   const field=page.locator("label").filter({has:page.getByLabel(new RegExp("^"+label+" - Portal"))}).first();
   assert.ok((await field.innerText()).includes(`${w} x ${h}`));
   await upload(label+" - Portal",`portal-${key}.png`);
  }
  await page.getByRole("button",{name:"Configuracao da area interna",exact:true}).click();
  await page.getByLabel("Paleta - Area interna",{exact:true}).selectOption("Floresta");
  await page.getByLabel("Area interna - Fundo do cabecalho",{exact:true}).fill("#235347");
  await page.getByLabel("Area interna - Texto do cabecalho",{exact:true}).fill("#ffffff");
  for(const [key,[label]] of Object.entries(specs))await upload(label+" - Area interna",`interna-${key}.png`);
  console.log("OK: dez imagens carregadas e validadas na previa");
  assert.deepEqual(await json(await context.request.get(api+"/configuracao")),original);
  const saved=await save();
  console.log("OK: configuracao geral salva");
  assert.equal(saved.cores.primaria,"#9c441b");assert.equal(saved.area_interna.cores.primaria,"#246044");
  await page.waitForFunction(()=>document.querySelector(".sidebar .brand-title")?.textContent==="Instituicao de teste visual");
  await page.waitForFunction(()=>getComputedStyle(document.querySelector(".app-header")).backgroundColor==="rgb(35, 83, 71)");
  assert.equal(await page.locator(".sidebar-brand").evaluate(e=>getComputedStyle(e).backgroundColor),"rgb(35, 83, 71)");
  for(const selector of [".sidebar-brand", ".sidebar-brand .brand-title", ".sidebar-brand .brand-subtitle"])
    assert.equal(await page.locator(selector).evaluate(e=>getComputedStyle(e).color),"rgb(255, 255, 255)");
  assert.ok(await page.locator(".sidebar .internal-logo").count());
  await page.screenshot({path:path.join(reports,"configuracao-interna.png"),fullPage:true});
  await publicPage.goto(base+"/");
  await publicPage.waitForFunction(()=>document.querySelector(".portal-header .institution-logo")?.naturalWidth===320);
  assert.equal(await publicPage.locator(".portal-brand > span").count(),0);
  assert.equal(await publicPage.locator(".portal-brand > svg").count(),0);
  assert.equal(await publicPage.locator(".portal-header").evaluate(e=>getComputedStyle(e).color),"rgb(255, 255, 255)");
  assert.equal(await publicPage.locator(".portal-header").evaluate(e=>getComputedStyle(e).backgroundColor),"rgb(23, 35, 45)");
  assert.ok((await publicPage.locator(".portal-hero").getAttribute("style")).includes(saved.imagens.portal));
  assert.ok((await publicPage.locator(".portal-header").getAttribute("style")).includes(saved.imagens.cabecalho));
  await publicPage.screenshot({path:path.join(reports,"portal-cabecalho.png"),fullPage:true});
  await publicPage.setViewportSize({width:390,height:844});
  assert.ok(await publicPage.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await publicPage.screenshot({path:path.join(reports,"portal-mobile.png"),fullPage:true});
  for(const [suffix,expected] of [["?next=%2Fconsulta",saved.imagens.login],["",saved.area_interna.imagens.login]]){
   await publicPage.goto(base+"/login"+suffix);
   await publicPage.waitForFunction(expected=>document.querySelector(".login-hero")?.style.backgroundImage.includes(expected),expected);
  }
  const pendingDownload=page.waitForEvent("download");await page.getByRole("button",{name:"Exportar configuracao salva",exact:true}).click();
  const exported=JSON.parse(fs.readFileSync(await(await pendingDownload).path(),"utf8"));
  assert.equal(exported.formato,"thor-sistema");assert.equal(exported.versao_arquivo,2);assert.deepEqual(exported.configuracao,saved);
  await page.reload();await page.getByLabel("Nome da instituicao *",{exact:false}).waitFor();
  assert.equal(await page.getByLabel("Nome da instituicao *",{exact:false}).inputValue(),"Instituicao de teste visual");
  const legacy={formato:"thor-portal",versao_arquivo:1,configuracao:{nome_instituicao:"Arquivo legado",versao:1,cores:original.cores,imagens:{login:null,portal:null,instrumento:null}}};
  const checked=page.waitForResponse(r=>r.url()===api+"/configuracao/validar");
  await page.getByLabel("Importar configuracao (JSON)",{exact:true}).setInputFiles({name:"legado.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(legacy))});
  const preview=await json(await checked);assert.deepEqual(preview.area_interna,saved.area_interna);
  assert.deepEqual(await json(await context.request.get(api+"/configuracao")),saved);
  await page.getByRole("button",{name:"Cancelar",exact:true}).click();
  await page.getByLabel("Ocultar nome da instituicao no cabecalho - Portal",{exact:true}).uncheck();
  await page.getByRole("button",{name:"Remover logo da instituicao",exact:true}).click();
  await page.getByRole("button",{name:"Remover imagem do cabecalho",exact:true}).click();await save();
  await publicPage.goto(base+"/");await publicPage.locator(".portal-brand > svg").waitFor();
  await publicPage.waitForFunction(()=>document.querySelector(".portal-brand > span")?.textContent==="Instituicao de teste visual");
  assert.equal(await publicPage.locator(".portal-brand > span").innerText(),"Instituicao de teste visual");
  assert.deepEqual(errors,[]);
  console.log("PASS: duas identidades independentes, dimensoes exibidas/validadas, 10 uploads, cabecalho/logo/ocultar nome, fundo da busca, login por destino, exportar/reimportar/legado, persistencia e mobile.");
 }catch(e){console.error("FAIL: "+e.message);await page.screenshot({path:path.join(reports,"falha.png"),fullPage:true}).catch(()=>{});throw e;}
 finally{
  try{if(original){const latest=await json(await context.request.get(api+"/configuracao"));await json(await context.request.put(api+"/configuracao",{data:{...original,versao:latest.versao}}));}}
  finally{await browser.close();}
 }
})().catch(e=>{console.error(e);process.exitCode=1;});
