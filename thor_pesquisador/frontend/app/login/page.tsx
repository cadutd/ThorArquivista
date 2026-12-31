"use client";

import { useEffect,useState } from "react";
import { Archive, LogIn, ShieldCheck } from "lucide-react";
import { safeReturnPath } from "@/lib/auth-navigation.mjs";
import { devLogin, getGovbrStart,request } from "@/lib/api";
import {portalStyle} from "@/lib/portal";
import {useSystemConfig} from "@/components/system-branding";

export default function LoginPage() {
  const [error, setError] = useState("");
  const config=useSystemConfig();
  const [internal,setInternal]=useState(true);
  useEffect(()=>{setInternal(!safeReturnPath(new URLSearchParams(window.location.search).get("next")).startsWith("/consulta"));},[]);
  const visual=internal?config.area_interna:config;
  const [loading, setLoading] = useState(false);
  const [devEnabled,setDevEnabled]=useState(false);
  useEffect(()=>{let live=true;request<{login_desenvolvimento:boolean}>("/auth/opcoes")
    .then(value=>{if(live)setDevEnabled(value.login_desenvolvimento);}).catch(()=>{});
    return()=>{live=false;};},[]);

  async function loginGovbr() {
    setLoading(true);
    setError("");
    try {
      const next = safeReturnPath(new URLSearchParams(window.location.search).get("next"));
      const result = await getGovbrStart(next);
      window.location.assign(result.authorization_url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao iniciar login.");
    } finally {
      setLoading(false);
    }
  }

  async function loginDev() {
    setLoading(true);
    setError("");
    try {
      await devLogin();
      window.location.assign(safeReturnPath(new URLSearchParams(window.location.search).get("next")));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao entrar em modo desenvolvimento.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-page" style={portalStyle(visual.cores)}>
      <section className="login-hero" style={visual.imagens?.login?{backgroundImage:`linear-gradient(rgba(0,0,0,.76),rgba(0,0,0,.42)),url("${visual.imagens.login}")`}:undefined}>
        <div>
          <div className="brand-mark" style={{ background: "rgba(255,255,255,0.16)", marginBottom: 20 }}>
            {visual.imagens?.logo?<img className="internal-logo" src={visual.imagens.logo} alt="Logo da instituicao"/>:<Archive size={24} />}
          </div>
          <h1>{config.nome_instituicao}</h1>
          <p>
            Instrumentos de pesquisa dinâmicos, consulta estruturada e gestão de registros
            em uma interface integrada ao GOV.BR via CyberArk Identity.
          </p>
        </div>
      </section>

      <section className="login-panel">
        <div className="card" style={{ width: "min(100%, 440px)" }}>
          <div className="card-content stack">
            <div className="metric-icon">
              <ShieldCheck size={20} />
            </div>
            <div>
              <h2 style={{ margin: 0 }}>Entre com sua conta</h2>
              <p className="muted" style={{ margin: "8px 0 0" }}>
                Entre com sua conta GOV.BR para consultar os registros publicados.
              </p>
            </div>
            {error ? <p className="error">{error}</p> : null}
            <button className="button" disabled={loading} onClick={loginGovbr}>
              <LogIn size={18} />
              {loading ? "Abrindo..." : "Entrar com GOV.BR"}
            </button>
            {devEnabled&&<button className="button secondary" disabled={loading} onClick={loginDev}>
              Entrar em desenvolvimento
            </button>}
            {devEnabled&&<div className="panel muted" style={{ fontSize: 12, padding: 12 }}>
              Ambiente local usa login de desenvolvimento. Em homologação e produção, configure as credenciais gov.br.
            </div>}
          </div>
        </div>
      </section>
    </main>
  );
}
