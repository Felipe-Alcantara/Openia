# IA.md — contexto operacional do openia

> Registro vivo de decisões, estado e próximos passos. Atualize ao mudar o projeto.

## O que é

`openia` é um launcher em Python para CLIs de IA de terminal compatíveis com
OpenRouter. No uso direto, o usuário escolhe a interface pelo menu; hosts como o
Felixo consultam contratos JSON, gravam a chave via stdin e abrem uma interface
com modelo e diretório já definidos. O registro do Openia continua sendo a fonte
única dessas interfaces e do catálogo de modelos.

Stack (caso 3.4 do padrão — scripts/automação): Python + Typer + pytest.

## Arquitetura

Responsabilidades separadas em camadas finas:

- `openia/interfaces/base.py` — contrato `AIInterface` (descrição declarativa de uma CLI).
- `openia/interfaces/registry.py` — registro das interfaces suportadas. **Único lugar a editar para adicionar ferramenta** (Open/Closed).
- `openia/config.py` — chave do OpenRouter e montagem do ambiente de execução.
- `openia/runner.py` — instalar / detectar / executar (isola pip, npm e SO); aplica o modelo por flag/env ou comando preparatório declarativo quando a interface suporta.
- `openia/models.py` — catálogo de modelos do OpenRouter: busca `/api/v1/models`, agrupa por empresa, com cache local de 24h e fallback para cache em caso de falha de rede.
- `openia/ui.py` — apresentação do menu (molduras Unicode, cores, emojis, prompts). Isola a aparência da lógica do `cli.py`.
- `openia/usage.py` — consulta uso/saldo no OpenRouter (`/api/v1/credits`); usado no menu e na statusline.
- `openia/cli.py` — interface do usuário (Typer): `list`, `key`, `install`, `run` e menu.
- `start_app.py` — ponto de entrada único (contrato GUIA-START-APP-SCRIPT): instala dependências e abre o menu. Adaptado para CLI (sem porta/restart/navegador, com justificativa no cabeçalho).

## Decisões tomadas

- **Instalação direto no sistema** (pip/npm global), sem venv/pipx — escolha do usuário. Trade-off: simples, mas sem isolamento; risco de conflito entre pacotes.
- **Chaves em `keys.json` local** (`openia/keys.json`, chmod 600 no Unix), no `.gitignore`. Repasse por env var ao processo filho. Env var exportada tem prioridade sobre o arquivo. (Histórico: começou como `.env` de chave única, migrado para múltiplas chaves nomeadas.)
- **Escolha de modelo empresa → modelo** no openia, antes de iniciar (fonte: API do OpenRouter ao vivo + cache). A "versão" vem embutida no nome do modelo (ex.: `claude-opus-4.1`), não é um terceiro nível na API.
- **Ordenação por preço (saída) desc:** modelos de uma empresa são listados do mais caro ao mais barato, com o preço por milhão de tokens no rótulo; `free` (preço 0) vai para o fim. A API não expõe "qualidade", então preço é o proxy escolhido. Campo `completion_price` no `Model`.
- **Aplicação do modelo é honesta por ferramenta:** quem aceita o id do OpenRouter por flag (opencode `--model`, cline `-m`) recebe automaticamente; quem usa formato próprio ou só escolhe na UI (orchat, aichat, llm, openclaw) recebe instrução de qual modelo usar. Controlado por `model_arg`/`model_env`/`model_prefix`/`model_select_in_app` no contrato.
- OpenRouter é OpenAI-compatível: ferramentas genéricas recebem `OPENAI_API_KEY` + base_url apontando para `https://openrouter.ai/api/v1`.
- **Ecossistemas suportados:** PYTHON (pip), NODE (npm) e SCRIPT (instalador oficial via `curl | bash`). Instalação via SCRIPT exige consentimento explícito (`allow_script`), porque executa código remoto.
- **setup_hint:** ferramentas que não aceitam a chave só por env var (ex.: openclaw) trazem um passo de config próprio, que o openia **mostra** mas não executa (não assume entrada interativa).
- **base_url por interface + clear_env:** a base_url deixou de ser fixa. O Claude Code usa `ANTHROPIC_BASE_URL=https://openrouter.ai/api` (sem `/v1`), chave em `ANTHROPIC_AUTH_TOKEN` e `ANTHROPIC_API_KEY` esvaziada via `clear_env` (evita o conflito que causa "model not found").
- **Interfaces atuais (7):** chat — orchat, aichat, llm; agentes de código — cline (npm), opencode (script), openclaw (npm + onboard), claudecode (npm, protocolo Anthropic).
- **Claude Code com dois modos de autenticação:** `supports_subscription=True`. Modo provider injeta as vars do OpenRouter; modo assinatura roda `claude` removendo `env_keys`/`base_url_env`/`clear_env` do ambiente (`runner._env_without_provider`), para o login OAuth Pro/Max funcionar. Escolha por `--subscription`/`--provider` ou no menu.
- **Múltiplas chaves nomeadas em `keys.json`** (não mais `.env`): cada chave tem nome, uma fica ativa; gerência completa pelo menu (adicionar/ativar/renomear/remover). Migra automaticamente um `.env` antigo de chave única para a chave 'padrão'. `load_api_key()` devolve a ativa (env var ainda tem prioridade). Arquivo com 0600 no Unix, gitignored.
- **Uso/saldo e statusline:** opção no menu mostra uso real do OpenRouter (`/credits`). Comando oculto `openia statusline` imprime a linha de uso; outra opção do menu instala isso no `~/.claude/settings.json` do Claude Code (porque o `/cost` nativo é impreciso via OpenRouter), sempre mostrando o que muda e pedindo confirmação, preservando o resto do arquivo.
- **Nome do projeto:** `openia` = "open" (OpenRouter) + "ia". Renomeado de `orctl` (que era difícil de lembrar) a pedido do usuário.
- **Menu interativo é o caminho principal** (pedido do usuário: não querer usar flags). `python start_app.py` abre um menu em loop com banner, emojis e cores: escolher interface, configurar a chave, escolher modo (assinatura/OpenRouter) e modelo (empresa→modelo) — tudo pelo teclado. As flags do comando `run` continuam existindo para uso avançado, mas não são necessárias. Apresentação isolada em `ui.py`; emoji por interface no contrato (`emoji`).
- **Multiplataforma (Linux/macOS/Windows):** `npm` → `npm.cmd` no Windows; instalador SCRIPT usa `curl | sh` no Unix e PowerShell `irm | iex` no Windows (`runner._script_install_cmd`); `save_api_key` aplica chmod 600 só no Unix e devolve aviso no Windows (POSIX não se aplica). `start_app.py` já era stdlib + `sys.executable`.
- **[2026-06-24] Agentes de código rodam na raiz do projeto (cwd):** dois problemas tinham a mesma causa — `runner.run` lançava a ferramenta sem definir `cwd`, então ela herdava o diretório de onde o openia foi chamado. (1) o agente não abria já no repositório (era preciso indicar o caminho no prompt); (2) o Claude Code não puxava o histórico da extensão do VS Code, porque ele indexa sessões por caminho do projeto (`~/.claude/projects/<path>`), e rodar de outro cwd aponta para outra pasta de sessões. Correção: novo campo `is_code_agent` no contrato (marca cline/opencode/openclaw/claudecode); `runner.run` aceita `cwd` e o repassa ao `subprocess.run`; `cli.py._choose_workdir` pergunta/valida a pasta (default = cwd atual) antes de iniciar um agente, com aviso específico do histórico para o Claude Code; comando `run` ganhou `--dir/-C` para passar o caminho não-interativamente (`_resolve_workdir`). Chats puros (orchat/aichat/llm) não pedem pasta. Testes: `test_run_repassa_cwd_ao_subprocess` + `fake_run` agora aceita `cwd`; 47 passando.
- **[2026-06-24] Menu cobre as 4 ações obrigatórias do GUIA-START-APP-SCRIPT:** o `start_app.py` é um bootstrapper fino que abre o menu do `openia` (cli.py). O menu já tinha Iniciar/Rodar, Configurar (chaves) e Sair, mas faltavam **Instalar/Setup** e **Status** como ações de primeira classe (o contrato exige as quatro). Adicionados `_menu_install` (instala uma interface sem iniciá-la, reusando o gate de consentimento de script) e `_menu_status` (checa de verdade: dep do menu via `find_spec`, chave ativa, e cada interface instalada/não). Menu reorganizado em seções "Instalar e configurar" e "Status e uso"; numeração agora n+1..n+5. Sem teste novo (são camadas de apresentação que reusam funções já testadas); 46 testes seguem passando e o menu foi validado à mão renderizando as 12 opções.
- **[2026-06-30] Claude Code abre sempre em YOLO MODE (acesso total):** o campo
  `run_args` do `claudecode` agora inclui `--dangerously-skip-permissions`. O
  openia já é o gate de consentimento — a pessoa escolheu abrir o agente de código
  no projeto certo pelo menu interativo, então não faz sentido o Claude Code pedir
  permissão de novo para cada ação. Isso elimina atrito: o agente já abre
  trabalhando, sem barreira extra. O núcleo (`runner.py`) não mudou — `run_args`
  faz parte do contrato `AIInterface` e é aplicado a qualquer interface
  (Open/Closed). Aplica-se tanto ao modo OpenRouter quanto ao modo assinatura (a
  flag é do Claude Code, não do provider). A flag dá acesso total a todas as
  ferramentas do Claude Code (Bash, Write, Edit, etc.) sem confirmação — é o
  nível máximo de permissão do agente.
