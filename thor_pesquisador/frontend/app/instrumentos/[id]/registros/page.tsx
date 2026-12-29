"use client";

import Link from "next/link";
import { ArrowLeft, Edit, Eye, FileUp, Plus, Search, SlidersHorizontal, Upload } from "lucide-react";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/app-shell";
import { CrudPagination } from "@/components/crud-pagination";
import { Permission } from "@/components/permission";
import { DynamicField } from "@/components/registro-form";
import { consultarRegistros, excluirRegistrosLote, getSchema, listarExclusoesLote,
  publicarRegistrosLote, restaurarExclusaoLote, type ExclusaoLote } from "@/lib/api";
import { StatusBadge } from "@/components/status-badge";
import type { InstrumentoCampo, Registro } from "@/types/domain";
import { criarUuid } from "@/lib/uuid";

type Filters = { q: string; status: string; filtros: Record<string, unknown> };
const EMPTY_FILTERS: Filters = { q: "", status: "", filtros: {} };

export default function RegistrosPage() {
  const { id } = useParams<{ id: string }>();
  return <RegistrosList key={id} id={id}/>;
}

function RegistrosList({ id }: { id: string }) {
  const [nome, setNome] = useState("");
  const [campos, setCampos] = useState<InstrumentoCampo[]>([]);
  const [items, setItems] = useState<Registro[]>([]);
  const [total, setTotal] = useState(0);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [draftFilters, setDraftFilters] = useState(EMPTY_FILTERS);
  const [advanced, setAdvanced] = useState(false);
  const [pageIndex, setPageIndex] = useState(0);
  const [pageSize, setPageSize] = useState(20);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [schemaError, setSchemaError] = useState("");
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [batchBusy, setBatchBusy] = useState(false);
  const [batchMessage, setBatchMessage] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const busy = loading;
  const base = `/instrumentos/${id}/registros`;
  const refreshList = useCallback(() => setReloadKey(value => value + 1), []);

  useEffect(() => {
    let current = true;
    setNome(""); setCampos([]); setSchemaError("");
    getSchema(id).then(schema => {
      if (current) { setNome(schema.nome); setCampos(schema.campos); }
    }).catch(err => {
      if (current) setSchemaError(err instanceof Error ? err.message : "Falha ao carregar campos.");
    });
    return () => { current = false; };
  }, [id]);

  useEffect(() => {
    let current = true;
    setLoading(true); setError("");
    consultarRegistros(id, { ...filters, limit: pageSize, offset: pageIndex * pageSize })
      .then(page => {
        if (!current) return;
        setItems(page.items); setTotal(page.total);
        const lastPage = Math.max(0, Math.ceil(page.total / pageSize) - 1);
        if (pageIndex > lastPage) setPageIndex(lastPage);
      })
      .catch(err => {
        if (current) { setItems([]); setTotal(0); setError(err instanceof Error ? err.message : "Falha ao carregar registros."); }
      })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [id, filters, pageIndex, pageSize, reloadKey]);

  useEffect(() => {
    setSelected(new Set());
  }, [id, filters]);

  function buscar(event: React.FormEvent) {
    event.preventDefault();
    if (busy) return;
    setPageIndex(0);
    setFilters({ ...draftFilters, q: draftFilters.q.trim(), filtros: { ...draftFilters.filtros } });
  }

  function clear() {
    setDraftFilters(EMPTY_FILTERS); setFilters({ ...EMPTY_FILTERS }); setPageIndex(0);
  }

  function toggleSelected(registroId: string) {
    setSelected(previous => {
      const next = new Set(previous);
      if (next.has(registroId)) next.delete(registroId);
      else next.add(registroId);
      return next;
    });
  }

  function togglePage() {
    setSelected(previous => {
      const pageIds = items.map(item => item.id);
      const allSelected = pageIds.length > 0 && pageIds.every(itemId => previous.has(itemId));
      const next = new Set(previous);
      pageIds.forEach(itemId => allSelected ? next.delete(itemId) : next.add(itemId));
      return next;
    });
  }

  async function publicarSelecionados(todos = false) {
    if (!todos && selected.size === 0) return;
    const confirmMessage = todos
      ? "Publicar todos os registros deste instrumento sem passar pelo fluxo de revisao?"
      : `Publicar ${selected.size} registro(s) selecionado(s) sem passar pelo fluxo de revisao?`;
    if (!window.confirm(confirmMessage)) return;
    setBatchBusy(true); setBatchMessage(""); setError("");
    try {
      const result = await publicarRegistrosLote(id, {
        operacao_id: criarUuid(),
        todos,
        ...(todos ? {} : { registro_ids: Array.from(selected) }),
        justificativa: todos
          ? "Publicacao direta de todos os registros."
          : "Publicacao direta dos registros selecionados.",
      });
      setBatchMessage(`${result.processados} publicado(s); ${result.ignorados} ignorado(s).`);
      setSelected(new Set());
      setReloadKey(value => value + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao publicar registros.");
    } finally {
      setBatchBusy(false);
    }
  }

  const listagem = campos.filter(campo => campo.aparece_listagem);
  const pagination = <CrudPagination total={total} pageIndex={pageIndex} pageSize={pageSize} loading={busy}
    onPageChange={setPageIndex} onPageSizeChange={value => { setPageSize(value); setPageIndex(0); }}/>;

  return <AppShell><div className="stack">
    <div className="row">
      <div className="page-heading"><h1>Registros</h1><p className="muted">{nome}</p>
        <p className="muted">{loading ? "Carregando..." : `${total} registros encontrados`}</p></div>
      <div className="actions">
        <Link className="button secondary" href="/instrumentos"><ArrowLeft size={16}/>Voltar</Link>
        <Permission acao="registros_incluir" instrumentoId={id}>
          <Link className="button secondary" href={base + "/importacoes"} title="Importacoes"><FileUp size={18}/>Importacoes</Link>
        </Permission>
        <Permission acao="registros_incluir" instrumentoId={id}>
          <Link className="button" href={base + "/novo"}><Plus size={18}/>Novo registro</Link>
        </Permission>
      </div>
    </div>
    <section className="panel stack">
      <form className="stack crud-search-form" onSubmit={buscar}>
        <div className="row">
          <label className="field search-field"><span>Busca simples</span>
            <input className="input" value={draftFilters.q} placeholder="Busca simples" maxLength={1000}
              onChange={e => setDraftFilters({ ...draftFilters, q: e.target.value })}/></label>
          <div className="actions">
            <button className="button" type="submit" disabled={busy}><Search size={18}/>Buscar</button>
            <button className="icon-button" type="button" title="Filtros avancados" aria-label="Filtros avancados"
              aria-expanded={advanced} onClick={() => setAdvanced(value => !value)}><SlidersHorizontal size={18}/></button>
            <button className="button secondary" type="button" disabled={busy} onClick={clear}><SlidersHorizontal size={18}/>Limpar filtros</button>
          </div>
        </div>
        {advanced && <div className="grid">
          <label className="field"><span>Status</span><select className="select" aria-label="Status" value={draftFilters.status}
            onChange={e => setDraftFilters({ ...draftFilters, status: e.target.value })}>
            <option value="">Todos</option><option value="ATIVO">ATIVO</option><option value="INATIVO">INATIVO</option>
          </select></label>
          {campos.filter(campo => campo.aparece_busca).map(campo => <DynamicField key={campo.id}
            campo={campo} filter value={draftFilters.filtros[campo.chave]}
            onChange={value => setDraftFilters(previous => ({ ...previous, filtros: { ...previous.filtros, [campo.chave]: value } }))}/>)}
        </div>}
      </form>
      {(error || schemaError) && <p className="error" role="alert">{error || schemaError}</p>}
      {batchMessage && <p className="muted" role="status">{batchMessage}</p>}
      <Permission acao="publicar" instrumentoId={id}>
        <div className="actions">
          <button className="button secondary" type="button" disabled={batchBusy || !items.length} onClick={togglePage}>
            {items.length > 0 && items.every(item => selected.has(item.id)) ? "Desmarcar pagina" : "Selecionar pagina"}
          </button>
          <button className="button secondary" type="button" disabled={batchBusy || selected.size === 0}
            onClick={() => publicarSelecionados(false)}><Upload size={16}/>Publicar selecionados ({selected.size})</button>
          <button className="button" type="button" disabled={batchBusy}
            onClick={() => publicarSelecionados(true)}><Upload size={16}/>Publicar todos</button>
        </div>
      </Permission>
      {pagination}
      <div className="table-wrap"><table className="table" aria-busy={busy}>
        <thead><tr>
          <th><input type="checkbox" aria-label="Selecionar todos da pagina"
            checked={items.length > 0 && items.every(item => selected.has(item.id))}
            disabled={busy || !items.length} onChange={togglePage}/></th>
          {listagem.length ? listagem.map(campo => <th key={campo.id}>{campo.nome}</th>) : <th>Registro</th>}
          <th>Status</th><th>Estado</th><th className="crud-actions-heading">Acoes</th></tr></thead>
        <tbody>{items.map(item => {
          const path = base + "/" + encodeURIComponent(item.id);
          return <tr key={item.id}>
            <td><input type="checkbox" aria-label={`Selecionar registro ${item.id}`}
              checked={selected.has(item.id)} onChange={() => toggleSelected(item.id)}
              disabled={batchBusy}/></td>
            {listagem.length ? listagem.map((campo, index) => <td key={campo.id}>{index === 0 ?
              <Link className="crud-record-link" href={path}>{formatValue(item.dados[campo.chave])}</Link> :
              formatValue(item.dados[campo.chave])}</td>) :
              <td><Link className="crud-record-link" href={path}>{item.id}</Link></td>}
            <td><StatusBadge value={item.status}/></td>
            <td><StatusBadge value={item.status_editorial}/></td>
            <td><div className="actions">
              <Link className="icon-button" title="Visualizar registro" aria-label="Visualizar registro" href={path}><Eye size={16}/></Link>
              {item.status_editorial !== "ARQUIVADO" && <Permission acao="registros_editar" instrumentoId={id}>
                <Link className="icon-button" title="Editar registro" aria-label="Editar registro" href={path + "/editar"}><Edit size={16}/></Link>
              </Permission>}
            </div></td>
          </tr>;
        })}
        {!items.length && <tr><td colSpan={Math.max(1, listagem.length) + 4} className="muted">
          {loading ? "Carregando..." : error ? "Listagem indisponivel." : "Nenhum registro encontrado."}
        </td></tr>}
        </tbody>
      </table></div>
      {pagination}
      <Permission acao="registros_excluir" instrumentoId={id}>
        <ExclusaoLotePanel instrumentoId={id} onChanged={refreshList}
          selectedIds={Array.from(selected)} onClearSelection={() => setSelected(new Set())}/>
      </Permission>
    </section>
  </div></AppShell>;
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "-";
  if (Array.isArray(value)) return value.map(formatValue).join(", ");
  if (typeof value === "boolean") return value ? "Sim" : "Nao";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function ExclusaoLotePanel({ instrumentoId, selectedIds, onClearSelection, onChanged }: {
  instrumentoId: string;
  selectedIds: string[];
  onClearSelection: () => void;
  onChanged: () => void;
}) {
  const [instrumentName, setInstrumentName] = useState("");
  const [eligibleCount, setEligibleCount] = useState(0);
  const [jobs, setJobs] = useState<ExclusaoLote[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const previous = useRef<Record<string, string>>({});

  useEffect(() => {
    let active = true;
    async function refresh() {
      try {
        const result = await listarExclusoesLote(instrumentoId);
        if (!active) return;
        setError("");
        setInstrumentName(result.instrumento_nome);
        setEligibleCount(result.total_elegiveis);
        setJobs(result.items);
        for (const job of result.items) {
          const before = previous.current[job.id];
          if ((!before || before !== job.status) &&
              (job.status === "CONCLUIDA" || job.status === "RESTAURADA")) onChanged();
          previous.current[job.id] = job.status;
        }
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : "Falha ao carregar lixeira.");
      }
    }
    void refresh();
    const timer = window.setInterval(() => { void refresh(); }, 3000);
    return () => { active = false; window.clearInterval(timer); };
  }, [instrumentoId, onChanged]);

  async function excluir(todos: boolean) {
    const ids = todos ? [] : selectedIds;
    if (!todos && (!ids.length || ids.length > 10000)) return;
    const confirmation = todos
      ? window.prompt(
        `Esta acao excluira ate ${eligibleCount} registro(s) de "${instrumentName}" e os retirara da consulta/publicacao. Eles poderao ser restaurados por 30 dias. Digite o nome exato do instrumento para continuar:`,
        "")
      : window.prompt(
        `Esta acao excluira ${ids.length} registro(s) selecionado(s). Eles poderao ser restaurados por 30 dias. Digite EXCLUIR para continuar:`,
        "");
    if (confirmation === null) return;
    setBusy(true); setError("");
    try {
      await excluirRegistrosLote(instrumentoId, {
        operacao_id: criarUuid(), todos,
        ...(todos ? {} : { registro_ids: ids }),
        confirmacao: confirmation,
      });
      onClearSelection();
      await listarExclusoesLote(instrumentoId).then(result => setJobs(result.items));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Falha ao iniciar a exclusao em lote.");
    } finally {
      setBusy(false);
    }
  }

  async function restaurar(job: ExclusaoLote) {
    if (!window.confirm(`Restaurar os registros excluidos nesta operacao? O prazo termina em ${job.expira_em ? new Date(job.expira_em).toLocaleString("pt-BR") : "30 dias apos a conclusao"}.`)) return;
    setBusy(true); setError("");
    try {
      await restaurarExclusaoLote(instrumentoId, job.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Falha ao iniciar a restauracao.");
    } finally {
      setBusy(false);
    }
  }

  const active = jobs.some(job => ["PENDENTE", "EXCLUINDO", "RESTAURANDO"].includes(job.status));
  return <details className="panel stack">
    <summary className="crud-record-link">Acoes raras de exclusao e recuperacao</summary>
    <p className="muted">A exclusao remove os registros da consulta e publicacao. O lote fica recuperavel por 30 dias apos concluir; imagens e dados sao preservados nesse periodo.</p>
    <div className="actions">
      <button className="button secondary" type="button" disabled={busy || active || !selectedIds.length || selectedIds.length > 10000}
        onClick={() => void excluir(false)}>Excluir selecionados ({selectedIds.length})</button>
      <button className="button danger" type="button" disabled={busy || active || eligibleCount === 0}
        onClick={() => void excluir(true)}>Excluir todos do instrumento ({eligibleCount})</button>
    </div>
    {active && <p className="muted" role="status">Operacao em andamento. Esta lista atualiza automaticamente.</p>}
    {error && <p className="error" role="alert">{error}</p>}
    {jobs.map(job => <div className="row" key={job.id}>
      <span>{job.modo === "INSTRUMENTO" ? "Instrumento inteiro" : "Selecionados"} · {job.status} · {job.processados}/{job.total} excluidos
        {job.ignorados > 0 ? ` · ${job.ignorados} ignorados` : ""}
        {job.status === "RESTAURANDO" ? ` · ${job.restaurados} restaurados` : ""}
        {job.expira_em ? ` · recuperavel ate ${new Date(job.expira_em).toLocaleDateString("pt-BR")}` : ""}
      </span>
      {job.pode_restaurar && <button className="button secondary" type="button" disabled={busy || active}
        onClick={() => void restaurar(job)}>Restaurar lote</button>}
      {job.erro && <span className="error">{job.erro}</span>}
    </div>)}
  </details>;
}
