"use client";

import { useEffect,useState } from "react";
import { Archive, LogIn, ShieldCheck } from "lucide-react";
import { safeReturnPath } from "@/lib/auth-navigation.mjs";
import { devLogin, getGovbrStart,request } from "@/lib/api";
import { PortalConfig,defaults,portalStyle } from "@/lib/portal";

export default function LoginPage() {
  const [error, setError] = useState("");
  const [config,setConfig]=useState<PortalConfig>(defaults);
  useEffect(()=>{let live=true;request<PortalConfig>("/publico/configuracao",{cache:"no-store"}).then(value=>{if(live)setConfig(value);}).catch(()=>{});return()=>{live=false;};},[]);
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
    <main className="login-page" style={portalStyle(config.cores)}>
      <section className="login-hero" style={config.imagens?.login?{backgroundImage:`linear-gradient(rgba(0,0,0,.76),rgba(0,0,0,.42)),url("${config.imagens.login}")`}:undefined}>
        <div>
          <div className="brand-mark" style={{ background: "rgba(255,255,255,0.16)", marginBottom: 20 }}>
            <Archive size={24} />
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