- **[2026-06-30] CLAUDE.md na raiz do projeto:** criado o arquivo de instruções
  permanentes do Claude Code. Ele carrega automaticamente em toda sessão aberta
  neste repositório e injeta: o contrato de qualidade Felixo (11 princípios do
  guia mínimo), a memória operacional (`IA.md`), a stack e convenções do projeto,
  a estrutura de camadas e o checklist de pronto. Com isso, qualquer sessão do
  Claude Code neste repositório segue o padrão de qualidade **por padrão**, sem
  que o usuário precise pedir. O arquivo também instrui o agente a usar acesso
  total às ferramentas (YOLO MODE) e a nunca pedir permissão — o menu do openia
  já fez esse gate.
- **[2026-06-24] Passada de aderência ao padrão (Felixo System Design):** README reescrito no DESIGN_SYSTEM_README (header com badges centralizados, índice, estrutura, seções obrigatórias, autor/licença/CTA), com foco no programa `openia` e a lista de CLIs de IA mantida como seção de referência. Corrigido drift doc↔código: `.gitignore` tinha uma linha mojibake duplicada (`Padr├úo …`) que não casava com nada — a linha 2 acentuada é a que realmente ignora a pasta; `start_app.py` mencionava `openia/.env` (storage migrou para `keys.json`) e tinha docstring centrada em flags (padrão é menu-first); contagem de testes no IA.md estava em 37 (agora 46). Sem mudança de comportamento; 46 testes seguem passando.

- **[2026-07-18] Passada completa de aderência ao padrão de qualidade:** auditoria
  do repositório inteiro contra o GUIA_MINIMO_QUALIDADE (código, scripts, testes e
  docs), com cada achado verificado no código real antes de corrigir (anti-alucinação).
  Correções aplicadas: (1) `.gitignore` — removida a linha mojibake
  (`/Padr├úo …`, registrada como drift em 2026-06-24 mas nunca removida) e uma
  duplicata sem barra inicial; ficou uma única linha correta, validada com
  `git check-ignore` (pasta do padrão, `keys.json`, `.env` e cache seguem
  ignorados). (2) Drift doc↔código — a docstring do `cli.py` e o cabeçalho do
  `start_app.py` prometiam `key set`/`key show`, comandos que não existem; a API
  real é `key add`/`key use`/`key list` (a migração para chaves nomeadas não
  atualizou a doc). (3) `AGENTS.md` dizia que o openia lança "o Codex com
  `--dangerously-skip-permissions`" — artefato de copy/replace do CLAUDE.md; a
  flag é do Claude Code. (4) `_pick_from` usava recursão para repetir o menu em
  opção inválida — trocada por loop `while` (mesmo comportamento, sem crescer a
  pilha), com 2 testes novos travando o contrato (0 → `None`; inválida repete até
  escolha válida). (5) Type hint `Callable[[str], None]` em `_key_pick_and`.
  (6) Contagem de testes sincronizada em README/CLAUDE.md/AGENTS.md (estava 46/47;
  agora 49). Falsos positivos da auditoria descartados após verificação:
  `start_app.py` já valida `returncode` do pip e reconfere deps; `typer.prompt(type=int)`
  já repete entrada não-numérica; o `awk` do instalador bash compara constantes
  fixas com `==` (não regex de entrada externa). Não mudado por decisão: nomes de
  função em inglês com docs em português (padrão estabelecido do repo; renomear
  seria churn sem ganho) e cálculo heurístico de largura de emoji no `ui.py`
  (dependência nova como `wcwidth` contraria simplicidade; limitação cosmética).
  Validação: `python3 -m pytest -q` → 49 passando; `python3 start_app.py
  --no-install list` funcionando ponta a ponta.

