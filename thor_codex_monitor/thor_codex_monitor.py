# SPDX-License-Identifier: GPL-3.0-or-later
# Thor Codex Monitor - ferramenta local de auditoria
import os, json, csv, html, re, threading, queue, sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from collections import Counter, defaultdict
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import ttkbootstrap as tb
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

KEYS = ('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens','total_tokens')

def metrics(obj):
    return {k: max(0, int(obj.get(k, 0) or 0)) for k in KEYS}

def parse(path):
    meta = {}; model = ''; effort = ''; previous = None; events = []; tools = Counter(); reads = Counter(); errors = 0; prompts = 0; compact = 0; malformed = 0; calls = {}; stamp = ''; last_signature = None
    with path.open(encoding='utf-8', errors='replace') as f:
        for line in f:
            try: e = json.loads(line); p = e.get('payload') or {}; typ = e.get('type'); kind = p.get('type'); stamp = e.get('timestamp', stamp)
            except (ValueError, AttributeError): malformed += 1; continue
            if typ == 'session_meta': meta.update(p)
            if typ == 'turn_context':
                model = p.get('model') or model; effort = p.get('effort') or p.get('reasoning_effort') or effort
                if p.get('cwd'): meta.setdefault('cwd', p['cwd'])
            if typ == 'compacted' or kind == 'context_compacted': compact += 1
            if typ == 'event_msg' and kind == 'user_message': prompts += 1
            if typ == 'event_msg' and kind == 'token_count':
                info = p.get('info') or {}; total = info.get('total_token_usage'); last = info.get('last_token_usage')
                if not total and not last: continue
                try:
                    if total:
                        current = metrics(total)
                        if previous is None: delta = current
                        elif all(current[k] >= previous[k] for k in KEYS): delta = {k: current[k]-previous[k] for k in KEYS}
                        else: delta = metrics(last) if last else current
                        previous = current
                    else:
                        sig = (stamp, json.dumps(last, sort_keys=True))
                        if sig == last_signature: continue
                        last_signature = sig; delta = metrics(last)
                    if any(delta.values()):
                        if not delta['total_tokens']: delta['total_tokens'] = delta['input_tokens'] + delta['output_tokens']
                        events.append(dict(timestamp=stamp, model=model or 'Desconhecido', effort=effort or 'Desconhecido', **delta))
                except (ValueError, TypeError, AttributeError): malformed += 1
            if typ == 'response_item' and kind in ('function_call','custom_tool_call'):
                name = p.get('name') or 'Desconhecida'; tools[name] += 1; calls[p.get('call_id')] = name
                args = p.get('arguments', p.get('input',''))
                if isinstance(args,str):
                    try: args = json.loads(args)
                    except ValueError: args = {'command':args}
                if isinstance(args,dict):
                    target = args.get('file_path') or args.get('path')
                    cmd = str(args.get('command',''))
                    if not target and re.search(r'\b(Get-Content|cat|head|tail|sed|type)\b',cmd,re.I): target = cmd[:250]
                    if target and ('read' in name.lower() or cmd): reads[str(target)] += 1
            if typ == 'response_item' and kind in ('function_call_output','custom_tool_call_output'):
                output = str(p.get('output',''))
                if re.search(r'(?:exit code|exit status)\s*[:=]?\s*[1-9]\d*|Traceback \(most recent call last\)|\bFAILED\b',output,re.I): errors += 1
    cwd = str(meta.get('cwd') or 'Desconhecido'); project = re.split(r'[/\\]',cwd.rstrip('/\\'))[-1]
    return dict(id=str(meta.get('id') or path.stem), project=project, cwd=cwd, file=str(path), events=events, tools=dict(tools), reads=dict(reads), errors=errors, prompts=prompts, compact=compact, malformed=malformed, timestamp=stamp)

def scan(root):
    result = []; failures = []; seen = set()
    for p in sorted(root.rglob('*.jsonl'), key=lambda x: str(x)):
        try:
            s = parse(p)
            if s['id'] not in seen: result.append(s); seen.add(s['id'])
        except (OSError, ValueError, TypeError) as e: failures.append(f'{p.name}: {e}')
    return result, failures

