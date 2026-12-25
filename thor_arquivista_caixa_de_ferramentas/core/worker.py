# Thor Arquivista – Caixa de Ferramentas de Preservação Digital
# Copyright (C) 2025  Carlos Eduardo Carvalho Amand
#
# Este programa é software livre: você pode redistribuí-lo e/ou modificá-lo
# sob os termos da Licença Pública Geral Affero GNU (GNU AGPL), conforme publicada
# pela Free Software Foundation, na versão 3 da Licença, ou (a seu critério)
# qualquer versão posterior.
#
# Este programa é distribuído na esperança de que seja útil,
# mas SEM QUALQUER GARANTIA; sem mesmo a garantia implícita de
# COMERCIALIZAÇÃO ou ADEQUAÇÃO A UM PROPÓSITO PARTICULAR.
# Veja a Licença Pública Geral Affero GNU para mais detalhes.
#
# Você deve ter recebido uma cópia da GNU AGPL junto com este programa.
# Caso contrário, veja <https://www.gnu.org/licenses/>.

# core/worker.py
from __future__ import annotations

import sys
import os
import subprocess
import threading
import traceback
import time
from collections import deque
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, Tuple, List, Optional, Deque

from core.config import AppConfig
from core.jobstore import JobStore
from core.worker_process import WorkerProcess, process_identity, execution_is_active
from core.scripts_map import get_scripts_map
from negocio.premis import append_event, event_type_for_job, guess_object_id