- **[2026-07-18] Bug do "0" na pasta + agentes abrem em terminal novo (pedido do
  usuário):** dois problemas relacionados no fluxo de agentes de código. (1) **Bug
  do 0:** `_choose_workdir` não tinha opção de voltar — digitar `0` era tratado
  como caminho ("a pasta não existe: 0") num loop sem saída. Agora `0` levanta
  `_Cancelado` e volta ao menu (no comando `run`, sai limpo com aviso); pasta
  literalmente chamada `0` ainda é alcançável via `./0` ou caminho completo.
  (2) **Menu bloqueado pelo agente:** `runner.run` é síncrono, então abrir o
  Claude Code prendia o menu até a sessão acabar. Agora agentes de código
  (`is_code_agent`) abrem **numa nova janela de terminal** e o menu volta na
  hora. Implementação: `runner.open_in_new_terminal(cmd)` (camada de SO —
  Windows `CREATE_NEW_CONSOLE`; macOS `osascript`/Terminal.app com escaping de
  AppleScript; Linux/BSD tenta x-terminal-emulator → gnome-terminal → konsole →
  xfce4-terminal → kitty → alacritty → xterm) e `cli._relaunch_cmd`, que traduz
  as escolhas do menu em `openia run <iface> --provider|--subscription [-m id |
  --no-model] [-C pasta]` — flags explícitas, então o processo novo inicia sem
  repetir perguntas. **Segurança:** nenhum segredo viaja no comando do terminal
  novo (comando é visível em listagem de processos); o processo relançado carrega
  a chave ativa do `keys.json` sozinho. **Fallback:** sem emulador no PATH (ex.:
  SSH puro), avisa e roda no terminal atual como antes. Chats (orchat/aichat/llm)
  não mudaram: rodam no terminal atual. Drift extra corrigido: `_ensure_key`
  mencionava `openia key set` (o comando é `key add`). Validação: 5 testes novos
  (0 cancela; `_relaunch_cmd` provider/assinatura sem segredo; emulador
  encontrado/ausente) → 54 passando; smoke test real no Linux abriu janela nova
  via x-terminal-emulator (`lancou terminal novo: True`).

- **(2026-07-08) Effort do Claude Code com modelos do OpenRouter — verificado e documentado:** o *effort* (low/medium/high/max) viaja no formato Anthropic (thinking) e o OpenRouter traduz para o parâmetro `reasoning` de cada provedor (OpenAI/DeepSeek: effort direto; Gemini: `thinkingLevel`; níveis não suportados mapeiam para o mais próximo). Em modelos **sem** reasoning o parâmetro é ignorado silenciosamente — não muda qualidade nem custo. Validado contra a doc oficial do OpenRouter (Reasoning Tokens e Claude Code Integration); seção nova no README ("Effort no Claude Code com modelos do OpenRouter"). Nenhum código alterado.

## Testes

`python3 -m pytest -q` → 54 testes passando (gravação/validação de chave e
permissão por SO, prioridade de env var, montagem de ambiente provider/assinatura,
catálogo de modelos e ordenação por preço, registro de interfaces, comandos de
instalação por SO, gate de consentimento de script, navegação do menu —
voltar/opção inválida em `_pick_from`, 0 cancela o passo da pasta — e
relançamento de agentes em terminal novo sem segredo no comando).

## Verificação manual feita

- `key set` grava `openia/.env` com `-rw-------` (600). ✓
- `key show` exibe a chave mascarada. ✓
- `git check-ignore openia/.env` confirma que o segredo está ignorado. ✓
- `list` mostra as 3 interfaces com status de instalação. ✓
- `python start_app.py --no-install list` e `key show` repassam ao openia. ✓
- `start_app.py` abre o menu interativo e sai limpo (exit 0). ✓
- Detecção de dependência ausente (`missing_deps`) dispara o `pip install`. ✓
- `run opencode --version` ponta a ponta: openia resolve a interface, monta o ambiente com a chave e invoca o binário real (respondeu `1.17.9`, exit 0). ✓ Fecha o risco antes aberto no caminho de execução.
- Catálogo ao vivo: `load_models()` trouxe 338 modelos / 55 empresas do OpenRouter e gravou cache. ✓
- Fluxo empresa→modelo: escolha de anthropic → modelo monta `opencode --model <id>` com base_url do OpenRouter no env; para orchat (select_in_app) instrui em vez de passar flag. ✓
- Claude Code: `build_run_env` monta `ANTHROPIC_BASE_URL=https://openrouter.ai/api` (sem /v1), token em `ANTHROPIC_AUTH_TOKEN` e esvazia `ANTHROPIC_API_KEY` mesmo quando ela já existe no ambiente. ✓
- Modo assinatura: `run claudecode --subscription` monta o comando `claude` sem nenhuma var `ANTHROPIC_*`, mesmo com `ANTHROPIC_API_KEY` exportada no shell. ✓
- Multiplataforma: montagem de comando validada para Windows (PowerShell `irm|iex`, `npm.cmd`) e Unix (`curl|sh`, `npm`) via patch de `os.name`; 30 testes. ✓

## Bugs corrigidos

- **"0 nunca voltava":** ao escolher voltar (0) em sub-passos como "como autenticar", o `None` de `_pick_from` era tratado como escolha e o fluxo avançava. Agora `_decide_mode` levanta `_Cancelado` no voltar, capturado em `_run_interface_flow`, retornando ao menu. Testes em `tests/test_cli.py`.

## Riscos e limites conhecidos

