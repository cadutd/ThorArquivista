"""Verificação retomável por arquivo; nunca reutiliza falhas de acesso ou ausência."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import json
import os
import time


def file_signature(path, io_path):
    try:
        stat = os.stat(io_path(path))
        return [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_dev, stat.st_ino]
    except OSError:
        return None


def verify_entries(root, entries, algo, *, checkpoint, check_entry, io_path, workers, progress):
    results = {}
    signatures = {}
    todo = []
    reused = 0
    started = time.perf_counter()
    for expected, relative in entries:
        before = file_signature(root / relative, io_path)
        signatures[relative] = before
        cached = checkpoint.get(relative, before) if before is not None else None
        if cached:
            result = tuple(json.loads(cached))
            if result[1] in ("OK", "CORRUPT") and result[2] == expected:
                results[relative] = result
                reused += 1
                continue
        todo.append((expected, relative))
    print(f"[INFO] Resultados reutilizados: {reused}", flush=True)

    def check(item):
        expected, relative = item
        try:
            result = check_entry(root, item, algo)
        except Exception as exc:
            result = relative, "ERROR", expected, "", f"THREAD_ERROR {exc}"
        after = file_signature(root / relative, io_path)
        if signatures[relative] != after:
            result = relative, "ERROR", expected, "", "Arquivo mudou durante a verificação"
        return result, after

    def store(result, after):
        relative, status, *_ = result
        results[relative] = result
        signatures[relative] = after
        if status in ("OK", "CORRUPT") and after is not None:
            checkpoint.save(relative, after, json.dumps(result, ensure_ascii=False))
        if progress:
            progress(len(results), len(entries))

    workers = max(1, int(workers))
    iterator = iter(todo)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        pending = {}

        def fill():
            while len(pending) < workers * 2:
                item = next(iterator, None)
                if item is None:
                    break
                pending[executor.submit(check, item)] = item

        fill()
        while pending:
            completed, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in completed:
                pending.pop(future)
                store(*future.result())
            fill()

    # Files can change while another file is checked or the process is paused.
    for item in entries:
        expected, relative = item
        current = file_signature(root / relative, io_path)
        if current != signatures[relative]:
            signatures[relative] = current
            store(*check(item))
    if progress:
        progress(len(results), len(entries))
    return [results[relative] for _, relative in entries], time.perf_counter() - started