def local_day(stamp):
    try: return datetime.fromisoformat(stamp.replace('Z','+00:00')).astimezone().date().isoformat()
    except (ValueError, AttributeError): return 'Sem data'

class App(tb.Window):
    def __init__(self):
        super().__init__(themename='flatly'); self.title('Thor Codex Monitor'); self.geometry('1200x800'); self.minsize(850,600); self.sessions=[]; self.rows=[]; self.q=queue.Queue()
        self.rootdir=tk.StringVar(value=str(Path(os.environ.get('CODEX_HOME',Path.home()/'.codex'))/'sessions')); self.project=tk.StringVar(value='Todos'); self.period=tk.StringVar(value='7 dias'); self.status=tk.StringVar(value='Selecione a pasta de sessoes.'); self.summary=tk.StringVar()
        bar=ttk.Frame(self,padding=10); bar.pack(fill='x'); ttk.Entry(bar,textvariable=self.rootdir).pack(side='left',fill='x',expand=True); ttk.Button(bar,text='Pasta',command=self.choose).pack(side='left',padx=5); self.loadbtn=ttk.Button(bar,text='Analisar',command=self.load); self.loadbtn.pack(side='left'); ttk.Button(bar,text='Exportar CSV',command=self.export_csv).pack(side='left',padx=5); ttk.Button(bar,text='Exportar HTML',command=self.export_html).pack(side='left')
        filters=ttk.Frame(self,padding=10); filters.pack(fill='x'); ttk.Label(filters,text='Projeto:').pack(side='left'); self.combo=ttk.Combobox(filters,textvariable=self.project,state='readonly',width=35); self.combo.pack(side='left',padx=5); self.combo.bind('<<ComboboxSelected>>',lambda e:self.refresh()); period=ttk.Combobox(filters,textvariable=self.period,values=['7 dias','30 dias','Hoje','Tudo'],state='readonly',width=12); period.pack(side='left'); period.bind('<<ComboboxSelected>>',lambda e:self.refresh()); ttk.Label(self,textvariable=self.summary,font=('Segoe UI',12),padding=10).pack(fill='x')
        tabs=ttk.Notebook(self); tabs.pack(fill='both',expand=True,padx=10); chart=ttk.Frame(tabs); detail=ttk.Frame(tabs); diag=ttk.Frame(tabs); tabs.add(chart,text='Graficos'); tabs.add(detail,text='Sessoes'); tabs.add(diag,text='Diagnostico'); self.fig=Figure(figsize=(9,5),dpi=100); self.canvas=FigureCanvasTkAgg(self.fig,master=chart); self.canvas.get_tk_widget().pack(fill='both',expand=True)
        cols=('project','id','model','effort','input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens','total_tokens'); self.tree=ttk.Treeview(detail,columns=cols,show='headings'); labels=('Projeto','Sessao','Modelo','Esforco','Entrada','Cache','Saida','Raciocinio','Total');
        for c,l in zip(cols,labels): self.tree.heading(c,text=l); self.tree.column(c,width=120,anchor='w')
        sy=ttk.Scrollbar(detail,orient='vertical',command=self.tree.yview); sx=ttk.Scrollbar(detail,orient='horizontal',command=self.tree.xview); self.tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set); sy.pack(side='right',fill='y'); sx.pack(side='bottom',fill='x'); self.tree.pack(fill='both',expand=True); self.diag=tk.Text(diag,wrap='word'); self.diag.pack(fill='both',expand=True); ttk.Label(self,textvariable=self.status,padding=8).pack(fill='x'); self.after(100,self.poll)
    def choose(self):
        p=filedialog.askdirectory();
        if p: self.rootdir.set(p)
    def load(self):
        root=Path(self.rootdir.get());
        if not root.is_dir(): messagebox.showerror('Erro','Pasta inexistente.'); return
        self.loadbtn.configure(state='disabled'); self.status.set('Analisando registros locais...'); threading.Thread(target=lambda:self.q.put(scan(root)),daemon=True).start()
    def poll(self):
        try:
            self.sessions, failures=self.q.get_nowait(); self.combo.configure(values=['Todos']+sorted({s['project'] for s in self.sessions})); self.project.set('Todos'); self.loadbtn.configure(state='normal'); self.status.set(f'{len(self.sessions)} sessoes; {len(failures)} falhas de leitura; {sum(s["malformed"] for s in self.sessions)} linhas invalidas.'); self.refresh()
        except queue.Empty: pass
        self.after(150,self.poll)
    def refresh(self):
        today=datetime.now().date(); days={'Hoje':1,'7 dias':7,'30 dias':30}.get(self.period.get()); cutoff=(today-timedelta(days=days-1)).isoformat() if days else ''; self.rows=[]; daily=defaultdict(Counter); projects=Counter(); notes=[]
        for s in self.sessions:
            if self.project.get() not in ('Todos',s['project']): continue
            ev=[e for e in s['events'] if not cutoff or local_day(e['timestamp'])>=cutoff and local_day(e['timestamp'])!='Sem data'];
            if not ev: continue
            totals=Counter(); groups=defaultdict(Counter)
            for e in ev:
                m={k:e[k] for k in KEYS}; totals.update(m); daily[local_day(e['timestamp'])].update(m); groups[(e['model'],e['effort'])].update(m)
            projects[s['project']]+=totals['total_tokens']
            for (model,effort),m in groups.items(): self.rows.append(dict(project=s['project'],id=s['id'],model=model,effort=effort,**{k:m[k] for k in KEYS}))
            repeated=sum(v-1 for v in s['reads'].values() if v>1); notes.append(f"{s['project']} | {s['id']}\n  Tokens no periodo: {totals['total_tokens']:,}; chamadas com metricas: {len(ev)}\n  Sessao inteira: {sum(s['tools'].values())} ferramentas; {repeated} leituras/comandos repetidos; {s['errors']} saidas com indicios de erro; {s['compact']} eventos de compactacao; {s['prompts']} mensagens.\n  Ferramentas: {s['tools']}\n")
        total=Counter();
        for r in self.rows: total.update({k:r[k] for k in KEYS})
        cache=100*total['cached_input_tokens']/max(1,total['input_tokens']); self.summary.set(f"Total: {total['total_tokens']:,} | Entrada: {total['input_tokens']:,} | Saida: {total['output_tokens']:,} | Cache: {cache:.1f}% | Sessoes: {len(set(r['id'] for r in self.rows))}")
        self.tree.delete(*self.tree.get_children());
        for r in sorted(self.rows,key=lambda r:r['total_tokens'],reverse=True): self.tree.insert('', 'end',values=[r[c] for c in self.tree['columns']])
        self.fig.clear(); a=self.fig.add_subplot(211); b=self.fig.add_subplot(212); dates=sorted(daily); a.bar(dates,[daily[d]['input_tokens'] for d in dates],label='Entrada'); a.bar(dates,[daily[d]['output_tokens'] for d in dates],bottom=[daily[d]['input_tokens'] for d in dates],label='Saida'); a.set_title('Tokens por dia'); a.tick_params(axis='x',labelrotation=30,labelsize=8); a.legend(); top=projects.most_common(10); b.barh([p for p,v in top],[v for p,v in top]); b.set_title('Tokens por projeto (10 maiores)'); b.invert_yaxis(); self.fig.tight_layout(); self.canvas.draw()
        self.report=self.summary.get()+'\n\nCache e raciocinio sao subconjuntos da entrada e saida, respectivamente. Tokens nao equivalem a franquia. Indicios de erro e repeticao sao heuristicas, nao prova de desperdicio. Contagens de ferramentas referem-se a sessao inteira.\n\n'+'\n'.join(notes); self.diag.configure(state='normal'); self.diag.delete('1.0','end'); self.diag.insert('1.0',self.report); self.diag.configure(state='disabled')
    def export_csv(self):
        p=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')]);
        if p:
            with open(p,'w',encoding='utf-8-sig',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['project','id','model','effort',*KEYS],delimiter=';'); w.writeheader(); w.writerows(self.rows)
    def export_html(self):
        p=filedialog.asksaveasfilename(defaultextension='.html',filetypes=[('HTML','*.html')]);
        if p: Path(p).write_text('<!doctype html><meta charset="utf-8"><title>Thor Codex Monitor</title><h1>Thor Codex Monitor</h1><pre style="white-space:pre-wrap">'+html.escape(getattr(self,'report','Nenhuma analise'))+'</pre>',encoding='utf-8')

if __name__=='__main__': App().mainloop()