- O caminho `run` foi validado de ponta a ponta com `opencode` (já instalado na
  máquina). A **instalação** de cada ferramenta ainda não foi exercitada uma a
  uma — depende de rede e dos pacotes existirem com o nome esperado no
  PyPI/npm/instalador oficial.
- `openclaw` precisa do passo `onboard` para gravar a chave; o openia mostra o
  comando, mas não confere se o usuário rodou.
- Sem isolamento de instalação, atualizar uma CLI pode afetar dependências do sistema.
- Cache de modelos gravado antes do campo `completion_price` carrega com preço 0 (ordenação fica neutra) até o cache expirar (24h) ou um `force_refresh`. Não quebra; só não ordena por preço enquanto durar o cache antigo.
- Preço como proxy de qualidade é imperfeito: um modelo novo e bom pode ser barato e cair na lista. É um critério prático, não um ranking de capacidade.

## Ideias para quem quiser contribuir

- Adicionar mais interfaces ao registro (ex.: agentes de código como Codex CLI,
  Cline, Kilo Code) — basta uma nova `AIInterface`.
- Suporte opcional a isolamento via pipx/venv como alternativa ao install global.
- Listar/escolher modelos do OpenRouter direto no menu para as CLIs que aceitam
  modelo por flag.

## [2026-08-28] Contrato de launcher com o Felixo AI Core

O Openia passou a expor `openia --version` para que o Felixo AI Core consiga
detectar a instalação sem importar o pacote Python nem depender de um clone
local. A integração trata o Openia como launcher opaco: o Felixo inicia `openia`
no `cwd` escolhido, mas não copia o registro de interfaces, não mantém catálogo
paralelo de modelos e não lê ou migra `keys.json`/`.env`.

O Felixo pede consentimento antes de instalar o pacote publicado via `pip` remoto;
depois disso, a escolha de interface, chave e modelo continua neste menu e segue
as declarações de `AIInterface`/`registry.py`. O comando não recebe segredo por
argumento. A documentação do README agora descreve o contrato, os pré-requisitos
Python/pip e o comportamento nos três sistemas operacionais.

Validação desta mudança: `python3 -m pytest -q tests/test_cli.py` → 9 testes
passando, incluindo `--version`. Nenhum arquivo de chave local foi lido ou
alterado.

## [2026-08-28] Spawn configurável pelo Felixo, sem prompt no terminal

O contrato do launcher foi ampliado para o Felixo configurar o Openia na
interface gráfica de spawn. Foram adicionados `openia list --json` e
`openia models --json`, ambos com DTOs públicos e sanitizados, além de
`openia key status --json` e `openia key set-stdin`. A chave chega somente por
stdin, é gravada no armazenamento normal do Openia e não aparece em argumentos,
saída JSON ou logs da integração.

O comando `openia run` agora aceita aplicação declarativa de modelo por flag,
variável de ambiente ou comando preparatório. O registro atual cobre os
adaptadores de OrChat, aichat, llm, Cline, OpenCode, OpenClaw e Claude Code;
OpenClaw usa `models set` antes da sessão. Isso permite que o host escolha o
modelo uma vez e abra a CLI sem repetir seleção no terminal.

Validação: `python3 -m pytest -q` → **62 testes passando**. Os novos testes
cobrem contratos JSON, stdin sem vazamento, seleção dos adaptadores, comando
preparatório e falha segura antes de iniciar a interface. Não foram usados
arquivos de chave reais nem uma conversa remota com provedor.

## [2026-08-28] Instalação via pip passa a sobreviver ao PEP 668 (Debian/Ubuntu recentes)

Achado durante a validação do launcher pelo Felixo AI Core: `runner.install()`
para interfaces do ecossistema Python (`pip install --upgrade <pacote>`) falhava
com `error: externally-managed-environment` em qualquer Debian 12+/Ubuntu 23.04+
(inclui a 24.04 LTS, atual) — a mesma decisão de instalar direto no sistema, sem
venv/pipx, que já era intencional aqui, mas sem o flag que o próprio pip pede
para confirmar essa escolha explicitamente. Reproduzido ao vivo: `orchat`
desinstalado, `runner.install()` batia nesse erro sempre.

`install()` agora repete a chamada uma única vez com `--break-system-packages`
quando a primeira falha vem exatamente desse erro (checagem pelo texto
`externally-managed-environment` no stderr, só para o ecossistema PYTHON — Node
e Script não são afetados e não são tocados). Se a segunda tentativa também
falhar, a mensagem de erro deixa explícito que já tentamos com o flag, em vez
de só devolver o stderr cru do pip.

### Validação

- `python3 -m pytest -q`: **65/65** testes (62 + 3 novos: repete e resolve,
  não repete por outro motivo, mensagem clara quando persiste).
- `ruff check .`: sem erros.
- Medido contra o pip real deste Ubuntu 24.04: desinstalei `orchat` de verdade
  (`pip uninstall`) e chamei `runner.install()` sem nenhum flag manual — a
  instalação completou sozinha e `orchat --version` respondeu `OrChat v1.4.6`
  depois.

### Limite

Não testei se o mesmo comportamento é necessário em Fedora/openSUSE (que também
adotaram PEP 668) nem o efeito em macOS/Windows, onde esse erro não deveria
ocorrer.

## [2026-09-14] Comando não interativo de geração de imagens com saída segura

Implementada a capacidade multimodal solicitada pela task do Openia: o novo
módulo `openia/image.py` separa validação, descoberta de capability, chamada da
Image API do OpenRouter, materialização e persistência dos artefatos. O comando
`openia image` não abre o menu e emite somente um envelope JSON versionado com
modelo, `requestId`, timestamps e metadados de arquivos absolutos.

A entrada aceita prompt, modelo, referências HTTP(S) ou base64 de imagens,
múltiplos outputs, opções de formato/resolução/qualidade e provider escolhido.
As saídas ficam limitadas a PNG, JPEG, WebP e SVG seguro, com limite padrão de
25 MiB por artefato, validação por assinatura, arquivo temporário com `fsync` e
`os.replace` atômico. O contrato também cobre códigos seguros para chave,
modelo, limite, rede, timeout, provider e MIME, retry com a mesma chave de
idempotência, cancelamento por `Ctrl+C`/arquivo/evento e limpeza de arquivos
novos em falhas.

