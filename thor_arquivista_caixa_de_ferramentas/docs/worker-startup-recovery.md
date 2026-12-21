# Worker: tarefas órfãs na inicialização

Ao iniciar uma nova thread do Worker, antes de consumir a fila pendente, o Thor verifica as tarefas persistidas como `running` (**Em execução**). Quando não existe processo ativo associado à execução registrada, altera a tarefa para `error` (**Com erro**).

A correção preserva identificador, parâmetros, data de criação, metadados da execução e logs anteriores. Acrescenta uma mensagem de erro indicando interrupção detectada na inicialização e atualiza `updated_at`. Todas as correções dessa verificação são persistidas juntas; se não houver tarefas órfãs, a reconciliação não regrava o arquivo. Repetir a inicialização não duplica a mensagem.

## Identificação do processo

Novas execuções registram um campo opcional `execution` no job, fora de `params`:

```json
{
  "owner": {"pid": 1234, "started": "identificacao-do-inicio-do-controlador"},
  "process": {"pid": 5678, "started": "identificacao-do-inicio-do-subprocesso"}
}
```

O controlador é registrado ao retirar a tarefa da fila; o subprocesso é registrado logo após o lançamento. Durante a preparação, quando o subprocesso ainda não foi registrado, o controlador ativo evita classificar a tarefa como órfã. Depois do registro, a verificação usa a identidade do subprocesso.

- Windows: consulta o processo pela API nativa, verifica se terminou e usa o horário de criação retornado por `GetProcessTimes`.
- Linux: usa `/proc`, o instante de início em ticks e o identificador do boot; processos zumbis/encerrados não contam como ativos.
- Um PID existente com identidade de início diferente não representa a execução original. O programa não encerra esse processo alheio.
- Acesso negado ou consulta inconclusiva não são tratados como prova de interrupção; a tarefa é preservada.

Registros antigos com `running`, sem metadados de processo, são classificados como execuções sem processo registrado e passam a erro. Como esses registros não permitem identificar retroativamente o processo, essa regra não garante coexistência com uma instância antiga do Thor que ainda esteja executando o job sem registrar PID. Encerre normalmente instâncias antigas antes de atualizar/reabrir o programa.

Essa mudança não transforma o JobStore em uma fila distribuída nem implementa adoção de processos de outra instância. Um subprocesso identificado como ativo é preservado; o novo Worker não assume seu controle.

## Escopo da correção

Somente tarefas em `running` são examinadas para mudança de status. `pending`, `paused`, `stopped`, `canceled`, `done` e `error` permanecem como estavam. Um Worker já ativo mantém seu comportamento idempotente ao receber outro pedido de início.

Não há reenfileiramento, retomada, reinício ou alteração de checkpoints do backup nessa verificação. Depois de analisar o erro, o usuário pode escolher a ação adequada no Controle do Worker. A possibilidade de retomar depende do tipo de tarefa e de seu checkpoint; o modo de backup sem proteção abrupta continua exigindo checkpoint seguro para retomada.

A correção ocorre em `Worker.start()`, inclusive quando o Thor inicia o Worker automaticamente ao abrir a aplicação. Não é um monitor periódico de todos os processos. Falhas de subprocessos acompanhados por um Worker ativo continuam sendo tratadas pelo fluxo normal da execução.

## Validação

Os oito testes de [test_worker_startup_recovery.py](../tests/test_worker_startup_recovery.py) cobrem processos reais ativos/encerrados, PID com identidade divergente, janela de preparação, consulta negada, registros antigos, preservação dos demais estados e integração com um Worker real. Os testes usam somente fila e dados temporários.

```powershell
python -B -m unittest discover -s tests -p test_worker_startup_recovery.py -v
python -B tests/run_backup_tests_html.py
```

As descrições completas, entradas e saídas estão no [catálogo funcional](testes-funcionais/test_worker_startup_recovery.md). Não foi realizado ensaio de interrupção elétrica real; a ausência de processos é exercitada com encerramento controlado e estado persistido.

Resultado em 21/12/2026, Windows 11/Python 3.13.5: **277 testes em 123,171 s, 275 aprovados, zero falhas/erros e dois SKIPs**. Os oito testes novos passaram. No Linux/WSL Ubuntu 20.04/Python 3.8.10, um smoke test separado confirmou identidade do controlador e identificação de filho ativo e encerrado; não equivale à suíte completa no Linux.