class Worker:
    """
    Worker de fila local (JobStore JSON), que:
      - consome jobs 'pending'
      - executa scripts via subprocess
      - registra logs no JobStore e eventos PREMIS no JSONL

    Agora com APIs de gestão de fila:
      - pause()/resume()/is_paused()
      - clear_pending()
      - clear_running()
      - requeue_errors()
      - requeue_all()
      - cancel_job(job_id)
      - list_jobs(status=None)
      - counts_by_status()

    E com 'streaming' de saída:
      - stdout/stderr são lidos linha a linha e gravados em JobStore.add_log()
        durante a execução do job.
    """

    def __init__(self, cfg: AppConfig, jobstore: JobStore):
        self.cfg = cfg
        self.jobstore = jobstore
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.clear()  # não pausado por padrão
        self._thread: Optional[threading.Thread] = None

        # Carrega o mapeamento de scripts de um módulo separado
        self._scripts = get_scripts_map()
        self._control = threading.RLock()
        self._process: Optional[WorkerProcess] = None
        self._active_job_id: Optional[str] = None
        self._owner_identity = None
        self._backup_requests = {}
        self._backup_auto_resume = set()
        self._backup_paused_job = None

    # ---------------- Lifecycle ----------------
    def start(self, *, daemon: bool = True) -> None:
        with self._control:
            if self.is_alive():
                if self._stop_event.is_set():
                    raise RuntimeError("Aguarde o encerramento do worker antes de iniciar.")
                self.resume()
                return
            self.jobstore.reconcile_running(execution_is_active)
            self._owner_identity = process_identity(os.getpid())
            self._stop_event.clear()
            self._pause_event.clear()
            self._thread = threading.Thread(target=self._loop, daemon=daemon)
            self._thread.start()

    def stop(self, *, preserve_paused: bool = False) -> None:
        with self._control:
            self._stop_event.set()
            if preserve_paused and self._pause_event.is_set():
                # Closing the app must not turn a user pause into a stop.
                if self._backup_requests.get(self._active_job_id) == "pause":
                    return  # Let the pending safe pause finish before shutdown.
                if self._process:
                    self._process.stop()
                self._pause_event.clear()
                return
            if self._request_graceful_backup("stop"):
                self._pause_event.clear()
                return
            if self._process:
                self._process.stop()
            if self._active_job_id:
                self._backup_state("STOPPED")
                self.jobstore.set_status(self._active_job_id, "stopped")
                self.jobstore.add_log(self._active_job_id, "Job parado pelo controle do worker.")
            if self._backup_paused_job and not self._active_job_id:
                self._stop_paused_backup(self._backup_paused_job)
            self._pause_event.clear()

    def restart(self) -> None:
        with self._control:
            if self._request_graceful_backup("restart"):
                self._pause_event.clear()
                return
        self.stop()
        self.join(timeout=7)
        if self.is_alive():
            raise RuntimeError("O worker anterior ainda não encerrou; reinício interrompido.")
        with self._control:
            for job in self.list_jobs():
                if (job["job_type"] == "ACERVO_INVENTORY" and job.get("params", {}).get("disable_abrupt_recovery")
                        and job["status"] in ("paused", "stopped", "error", "canceled")):
                    from scripts.inventory.storage import identifier
                    self.jobstore.requeue_job(job["_id"], params_update={"acao": "executar", "id_operacao": identifier()})
                    continue
                if (job["job_type"] in ("HASH_MANIFEST", "VERIFY_FIXITY", "BUILD_BAG", "VALIDATE_BAG", "REPLICATE", "BACKUP_PLAN", "BACKUP_VERIFY")
                        and job["status"] in ("paused", "stopped", "error", "canceled")):
                    self.jobstore.requeue_job(job["_id"], params_update={"resume": False})
            for status in ("paused", "stopped", "error", "canceled"):
                self.jobstore.requeue_from_status(status)
            self.start()

    def join(self, timeout: float | None = None) -> None:
        if self._thread:
            self._thread.join(timeout=timeout)

    def is_alive(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    # ---------------- Pause/Resume ----------------
    def pause(self) -> None:
        with self._control:
            if self._pause_event.is_set():
                return
            if self._request_graceful_backup("pause"):
                self._pause_event.set()
                return
            if self._process and not self._inventory_control("pause"):
                self._process.pause()
            self._backup_state("PAUSED")
            self._pause_event.set()
            if self._active_job_id:
                self.jobstore.set_status(self._active_job_id, "paused")
                self.jobstore.add_log(self._active_job_id, "Job pausado pelo controle do worker.")

    def resume(self) -> None:
        with self._control:
            if not self._pause_event.is_set():
                return
            if self._active_job_id and self.jobstore.get_job_status(self._active_job_id) != "paused":
                raise ValueError("Aguarde a confirmação da pausa. Somente jobs pausados podem ser retomados.")
            if self._backup_paused_job:
                jid = self._backup_paused_job
                if self.jobstore.get_job_status(jid) != "paused":
                    raise ValueError("Somente jobs pausados podem ser retomados. Use Reiniciar.")
                self.jobstore.requeue_job(jid, params_update={"resume": True})
                self._backup_paused_job = None
                self._pause_event.clear()
                return
            self._backup_state("RUNNING")
            if self._process and not self._inventory_control("resume"):
                self._process.resume()
            self._pause_event.clear()
            if self._active_job_id:
                self.jobstore.set_status(self._active_job_id, "running")
                self.jobstore.add_log(self._active_job_id, "Execução do job retomada.")

    def is_paused(self) -> bool:
        return self._pause_event.is_set()

    # ---------------- Queue management ----------------
    def list_jobs(self, status: str | None = None) -> List[Dict[str, Any]]:
        """Lista jobs; se status for informado, filtra por ele."""
        return self.jobstore.list_jobs(status=status)

    def counts_by_status(self) -> Dict[str, int]:
        return self.jobstore.counts_by_status()

    def clear_pending(self) -> int:
        """Remove todos os jobs 'pending'. Retorna quantos removeu."""
        return self.jobstore.clear_by_status('pending')

    def clear_running(self) -> int:
        """Remove todos os jobs 'running'. Retorna quantos removeu."""
        return self.jobstore.clear_by_status('running')

    def clear_paused(self) -> int:
        """Clear paused records without abandoning a currently suspended process."""
        with self._control:
            excluded = (self._active_job_id,) if self._active_job_id else ()
            removed = self.jobstore.clear_by_status("paused", exclude_ids=excluded)
            if self._backup_paused_job and self.jobstore.get_job_status(self._backup_paused_job) is None:
                self._backup_auto_resume.discard(self._backup_paused_job)
                self._backup_paused_job = None
            return removed

    def clear_stopped(self) -> int:
        return self.jobstore.clear_by_status("stopped")

    def clear_done(self) -> int:
        """Remove todos os jobs 'done'. Retorna quantos removeu."""
        return self.jobstore.clear_by_status('done')

    def clear_error(self) -> int:
        """Remove todos os jobs 'error'. Retorna quantos removeu."""
        return self.jobstore.clear_by_status('error')

    def clear_canceled(self) -> int:
        """Remove todos os jobs 'canceled'. Retorna quantos removeu."""
        return self.jobstore.clear_by_status('canceled')

    def requeue_errors(self) -> int:
        """Muda jobs 'error' para 'pending'. Retorna quantos alterou."""
        return self.jobstore.requeue_from_status('error')

    def requeue_all(self) -> int:
        """Reenfileira jobs inativos, preservando o processo atualmente pausado."""
        with self._control:
            n = 0
            excluded = (self._active_job_id,) if self._active_job_id else ()
            for st in ("error", "done", "canceled", "paused", "stopped"):
                n += self.jobstore.requeue_from_status(st, exclude_ids=excluded)
            return n

    def cancel_job(self, job_id: str) -> bool:
        """Cancela jobs pendentes ou interrompe o processo do job ativo."""
        with self._control:
            if job_id == self._active_job_id:
                if self._request_graceful_backup("cancel"):
                    self._pause_event.clear()
                    return True
                if self._process:
                    self._process.stop()
                self._backup_state("CANCELED")
                self.jobstore.set_status(job_id, "canceled")
                self.jobstore.add_log(job_id, "Job cancelado pelo controle do worker.")
                self._pause_event.clear()
                return True
            return self.jobstore.cancel_job(job_id)

    # ---------------- Internals ----------------
    def control_manifest(self, job_id: str, action: str) -> None:
        """Compatibilidade para os controles já existentes de Gerar Manifesto."""
        self.control_job(job_id, action, job_types=("HASH_MANIFEST",))

    def control_job(self, job_id: str, action: str, *, job_types=("HASH_MANIFEST", "VERIFY_FIXITY", "BUILD_BAG", "VALIDATE_BAG", "REPLICATE", "BACKUP_PLAN", "BACKUP_VERIFY")) -> None:
        """Controla jobs com suporte a retomada pelo Controle do Worker."""
        with self._control:
            job = next((j for j in self.list_jobs() if j["_id"] == job_id), None)
            if not job or job["job_type"] not in job_types:
                raise ValueError("Selecione um job com suporte a parada e retomada.")
            if action not in ("pause", "stop", "resume", "restart"):
                raise ValueError("Ação de controle inválida.")
            active = self._active_job_id == job_id
            if action == "resume" and job["status"] != "paused":
                raise ValueError("Somente jobs pausados podem ser retomados. Use Reiniciar para jobs parados, com erro ou cancelados.")
            if (action == "resume" and not active and job["job_type"] in ("HASH_MANIFEST", "VERIFY_FIXITY", "BUILD_BAG", "VALIDATE_BAG", "REPLICATE")
                    and job.get("params", {}).get("disable_abrupt_recovery")):
                raise ValueError("Esta tarefa foi executada sem checkpoint. Use Reiniciar para executar desde o inicio.")
            if active and action == "pause":
                self.pause()
                return
            if active and action == "resume":
                self.resume()
                return
            if action == "pause":
                raise ValueError("Somente um job em execução pode ser pausado.")
            if active:
                if self._request_graceful_backup("restart" if action == "restart" else "stop"):
                    self._pause_event.clear()
                    return
                if self._process:
                    self._process.stop()
                self._backup_state("STOPPED")
                self.jobstore.set_status(job_id, "stopped")
                detail = ("Job parado sem checkpoint; use Reiniciar para executar desde o inicio."
                          if job["job_type"] in ("HASH_MANIFEST", "VERIFY_FIXITY", "BUILD_BAG", "VALIDATE_BAG", "REPLICATE") and job["params"].get("disable_abrupt_recovery")
                          else "Job parado; checkpoint preservado.")
                self.jobstore.add_log(job_id, detail)
                self._pause_event.clear()
            elif action == "stop":
                if self._backup_paused_job == job_id:
                    self._stop_paused_backup(job_id)
                    return
                if job["status"] == "pending":
                    if job["job_type"] == "BACKUP_PLAN":
                        self.jobstore.update_params(job_id, {"backup_stopped_pending": True})
                    self.jobstore.set_status(job_id, "stopped")
                return
            if action == "stop":
                return
        # Let the old execution finalize before making the same job pending again.
        deadline = time.monotonic() + 7
        while True:
            with self._control:
                if self._active_job_id != job_id:
                    break
            if time.monotonic() >= deadline:
                raise RuntimeError("A execução anterior ainda não encerrou.")
            time.sleep(0.01)
        with self._control:
            resume = action == "resume" and not job.get("params", {}).get("backup_stopped_pending")
            if self._backup_paused_job == job_id:
                self._backup_paused_job = None
                self._pause_event.clear()
            updates = {"resume": resume}
            if job["job_type"] == "BACKUP_PLAN":
                updates["backup_stopped_pending"] = False
            if not self.jobstore.requeue_job(job_id, params_update=updates):
                raise ValueError("O job já está na fila ou não pode ser reenfileirado.")
            if not self.is_alive():
                self.start()

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            # respeita pausa
            if self._pause_event.is_set():
                self._stop_event.wait(0.3)
                continue

            with self._control:
                if self._stop_event.is_set() or self._pause_event.is_set():
                    continue
                job = self.jobstore.pop_next_pending(execution={"owner": self._owner_identity, "process": None})
                if job:
                    self._active_job_id = job["_id"]
            if not job:
                self._stop_event.wait(0.5)
                continue

            jid = job["_id"]
            jtype = job["job_type"]
            params = job.get("params", {})
            self.jobstore.add_log(jid, f"Iniciando job {jtype}")

            try:
                # _execute agora recebe o ID do job para poder logar em tempo real
                rc, out, err = self._execute(jid, jtype, params)
                with self._control:
                    if self.jobstore.get_job_status(jid) in ("stopped", "canceled"):
                        continue
                    if self._stop_event.is_set() and self.jobstore.get_job_status(jid) == "paused":
                        continue  # Native suspension ended only to close the application.
                    if jtype == "BACKUP_PLAN" and rc == 75 and jid in self._backup_requests:
                        action = self._backup_requests.pop(jid)
                        status = {"pause": "paused", "stop": "stopped", "cancel": "canceled", "restart": "stopped"}[action]
                        self._backup_state({"paused": "PAUSED", "stopped": "STOPPED", "canceled": "CANCELED"}[status])
                        self.jobstore.set_status(jid, status)
                        self.jobstore.add_log(jid, "Checkpoint seguro confirmado; backup " + status + ".")
                        if action == "restart" or jid in self._backup_auto_resume:
                            self.jobstore.requeue_job(jid, params_update={"resume": action != "restart"})
                            self._backup_auto_resume.discard(jid)
                            self._backup_paused_job = None
                            self._pause_event.clear()
                        elif action == "pause":
                            self._backup_paused_job = jid
                            self._pause_event.set()
                        continue
                    if jtype == "BACKUP_PLAN" and rc == 75:
                        self.jobstore.set_status(jid, "paused")
                        self.jobstore.add_log(jid, "Backup pausado; checkpoint preservado.", level="WARN")
                        continue
                    controlled_divergence = jtype in ("VERIFY_FIXITY", "BACKUP_VERIFY") and rc == 1

                    # logs resumidos finais (últimas linhas). Registra stderr antes de
                    # stdout para o relatório final do script ficar mais visível no tail.
                    if err:
                        self.jobstore.add_log(
                            jid,
                            f"[stderr] (últimas linhas)\n{err[-4000:]}",
                            level="WARN" if controlled_divergence else ("ERROR" if rc else "INFO"),
                        )
                    if out:
                        self.jobstore.add_log(
                            jid,
                            f"[stdout] (relatório final)\n{out[-4000:]}",
                        )

                    if jtype != "PREMIS_EVENT":
                        append_event(
                            Path(self.cfg.premis_log),
                            {
                                "eventIdentifier": f"local-{jtype}-{datetime.utcnow().isoformat()}",
                                "eventType": event_type_for_job(jtype),
                                "eventDateTime": datetime.utcnow().isoformat() + "Z",
                                "eventDetail": "Inventario publicado com erros" if jtype == "ACERVO_INVENTORY" and rc == 2 else f"Exit code {rc}",
                                "eventOutcome": "success" if rc == 0 else "warning" if jtype == "ACERVO_INVENTORY" and rc == 2 else "failure",
                                "linkingObjectIdentifier": guess_object_id(jtype, params),
                                "linkingAgentName": self.cfg.premis_agent or "Gerenciador",
                            },
                        )

                    if rc == 0:
                        self.jobstore.add_log(jid, "Concluído com sucesso")
                        self.jobstore.set_status(jid, "done")
                    elif controlled_divergence:
                        self.jobstore.add_log(jid, "Concluído com divergências de fixidez", level="WARN")
                        self.jobstore.set_status(jid, "done")
                    elif jtype == "ACERVO_INVENTORY" and rc == 2:
                        self.jobstore.add_log(jid, "Inventario publicado com erros; consulte cobertura e ocorrencias no SQLite.", level="WARN")
                        self.jobstore.set_status(jid, "error", error_msg="Inventario publicado com erros")
                    else:
                        self.jobstore.add_log(jid, f"Erro (rc={rc})", level="ERROR")
                        # usa stderr resumido como mensagem de erro, se houver
                        err_msg = (err or out or "")[:500]
                        self.jobstore.set_status(jid, "error", error_msg=err_msg)
                    self._active_job_id = None
                    self._process = None

            except Exception as e:
                traceback.print_exc()
                with self._control:
                    self.jobstore.add_log(jid, f"Falha inesperada: {e}", level="ERROR")
                    if self.jobstore.get_job_status(jid) not in ("stopped", "canceled"):
                        self.jobstore.set_status(jid, "error", error_msg=str(e)[:500])
            finally:
                with self._control:
                    self._backup_requests.pop(jid, None)
                    self._backup_auto_resume.discard(jid)
                    self._process = None
                    self._active_job_id = None

    def _execute(self, job_id: str, job_type: str, params: Dict[str, Any]) -> tuple[int, str, str]:
        """
        Executa o script correspondente ao job_type, fazendo streaming de stdout/stderr
        para o JobStore em tempo real.

        Retorna:
          (exit_code, stdout_resumido, stderr_resumido)
        """
        if job_type not in self._scripts:
            msg = f"Job não suportado: {job_type}"
            self.jobstore.add_log(job_id, msg, level="ERROR")
            return 1, "", msg

        if job_type == "BACKUP_PLAN":
            from scripts.backup_runtime import freeze_plan, fingerprint
            from scripts.backup_common import write_json
            snapshot = params.get("plan_snapshot") or freeze_plan(params["config"])
            digest = fingerprint(snapshot)
            if params.get("plan_fingerprint", digest) != digest:
                raise ValueError("A cópia do plano do job foi alterada.")
            self.jobstore.update_params(job_id, {"plan_snapshot": snapshot, "plan_fingerprint": digest})
            snapshot_path = Path(self.jobstore.path).resolve().parent / ".worker-plans" / f"{job_id}.json"
            if snapshot_path.exists():
                import json
                if fingerprint(json.loads(snapshot_path.read_text(encoding="utf-8"))) != digest:
                    raise ValueError("O arquivo imutável do plano do job foi alterado.")
            else:
                write_json(snapshot_path, snapshot)
            params = dict(params, config=str(snapshot_path))
            from scripts.backup_runtime import graceful_only, job_control_path
            with self._control:
                if graceful_only(snapshot) and job_id not in self._backup_requests:
                    job_control_path(params, job_id).unlink(missing_ok=True)
        if job_type == "ACERVO_INVENTORY":
            from scripts.inventory.engine import control_operation
            from scripts.inventory.storage import identifier
            operation = identifier(params.get("id_operacao"))
            params = dict(params, id_operacao=operation)
            self.jobstore.update_params(job_id, {"id_operacao": operation})
            control_operation(params["banco"], operation, "resume")
        script_name, arg_builder = self._scripts[job_type]
        args = arg_builder(params, self.cfg)  # builder recebe (params, cfg)
        if job_type in ("BACKUP_PLAN", "BACKUP_VERIFY", "ACERVO_INVENTORY"):
            args += ["--job-id", job_id]
        cmd = [sys.executable, str(Path(self.cfg.scripts_dir) / script_name)] + args

        # registra o comando completo no log
        self.jobstore.add_log(job_id, f"Comando: {' '.join(cmd)}")

        # buffers para manter uma cópia resumida sem crescer com jobs grandes
        full_out: Deque[str] = deque(maxlen=1000)
        full_err: Deque[str] = deque(maxlen=1000)
        pending_logs: List[tuple[str, str]] = []
        pending_lock = threading.Lock()
        last_flush = time.monotonic()

        def _flush_logs(*, force: bool = False) -> None:
            nonlocal last_flush
            with pending_lock:
                if not pending_logs:
                    return
                now = time.monotonic()
                if not force and len(pending_logs) < 100 and (now - last_flush) < 1.0:
                    return
                batch = list(pending_logs)
                pending_logs.clear()
                last_flush = now
            self.jobstore.add_logs(job_id, batch)

        def _queue_log(msg: str, level: str = "INFO") -> None:
            with pending_lock:
                pending_logs.append((msg, level))
            _flush_logs()

        try:
            with self._control:
                if self._stop_event.is_set() or self.jobstore.get_job_status(job_id) in ("stopped", "canceled"):
                    return -1, "", "Execução interrompida antes de iniciar."
                self._process = WorkerProcess(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, bufsize=1,
                    **({"encoding": "utf-8", "errors": "replace",
                        "env": dict(os.environ, PYTHONIOENCODING="utf-8")}
                       if job_type in ("ACERVO_INVENTORY", "COMPARE_MANIFESTS", "BACKUP_PLAN", "BACKUP_VERIFY", "BACKUP_REPORT") else {}),
                )
                proc = self._process.process
                try:
                    self.jobstore.register_process(job_id, process_identity(proc.pid))
                except BaseException:
                    self._process.stop()
                    raise
                if self._pause_event.is_set():
                    if job_id in self._backup_requests:
                        pass
                    elif not self._inventory_control("pause"):
                        self._process.pause()
        except FileNotFoundError as e:
            msg = f"Falha ao iniciar processo: {e}"
            self.jobstore.add_log(job_id, msg, level="ERROR")
            return 127, "", msg
        except Exception as e:  # noqa: BLE001
            msg = f"Erro ao iniciar processo: {e}"
            self.jobstore.add_log(job_id, msg, level="ERROR")
            return 1, "", msg

        def _reader(stream, is_err: bool) -> None:
            if stream is None:
                return
            for line in stream:
                line = line.rstrip("\n")
                if not line:
                    continue
                if is_err:
                    full_err.append(line + "\n")
                    _queue_log(line, level="ERROR")
                else:
                    full_out.append(line + "\n")
                    _queue_log(line)

        # threads para ler stdout e stderr em paralelo
        t_out = threading.Thread(target=_reader, args=(proc.stdout, False), daemon=True)
        t_err = threading.Thread(target=_reader, args=(proc.stderr, True), daemon=True)
        t_out.start()
        t_err.start()

        # Publica também o último lote enquanto o subprocesso trabalha sem
        # emitir novas linhas (por exemplo, copiando um arquivo grande).
        while True:
            try:
                proc.wait(timeout=0.5)
                break
            except subprocess.TimeoutExpired:
                _flush_logs(force=True)
        t_out.join()
        t_err.join()
        _flush_logs(force=True)
        proc.stdout.close()
        proc.stderr.close()

        rc = proc.returncode

        # Mantém apenas o "rabo" de stdout/stderr para guardar
        out_tail = "".join(full_out)[-4000:]
        err_tail = "".join(full_err)[-4000:]

        return rc, out_tail, err_tail

    def _stop_paused_backup(self, job_id):
        from scripts.backup_runtime import update_job_state, RepositoryLock, job_destination
        job = next(item for item in self.list_jobs() if item["_id"] == job_id)
        with RepositoryLock(job_destination("BACKUP_PLAN", job["params"])):
            update_job_state("BACKUP_PLAN", job["params"], job_id, "STOPPED")
        self.jobstore.set_status(job_id, "stopped")
        self._backup_paused_job = None
        self._pause_event.clear()

    def graceful_backup_pending(self):
        return bool(self._backup_requests)

    def _request_graceful_backup(self, action):
        if not self._active_job_id:
            return False
        job = next((item for item in self.list_jobs() if item["_id"] == self._active_job_id), None)
        if not job or job["job_type"] != "BACKUP_PLAN":
            return False
        from scripts.backup_runtime import freeze_plan, graceful_only, job_control_path
        from scripts.backup_common import write_json
        plan = job["params"].get("plan_snapshot") or freeze_plan(job["params"]["config"])
        if not graceful_only(plan):
            return False
        # Um arquivo de comando por job, escrito apenas quando o usuario controla.
        write_json(job_control_path(job["params"], job["_id"]), {"action": action})
        self._backup_requests[job["_id"]] = action
        if action == "restart":
            self._stop_event.clear()
        if action == "pause":
            self._backup_paused_job = job["_id"]
        else:
            self._backup_paused_job = None
            self._backup_auto_resume.discard(job["_id"])
        self.jobstore.add_log(job["_id"], "Controle solicitado: " + action + "; aguardando concluir o arquivo atual e confirmar checkpoint seguro.")
        return True

    def _inventory_control(self, action):
        if not self._active_job_id:
            return False
        job = next((item for item in self.list_jobs() if item["_id"] == self._active_job_id), None)
        if not job or job["job_type"] != "ACERVO_INVENTORY":
            return False
        try:
            from scripts.inventory.engine import control_operation, mark_interrupted
            operation = job["params"].get("id_operacao")
            if operation:
                control_operation(job["params"]["banco"], operation, action)
                if action in ("stop", "cancel"):
                    mark_interrupted(job["params"]["banco"], operation, canceled=action == "cancel")
        except Exception as exc:
            self.jobstore.add_log(job["_id"], f"Controle do inventario: {exc}", level="WARN")
            if action in ("pause", "resume"):
                raise
        return True

    def _backup_state(self, status):
        if self._inventory_control({"PAUSED": "pause", "RUNNING": "resume", "STOPPED": "stop", "CANCELED": "cancel"}[status]):
            return
        if not self._active_job_id:
            return
        job = next((item for item in self.list_jobs() if item["_id"] == self._active_job_id), None)
        if not job or job["job_type"] not in ("BACKUP_PLAN", "BACKUP_VERIFY"):
            return
        try:
            from scripts.backup_runtime import update_job_state, job_destination, RepositoryLock
            if self._process and self._process.process.poll() is None:
                update_job_state(job["job_type"], job["params"], job["_id"], status)
            else:
                with RepositoryLock(job_destination(job["job_type"], job["params"])):
                    update_job_state(job["job_type"], job["params"], job["_id"], status)
            event = {"PAUSED": "PAUSED", "RUNNING": "RESUMED", "STOPPED": "STOPPED", "CANCELED": "CANCELED"}[status]
            append_event(Path(self.cfg.premis_log), {
                "eventIdentifier": f"{job['_id']}-{status}-{time.time_ns()}",
                "eventDateTime": datetime.now(timezone.utc).isoformat(),
                "eventType": f"{job['job_type']}_{event}", "eventOutcome": "warning",
                "eventDetail": f"Controle do Worker; job={job['_id']}; estado={status}",
                "linkingObjectIdentifier": str(job_destination(job["job_type"], job["params"])),
                "linkingAgentName": self.cfg.premis_agent,
            })
        except Exception as exc:
            self.jobstore.add_log(job["_id"], f"Não foi possível atualizar o checkpoint do controle: {exc}", level="WARN")