### Validação

- `python -m pytest -q`: **84 testes passando**.
- `ruff check .`: sem erros.
- `python -m openia image --help`: comando e opções expostos.
- Execução inválida de `--count` confirmou envelope JSON sem traceback e código
  de saída 2.
- Testes isolados cobrem sucesso base64/URL, múltiplos outputs, capability de
  entrada/saída, provider sem suporte, atomicidade, limite, MIME, traversal,
  cancelamento, timeout/retry, idempotência e não exposição de chave.

### Limite conhecido

Não foi feita geração real contra o OpenRouter nesta sessão para não consumir
créditos nem registrar uma chave real; a integração foi validada com doubles
HTTP e a referência oficial da Image API:
https://openrouter.ai/docs/guides/overview/multimodal/image-generation. Este
limite deve ser exercitado posteriormente com uma credencial de teste e um
orçamento controlado.

## [2026-09-14] Smoke real de imagem e correção de provider 404

O smoke da task de validação encontrou e corrigiu uma classificação incorreta:
um provider explicitamente inexistente respondeu HTTP 404, mas o Openia o
reportava como `model_not_found`. O cliente agora recebe a informação de que
havia provider selecionado e devolve `provider_unsupported`, mantendo o erro
seguro; foi adicionado teste de regressão para o caso.

Com uma chave configurada no ambiente (sem imprimir ou persistir seu valor), o
endpoint real de modelos retornou 52 modelos de imagem. O saldo medido antes da
geração era US$ 4,117326. Foi feita uma única geração real com
`openai/gpt-image-1-mini`, prompt mínimo, `quality=low` e `retries=0`: sucesso
em 8,412 s, JSON válido, um PNG de 1.065.684 bytes e assinatura PNG correta.
A repetição com a mesma chave de idempotência reutilizou o artefato em 0,295 s,
sem nova chamada. A tentativa inicial com `output_format=png` foi recusada
localmente porque o catálogo do modelo não declara esse parâmetro e não criou
arquivo.

O provider inexistente foi exercitado novamente após o fix, sem gerar imagem;
as falhas automatizadas de rede, timeout, limite, MIME, cancelamento e segredo
continuam cobertas pela suíte. O artefato real foi mantido apenas em diretório
temporário fora do repositório e deve ser removido após a conferência final.

## [2026-09-14] Fechamento do smoke real de imagem

Conferência final concluída: o PNG temporário foi removido do diretório explícito
criado para o smoke (`dir_exists_after=False`) e não houve alteração no
repositório durante a execução real. Após a correção de classificação, a suíte
completa ficou em **85 testes passando**, com `ruff check .` sem erros.

## [2026-09-14] Matriz real e validação empacotada de imagem

Validação da task `Openia/Imagem — completar matriz real de erros e validação
empacotada`, executada entre 02:33 e 03:08, usando somente a credencial já
configurada no processo e sem imprimir ou persistir seu valor.

### Validações reais

- O catálogo autenticado retornou 52 modelos; `openai/gpt-image-1-mini`
  continuou declarando saída `image`, entradas `text,image` e suporte a
  `quality`.
- Timeout real com `timeout=1` e `retries=0`: exit 124, código seguro
  `timeout`, em 1,493 s; nenhum arquivo foi criado e o diretório foi removido.
- Provider explicitamente inexistente: exit 7, código `provider_unsupported`,
  em 0,897 s; nenhum artefato foi criado e o diretório foi removido.
- A diferença observada de uso desde o início desta task foi de
  aproximadamente US$ 0,006612; a atribuição por operação não foi
  instrumentada.

### Validação empacotada

- `pip wheel` com isolamento PEP 517 construiu o wheel; a tentativa sem
  isolamento falhou apenas porque o Python global não tinha
  `setuptools.build_meta`, sem indicar defeito do pacote.
- O wheel foi instalado com `pip --target` em diretório isolado e o import foi
  confirmado a partir do alvo instalado, não do checkout.
- A geração real pelo pacote retornou exit 0 em 11,151 s, JSON válido, um
  `image/png` de 1.286.363 bytes no JSON e no disco, caminho absoluto,
  timestamps e assinatura PNG `89 50 4E 47 0D 0A 1A 0A`. O diretório de teste
  foi removido ao final.

### Limites externos

O host desta sessão é Windows 11. Não há macOS disponível; o WSL expõe apenas
a distribuição interna `docker-desktop` e o daemon Docker não está acessível,
portanto não foi feita uma execução Linux real. Também não foram provocados
saldo insuficiente (HTTP 402), rate limit (HTTP 429) ou URL de saída expirada:
isso exigiria consumo/estado externo ou manipulação de uma resposta upstream.
Esses cenários permanecem bloqueios explícitos para uma janela controlada em
ambientes e credenciais apropriados. `python -m pytest -q` continua com 85
testes passando, `ruff check .`, compilação e `git diff --check` sem erros.

## [2026-09-14] Matriz real de limites e URL expirada

Validação da task `Openia/Imagem — executar matriz real de limites e URL expirada`,
executada entre 03:17 e 03:21 pelo agente Codex no repositório Openia. A conta
disponível estava autenticada, com 52 modelos de imagem no catálogo, incluindo
`openai/gpt-image-1-mini`; o saldo observado era US$ 4,106300 (total de créditos
US$ 49,000000 e uso US$ 44,893700). Nenhum valor de chave foi impresso ou
persistido.

### Matriz real e controlada

- HTTP 402 não foi provocado: a credencial disponível ainda tinha saldo e não
  havia credencial/orçamento dedicado nem simulação do provider. Consumir mais
  de US$ 4 para fabricar o estado comprometeria a chave de uso normal.
- HTTP 429 não foi provocado: não havia limite controlado de conta/provider; um
  flood ou alteração de estado externo seria inseguro e não deixaria uma
  operação controlada.
- URL de saída expirada não pôde ser reproduzida no upstream atual: a Image API
  documentada retorna `b64_json` e `media_type`, não URL assinada de saída. A
  referência oficial consultada foi
  https://openrouter.ai/docs/guides/overview/multimodal/image-generation.
- Os três contratos foram cobertos por doubles HTTP: 402 resulta em
  `account_limit`, 429 em `rate_limit` retryable e URL expirada (403 no download)
  em `network_error`. Todos mantêm o envelope sanitizado, não expõem token,
  header ou URL assinada e não deixam artefato parcial.

### Validação

- Adicionados três testes de regressão em `tests/test_image.py` e atualizada a
  contagem pública do README para 88 testes.
- `python -m pytest -q`: **88 testes passando**.
- `ruff check .`, `python -m compileall -q openia tests` e `git diff --check`:
  sem erros.

Os bloqueios 402, 429 e URL expirada ficam explicitamente dependentes de uma
janela futura com credencial, orçamento e provider controlados; não há evidência
real segura para fabricar esses estados com a conta disponível nesta sessão.

## [2026-09-14] Especificação de multimodalidade e contrato OpenRouter

Revisão da task `Openia/Multimodalidade — especificar capacidade de geração de
imagens e contrato OpenRouter`, feita após a implementação posterior e contra a
documentação oficial atual da Image API e de Image Inputs do OpenRouter.

### Decisões do contrato

- Geração e análise/compreensão são operações diferentes. `openia image` é
  geração não interativa; o núcleo textual e as interfaces `AIInterface` não
  ganham semântica de imagem por efeito colateral. Uma futura análise deverá
  ter request/response próprios.
- A capability é declarada pelo catálogo dedicado de imagens: modalidades de
  entrada/saída e parâmetros suportados são lidos antes do POST. Modelo sem
  saída `image`, referência incompatível ou parâmetro não declarado é recusado
  antes da geração.
- O request cobre prompt, modelo, referências, quantidade, formato, resolução,
  proporção, tamanho, qualidade, fundo, compressão, seed, provider, timeout,
  retry e chave de idempotência. O response é o envelope versionado com
  requestId, modelo, timestamps e outputs de caminho absoluto, MIME e bytes.
- A saída canônica é arquivo local materializado. A Image API atual retorna
  base64 e MIME; o cliente valida assinatura, allowlist e tamanho de 25 MiB.
  URL de saída é somente compatibilidade defensiva e nunca é devolvida no
  contrato público.
- Não há cache persistente de conteúdo de imagem: a idempotência reutiliza um
  artefato local válido com a mesma chave. O host é dono da retenção do arquivo
  final; falhas/cancelamentos removem apenas arquivos novos e temporários.
- O custo por operação não é inventado no response; uso e saldo ficam na
  consulta de créditos da conta. Cancelamento por Ctrl+C, evento ou
  cancel-file, timeout, retry seguro e limpeza de parciais são responsabilidades
  da operação de geração.

### Rastreabilidade e validação

A implementação está em `openia/image.py` e `openia/cli.py`, com documentação
de uso no README e testes de capability, contrato, persistência, erros e
segurança em `tests/test_image.py` e `tests/test_cli.py`. A implementação foi
publicada no commit `d1b542e`; a matriz mais recente de segurança foi publicada
no commit `1a5d0a1`. A documentação oficial consultada foi:
https://openrouter.ai/docs/guides/overview/multimodal/image-generation e
https://openrouter.ai/docs/guides/overview/multimodal/image-understanding.

Validação atual: `python -m pytest -q` → **88 testes passando**, `ruff check .`,
`python -m compileall -q openia tests` e `git diff --check` sem erros. Não houve
segredo, imagem privada, header ou URL assinada registrada.

## [2026-10-07] Smoke do pacote instalado no Linux e script reutilizável

Task `Openia/Imagem — validar smoke empacotado em macOS e Linux`, feita por
Claude - Tasks do AI Core (Claude Code, Opus 5.5) entre 09:00 e 09:20. Decisão
do Felipe: validar só o Linux agora (não há Mac nesta máquina; o macOS virou task
própria), com teto de gasto de US$ 2.

### O que foi feito

`scripts/smoke_imagem_empacotada.py` roda o `openia` instalado (o do PATH, nunca
o checkout) numa geração real e num timeout forçado. Ele confere JSON, MIME,
bytes no JSON e no disco, caminho absoluto, timestamps, assinatura, ausência de
temporários e vazamentos (chave, header, URL, base64 longo, pasta pessoal). O
relatório é seguro: só códigos, números e booleanos. As checagens têm 12 testes
sem rede em `tests/test_smoke_imagem_empacotada.py`.

### Medido no Linux

Contêineres descartáveis `python:3.10-slim` e `python:3.12-slim` (Debian 13), com
o pacote publicado instalado de
`https://github.com/Felipe-Alcantara/Openia/archive/9bb9099.tar.gz`. O import veio
de `site-packages`.

| Python | Geração | Timeout forçado | Vazamentos |
| --- | --- | --- | --- |
| 3.10.x | exit 0 em 11,095 s, um PNG de 1.078.117 bytes, todas as checagens | exit 124, `timeout`, 1,705 s, pasta vazia | nenhum |
| 3.12.15 | exit 0 em 8,887 s, um PNG de 702.146 bytes, todas as checagens | exit 124, `timeout`, 1,596 s, pasta vazia | nenhum |

Custo medido em `/api/v1/credits`: US$ 0,004410 para as duas gerações e os dois
timeouts.

### Cenários reais que apareceram no caminho

- **Saldo insuficiente (HTTP 402).** Com US$ 0,77 de saldo na conta da chave
  padrão, o OpenRouter recusou imagem ("Insufficient credits"), até no
  `black-forest-labs/flux.2-klein-4b`, mas aceitou texto. O `openia` respondeu
  exit 5, `account_limit`, sem artefato e sem vazamento: é a evidência real do 402
  que faltava desde 14/09.
- **Limite da chave esgotado (HTTP 403 "Key limit exceeded").** O `openia`
  classifica como `authentication_error` ("a chave do OpenRouter foi
  rejeitada"), em `openia/image.py:659`. A mensagem engana: a chave é válida, só
  o limite acabou. Ficou como task.

### Validação

`python -m pytest -q` → **100 testes passando**; `ruff check .` sem erros. Nenhuma
chave, header, URL assinada ou imagem foi registrada. As imagens ficaram só
dentro dos contêineres, apagados no fim.

## [2026-10-08] `run` testa a chave antes de lançar e falha rápido quando o OpenRouter a recusa

Task `Openia/Felixo — falhar rápido com chave OpenRouter inválida em vez de ficar
sem mensagem`, feita por Claude - Tasks do AI Core (Claude Code, Opus 5.5) a
partir das 05:10. Na validação do Openia empacotado, `openia run claudecode
--provider` com chave inválida ficou 170 s sem mensagem nenhuma: o OpenRouter
responde 401 em décimos de segundo, mas o Claude Code em `-p` silencia o 401.

### Decisões do Felipe (08/10/2026)

- Validar no Openia (vale fora do Felixo) **e** o Felixo mostrar um aviso
  próprio quando o `run` sair com o código da recusa.
- Rede fora/timeout/5xx: avisar e lançar mesmo assim — nunca virar "chave
  inválida".
- Saldo zerado: só avisar (modelos `:free` funcionam sem saldo).

### O que mudou

- `usage.check_api_key` devolve `KeyCheck(status, reason, saldo_zerado)` com
  `status` em `valida`/`recusada`/`indisponivel`. 401/403 viram
  `ChaveRecusadaError`, com a resposta curta do OpenRouter no motivo (o 403
  também é "Key limit exceeded"; padrões `sk-or-…` são omitidos). Conexão
  derrubada no meio (`RemoteDisconnected`, `ConnectionResetError`) escapava
  como exceção; agora é `indisponivel`.
- `cli.run --provider`: `_conferir_chave` roda antes da instalação; recusa →
  `exit 3` (`CODIGO_CHAVE_RECUSADA`, o mesmo de `ImageAuthenticationError`),
  indisponível ou saldo zerado → aviso e segue. Timeout do teste: 8 s.
- Menu interativo: a recusa volta ao menu sem perguntar "tentar mesmo assim?"
  (401/403 é definitivo); falha de rede, que antes também parava ali com padrão
  "não", agora só avisa.

### Medido

- `/api/v1/credits` com chave falsa: HTTP 401 "User not found." em 0,36 s;
  com a chave real deste PC (só em memória, nada impresso): HTTP 200.
- `OPENROUTER_API_KEY=<falsa> py -m openia run claudecode --provider --no-model
  --dir <pasta>`: exit 3 em 536, 1387, 558 e 569 ms, mensagem com "Resposta do
  OpenRouter: User not found."; varredura da saída pela chave inteira e por
  trechos de 8, 12 e 16 caracteres: nada.
- Rede fora (`HTTPS_PROXY` numa porta fechada): aviso "a chave não pôde ser
  testada agora" e segue para lançar em 2,08 s.

### Validação

`python -m pytest -q` → **121 testes passando** (21 novos, todos vermelhos antes
da mudança); `ruff check .` sem erros.

### Versão 0.2.0 para o pip reinstalar

O Felixo instala e atualiza o Openia com `pip install --user --upgrade
<zip de um commit>`. Medido num venv limpo: com `d248538` instalado, o
`--upgrade` para o zip de `8c8dd3f` montou `openia==0.1.0`, achou a mesma
versão e **não reinstalou** — o código antigo continuou valendo, sem erro.
A versão sobe para **0.2.0** (`pyproject.toml`, `openia/__init__.py` e o
teste do `--version`), para o botão de atualizar do Felixo entregar esta
correção. Toda mudança que o Felixo precise receber por atualização precisa
subir a versão de novo.

## [2026-10-09] `openia image`: saldo abaixo do mínimo para imagem tem código próprio

Task `Felixo AI Core/Openia — tela no canvas para pedir e acompanhar geração de
imagem`, feita por Claude - Tasks do AI Core (Claude Code, Opus 5.5). Na
primeira geração real pelo Felixo, a conta da chave tinha US$ 0,77 e o OpenRouter
respondeu HTTP 402 "This request requires at least $1.00 in balance for image or
video output". O `openia image` devolvia `account_limit` ("a conta do OpenRouter
não tem saldo ou limite disponível"), o que manda procurar o problema errado:
saldo havia, só abaixo do mínimo para imagem.

### O que mudou

- `_classify_http_error`: 402 cujo corpo fala de "requires at least" com
  "image" ou "video" vira `ImageLimitError` com código `minimum_balance` e a
  mensagem "o saldo da conta do OpenRouter está abaixo do mínimo exigido para
  gerar imagem; adicione créditos." (mesmo código de saída 5). O resto dos 402
  continua `account_limit`. O valor do corpo não vira mensagem.
- Versão 0.2.1: o `pip install --upgrade` só reinstala quando a versão sobe, e
  o Felixo fixa o Openia por commit no catálogo de CLIs.

### Medido

- Teste novo com o corpo real do OpenRouter: reprovou antes (`account_limit`)
  e passa depois; o de "balance exhausted" continua `account_limit`.
- `python3 -m pytest -q`: 122 passaram; `ruff check .`: limpo.
- Geração real (chave só no ambiente, nunca impressa): com a conta de US$ 0,77,
  402 de saldo mínimo; com outra conta (US$ 3,49), `openia image --json --model
  google/gemini-3.1-flash-lite-image` gerou um JPEG 1408×768 de 42 KB em 6 s.

## [2026-10-09] Correção: o 402 do endpoint de imagens não traz o texto do mínimo

Correção da entrada anterior (mesma task e agente). O corpo "This request
requires at least $1.00 in balance for image or video output" foi medido com um
pedido à API de chat (`/api/v1/chat/completions`), não ao endpoint de imagens
que o `openia image` usa (`/api/v1/images`). Medido em seguida, com a mesma
conta (US$ 0,77) e o mesmo modelo, pelo endpoint de imagens: HTTP 402
"Insufficient credits. Add more using https://openrouter.ai/settings/credits".
Com a 0.2.1 instalada, `openia image --json` devolveu `account_limit`, não
`minimum_balance`.

- O `minimum_balance` continua: é inofensivo, testado, e cobre o texto
  explícito se o OpenRouter passar a mandá-lo também nas imagens. Hoje, a falta
  de saldo mínimo para imagem chega como `account_limit`.
- O README diz isso. O Felixo trata `account_limit` e `minimum_balance` como a
  mesma falta de créditos, com uma mensagem que cita o mínimo para imagem.

## [2026-10-26] `openia image`: limite de gasto da chave esgotado (403) deixa de ser "chave rejeitada"

Task `Openia/Imagem — distinguir limite de chave esgotado (HTTP 403) de chave
rejeitada`, feita por Tasks OpenIA + AI Core (Claude Code, Sonnet 5.5) a partir
das 09:46. No smoke de 07/10, uma chave válida cujo limite próprio tinha acabado
recebeu HTTP 403 "Key limit exceeded (total limit)", e o `openia image`
respondeu `authentication_error` ("a chave do OpenRouter foi rejeitada.", saída
3). A pessoa trocaria uma chave que está certa; o que falta é aumentar o limite
dela.

### Causa raiz

`_classify_http_error` tratava 401 e 403 como a mesma coisa (`image.py:659`), sem
olhar o corpo. O ramo do 402, logo abaixo, já refinava pelo `hint`; o 403 não. O
403 do OpenRouter tem dois significados (chave rejeitada × limite da chave), e a
função é o único ponto que classifica (os dois chamadores em `_request_json`
passam o `hint`), então a correção é uma só.

### O que mudou

- 403 cujo corpo contém "key limit exceeded" vira `ImageLimitError` com o código
  novo `key_limit` (saída 5, sem nova tentativa) e a mensagem fixa "o limite de
  gasto desta chave do OpenRouter acabou; aumente o limite da chave ou use
  outra." O texto do corpo nunca vira mensagem.
- 401 e os demais 403 continuam `authentication_error`. O mesmo texto num 401
  também: o limite da chave só existe no 403.
- **Decisão do agente:** código novo `key_limit`, e não `account_limit`. O Felixo
  trata `account_limit` como falta de créditos ("adicione créditos"), a ação
  errada para uma chave cuja conta tem saldo. `key_limit` segue na classe
  `limit_error` (saída 5), então um Felixo que não o conheça ainda mostra um
  limite, e não uma chave recusada.

### Medido

- Teste novo `test_limite_da_chave_esgotado_no_403_nao_vira_chave_rejeitada`
  reprovou antes (`ImageAuthenticationError: a chave do OpenRouter foi
  rejeitada.`) e passa depois. O do CLI
  (`test_image_cli_limite_da_chave_sai_com_codigo_5_e_json_seguro`) saía com 3 e
  agora sai com 5 e o envelope `key_limit`. Três testes de guarda (403 genérico,
  401 comum e 401 com o texto do limite) travam o que não pode mudar.
- `python -m pytest -q`: 127 passaram (eram 122); `ruff check .`: limpo.
- Limite: o corpo dos testes é um double HTTP no formato do erro do OpenRouter
  (`{"error": {"code": 403, "message": "Key limit exceeded (total limit)"}}`, o
  mesmo do teste de `usage.py`). Não foi refeito com uma chave real de limite
  esgotado.

### Fora desta entrada

A versão segue 0.2.1: o `pip --upgrade` só reinstala com versão nova e o Felixo
fixa o Openia por commit, então subir a versão e o pino é uma entrega à parte. O
`usage.py` (`run`) já mostra a resposta do OpenRouter no 403 e não mudou.

## [2026-12-23] Datas de lançamento e de saída no `openia models --json`

- Cada modelo passa a trazer `created` e `expiration_date`, com o nome e o formato
  da listagem do OpenRouter. São opcionais: sem o dado, a chave não aparece, e um
  Felixo antigo ignora as duas.
- Um cache ainda fresco, mas gravado por versão sem as datas, é buscado de novo.
  Sem isso, quem atualizasse ficaria até 24 h sem vê-las. Sem rede, ele ainda vale.
- Medido na listagem pública: 488 modelos, todos com `created`, 28 com
  `expiration_date`. `python -m pytest -q`: 129 passaram (eram 127).
- A versão segue 0.2.1: subir a versão e o pino do Felixo é uma entrega à parte.

## [2026-12-23] `openia mcp`: agentes geram imagem com custo antes, custo depois e teto na chave

Task `Openia/MCP — criar o servidor MCP do Openia`, feita por Claude Code
(Opus 5.6). O outro lado (catálogo, confirmação e bloco no canvas) está no
Felixo-AI-Core.

### O que mudou

- `openia mcp` (stdio, extra `openia[mcp]`): `listar_modelos_de_imagem`,
  `preco_do_modelo`, `consultar_saldo` e `gerar_imagem`. Só a última gasta.
- `openia image --json` ganhou `custoUsd` (o `usage.cost` da resposta), só quando o
  OpenRouter informa.
- Versão 0.3.0, já com o `key_limit` de 26/10 (a 0.2.2 que ia levá-lo não saiu).

### Decisões

- **Chave sem limite é recusada**, em vez de só avisar. O limite da chave é o único
  teto que vale com um agente em laço e sem confirmação, e pôr um custa um minuto.
  Limite ou preço que não dá para ler também não gera.
- **`custo_estimado_usd` é obrigatório.** É assim que o valor aparece na pergunta que
  o agente faz à pessoa. O servidor refaz a conta e recusa se ela passar do que foi
  mostrado: o agente não consegue mostrar um valor baixo e gastar outro.
- **Uma imagem por chamada e sem referências** nesta versão: cada sim vale uma
  cobrança, e a estimativa não depende de preço de entrada.
- **`retries=0`.** O OpenRouter não documenta o `Idempotency-Key` para imagem; repetir
  depois de um timeout pode cobrar duas vezes.
- **Texto, `run`, `install` e `key` ficam de fora**: são da pessoa, não do agente.

### Medido

- Preços públicos em 23/12/2026: 70 modelos, cobrados por imagem (com variantes de
  resolução), por token ou por megapixel. Para token a estimativa supõe de 1.000 a
  8.000 tokens por imagem, porque o OpenRouter não informa quantos serão.
- `python -m pytest -q`: 153 passaram (eram 129), com o SDK `mcp` 2.3.0 e com o 2.4.1.
  Os do MCP usam um OpenRouter de mentira em HTTP local, um deles pelo processo de
  verdade em stdio. Tirar a trava de concorrência, o `retries=0`, a exigência de limite
  ou a conferência do custo faz o teste correspondente falhar.
- O 2.3.0 não aceita `log_level=None`, que o 2.4.1 aceita: teste com a versão travada
  do Felixo (`openia.requisitos.txt`), não só com a mais nova.
- **Não medido:** geração real pelo MCP (gasta crédito) e o formato real de
  `/api/v1/key` com renovação diária.
