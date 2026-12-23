# 🤖 openia

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Typer](https://img.shields.io/badge/CLI-Typer-009688?style=for-the-badge&logo=typer&logoColor=white)
![OpenRouter](https://img.shields.io/badge/OpenRouter-API-6E56CF?style=for-the-badge)
![Tests](https://img.shields.io/badge/Tests-100%20passing-2ea44f?style=for-the-badge&logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**Escolha, instale e abra uma CLI de IA de terminal já configurada com sua chave do OpenRouter — pelo menu do Openia ou pela interface hospedeira.**

[🚀 Como Usar](#-como-usar) • [🧩 Interfaces](#-interfaces-suportadas) • [🔐 Segurança da Chave](#-segurança-da-chave) • [📚 Referência de CLIs de IA](#-referência-melhores-clis-de-ia-para-o-terminal)

</div>

---

`openia` é um pequeno launcher em Python que tira o atrito de usar CLIs de IA no
terminal: no uso direto, você escolhe a ferramenta num **menu interativo**; em
integrações, a aplicação hospedeira consulta o catálogo JSON e abre uma interface
já configurada. O openia continua sendo a fonte única da chave e do catálogo de
modelos, cuja lista vem da API do OpenRouter ao vivo.

## 📋 Índice

- [📋 Sobre o Projeto](#-sobre-o-projeto)
- [📁 Estrutura do Projeto](#-estrutura-do-projeto)
- [🚀 Como Usar](#-como-usar)

- [🖼️ Geração não interativa de imagens](#-geração-não-interativa-de-imagens)
- [🧩 Integração com o Felixo AI Core](#-integração-com-o-felixo-ai-core)
- [🤖 Servidor MCP: imagem para agentes](#-servidor-mcp-imagem-para-agentes)
- [🧬 Escolha de Modelo (empresa → modelo)](#-escolha-de-modelo-empresa--modelo)
- [🧩 Interfaces Suportadas](#-interfaces-suportadas)
- [🔑 Várias Chaves Nomeadas](#-várias-chaves-nomeadas)
- [🔐 Segurança da Chave](#-segurança-da-chave)
- [🧾 Custo no Claude Code](#-custo-no-claude-code)
- [🧠 Effort no Claude Code com modelos do OpenRouter](#-effort-no-claude-code-com-modelos-do-openrouter)
- [💻 Multiplataforma](#-multiplataforma)
- [🧪 Testes](#-testes)
- [📚 Referência: Melhores CLIs de IA para o Terminal](#-referência-melhores-clis-de-ia-para-o-terminal)
- [⚠️ Limitações](#️-limitações)
- [📝 Licença](#-licença)
- [👤 Autor](#-autor)
- [🤝 Contribuições](#-contribuições)

---

## 📋 Sobre o Projeto

CLIs de IA de terminal são poderosas, mas cada uma instala de um jeito, espera a
chave em uma variável diferente e configura o provedor à sua maneira. O `openia`
padroniza essa porta de entrada: um único comando abre um **menu** onde você
**escolhe a interface**, **configura a chave do OpenRouter** e **inicia** a
ferramenta já apontada para o provedor certo.

- **🎯 Menu primeiro** — nada de decorar flags; tudo se resolve no menu.
- **🔐 Chave segura** — guardada localmente (gitignored, `600` no Unix), nunca no código.
- **🧬 Modelo por empresa** — escolha Anthropic/OpenAI/Google… e depois o modelo, com preço por linha.
- **🧩 Aberto para extensão** — adicionar uma CLI nova é registrar uma `AIInterface`; o núcleo não muda.

---

## 📁 Estrutura do Projeto

```
Openia/
│
├── 📁 openia/                  # Pacote principal (camadas finas e separadas)
│   ├── 📁 interfaces/
│   │   ├── base.py             # Contrato AIInterface (descrição de uma CLI)
│   │   └── registry.py         # Registro das CLIs suportadas (único ponto a editar)
│   ├── cli.py                  # Comandos Typer (list/key/install/run) e o menu
│   ├── image.py                # Geração segura de imagens e artefatos JSON
│   ├── mcp_server.py           # Servidor MCP: imagem para agentes, com teto
│   ├── config.py               # Chaves do OpenRouter + montagem do ambiente
│   ├── runner.py               # Instalar / detectar / executar (isola pip, npm, SO)
│   ├── models.py               # Catálogo de modelos do OpenRouter (com cache 24h)
│   ├── ui.py                   # Apresentação do menu (molduras, cores, prompts)
│   └── usage.py                # Uso/saldo no OpenRouter e validação de chave
│
├── 📁 tests/                   # Testes (pytest) — 100 passando
├── 📁 scripts/                 # Instaladores do comando `openia` por shell
├── start_app.py                # Porta de entrada única: menu interativo
├── IA.md                       # Contexto operacional (decisões, bugs, testes)
├── README.md                   # Este arquivo
└── LICENSE
```

---

## 🚀 Como Usar

### Opção 1: Forma mais fácil (Recomendado!) 🌟

Um comando só — ele instala o que precisa e abre o **menu interativo**:

```bash
python start_app.py
```

No menu você escolhe tudo sem decorar comando — as quatro ações do contrato de
porta de entrada estão lá: **Iniciar/Rodar** uma interface, **Instalar/Setup**
de uma CLI, **Configurar** a chave do OpenRouter (gere em
https://openrouter.ai/keys) e **Status/Sair**. Agentes de código abrem **num
terminal novo** e o menu continua livre na hora; chats rodam aqui mesmo e, quando
a sessão termina, você volta ao menu. Para sair, escolha `0`.

```
╭──────────────────────────────────────────────────────────────╮
│                            openia                             │
│          interfaces de IA no terminal · OpenRouter           │
╰──────────────────────────────────────────────────────────────╯

 Escolha uma interface
 ──────────────────────────────────────────────────────────────
  [1] 💬 OrChat · não instalada
  ...
  [7] 🧠 Claude Code · instalada

 Instalar e configurar
  [8]  📦 Instalar / Setup de uma interface
  [9]  🔑 Chaves do OpenRouter · ativa: pessoal

 Status e uso
  [10] 🩺 Status do openia
  [11] 📊 Ver meu uso/saldo no OpenRouter
  [12] 🧾 Statusline de custo no Claude Code
  [0]  sair
```

> Não é um servidor web: por ser uma CLI interativa, o `start_app.py` não tem
> `restart`/porta/navegador; o equivalente a "abrir o app" é abrir o menu.

#### 📁 Pasta do projeto (agentes de código)

Ao iniciar um **agente de código** (Claude Code, opencode, cline, OpenClaw), o
openia pergunta **em qual pasta** ele deve rodar — essa é a raiz do projeto que o
agente lê e edita. Por padrão é o diretório atual (Enter aceita); você pode
digitar outro caminho, ou `0` para voltar ao menu. Assim o agente já abre no
repositório certo, **sem precisar indicar o caminho no prompt**.

O agente abre **em uma nova janela de terminal** (Windows/macOS/Linux; no Linux,
o primeiro emulador encontrado — x-terminal-emulator, gnome-terminal, konsole,
kitty…), e o menu do openia fica livre imediatamente: dá para abrir outro agente,
ver o uso ou sair. Se nenhum emulador existir (ex.: sessão SSH pura), o agente
roda no terminal atual, como antes. A chave nunca viaja no comando do terminal
novo — o processo relançado a carrega do `keys.json`.

> **Claude Code — histórico:** o Claude Code indexa o histórico de sessões
> **pela pasta do projeto** (`~/.claude/projects/<caminho>`). Para o `/resume`
> mostrar o mesmo histórico que você vê na **extensão do VS Code**, rode o agente
> no **mesmo caminho** do repositório aberto no editor — é exatamente o que o
> openia pede e valida nesse passo.

Pela linha de comando, a flag `--dir`/`-C` define a pasta sem perguntar:
`openia run claudecode -C /caminho/do/projeto`.

### Opção 2: Para desenvolvedores

Dá pra chamar o módulo direto (requer `pip install typer`):

```bash
python3 -m openia                # menu interativo
python3 -m openia key add pessoal # pede a chave sem mostrar na tela
python3 -m openia run orchat     # instala (se preciso) e abre a interface
```

> Instalando o pacote (`pip install -e .`) o comando vira apenas `openia`.

## 🧩 Integração com o Felixo AI Core

O Felixo AI Core pode iniciar o `openia` como um launcher no terminal do canvas.
O contrato é intencionalmente pequeno: o Felixo verifica `openia --version`,
consulta `openia list --json` e `openia models --json`, e não mantém uma segunda
lista de interfaces ou modelos.

Cada modelo de `openia models --json` traz `id`, `vendor`, `name` e
`completionPrice` e, quando o OpenRouter informa, `created` (lançamento, epoch em
segundos) e `expiration_date` (dia em que o modelo sai, `AAAA-MM-DD`).

Na configuração de spawn do Felixo, a pessoa escolhe a interface, o modelo e a
chave na própria interface gráfica. A chave é enviada uma vez ao comando oculto
`openia key set-stdin felixo --json` por stdin; ela nunca entra em argumento,
preferência do canvas ou saída devolvida ao renderer. Depois o terminal nasce
com uma chamada explícita, sem prompt de configuração:

```text
openia run <interface> --provider --model <empresa/modelo> --dir <projeto>
```

Antes de instalar ou lançar a ferramenta, o `run --provider` testa a chave em
`/api/v1/credits` (décimos de segundo; a chave vai só no cabeçalho, em
memória):

| Resposta do OpenRouter | O que o `run` faz |
| --- | --- |
| 401/403 (chave inválida, revogada, sem permissão ou com o limite esgotado) | sai com **código 3** e a resposta curta do OpenRouter, sem lançar nada |
| rede fora, timeout (8 s), 429/5xx ou resposta estranha | avisa que não testou e lança mesmo assim |
| chave válida com saldo zerado | avisa (modelos pagos vão falhar; os `:free` funcionam) e lança |

Sem o teste, o Claude Code em `-p` ficava parado e calado com uma chave recusada.
O código 3 é o mesmo de autenticação do `openia image`; nenhuma mensagem leva a
chave.

Para geração de imagem, o host chama o comando não interativo e recebe apenas
metadados seguros do arquivo final:

```text
openia image --prompt <texto> --model <empresa/modelo> \
  --output-dir <diretório-do-host> --json
```

O comando valida a capability de imagem do modelo, grava a resposta
atomicamente e não coloca chave, headers ou URL assinada no JSON devolvido.

Quando o modelo fica em branco, o host usa `--no-model`. O registro em
[`openia/interfaces/registry.py`](openia/interfaces/registry.py) continua sendo
a fonte única de como cada CLI recebe o modelo: por flag, variável de ambiente
ou comando preparatório não interativo. O menu próprio sem argumentos continua
disponível para uso manual.

Na tela **Modelos > CLIs oficiais**, a instalação do Openia vem do repositório
publicado e pede consentimento antes de executar o `pip` remoto. O Felixo usa
`python3` no Linux/macOS e `py` no Windows; após a instalação, o botão de
configuração de spawn consulta os contratos JSON acima. Se Python ou pip
faltarem, a mensagem de detecção orienta a instalação manual.

Para conferir a versão que o Felixo encontrará:

```bash
openia --version
```

---

## 🖼️ Geração não interativa de imagens

O subcomando `image` é a porta para hosts que precisam gerar uma imagem sem
abrir o menu e sem interpretar texto humano. Ele sempre escreve um único JSON
versionado em stdout; o binário fica no diretório informado:

```bash
openia image --prompt "um gato astronauta" \
  --model openai/gpt-image-1 \
  --output-dir /caminho/do/host \
  --format png --json
```

O modelo é conferido antes da geração pelo catálogo de modelos de imagem do
OpenRouter. O comando recusa modelos sem saída de imagem, parâmetros que o
modelo não declara e referências que não sejam URL HTTP(S) ou base64 de PNG,
JPEG ou WebP. Use `--reference` várias vezes para image-to-image e `--count`
para solicitar mais de um artefato.

Exemplo de resposta de sucesso:

```json
{
  "version": 1,
  "ok": true,
  "requestId": "pedido-42",
  "model": "openai/gpt-image-1",
  "outputs": [
    {"path": "/caminho/do/host/openia-image-pedido-42-1.png", "mime": "image/png", "bytes": 123456}
  ],
  "createdAt": "2026-09-14T01:00:00.000Z",
  "completedAt": "2026-09-14T01:01:00.000Z",
  "custoUsd": 0.0385
}
```

`custoUsd` é o que o OpenRouter cobrou pela operação (`usage.cost` da resposta).
O campo só aparece quando ele informa o valor: ausência não quer dizer grátis.

PNG, JPEG, WebP e SVG são os únicos MIME types aceitos na saída. Cada artefato
tem limite de 25 MiB, é validado pelo conteúdo e gravado em arquivo temporário
com `fsync` antes de ser movido atomicamente para o nome final. Uma falha ou
cancelamento remove os artefatos novos da operação. `Ctrl+C` e `--cancel-file`
cancelam sem deixar temporários; `--idempotency-key`/`--request-id` permite
repetir a mesma operação usando a mesma chave de idempotência e o mesmo nome
de saída.

Os erros também são JSON seguro, com códigos distintos para chave, modelo,
limite, rede, timeout, provider e saída inválida. O JSON nunca contém a chave,
headers, URL assinada de saída ou traceback.

### Fronteira multimodal e contrato

`openia image` representa geração de imagem; não é o caminho para análise ou
compreensão de imagens. Essa operação permanece separada das interfaces
textuais e, se for necessária no futuro, deverá ter request/response próprios.
O catálogo `/api/v1/images/models` declara as modalidades de entrada e saída e
os parâmetros suportados; um modelo sem saída `image` é recusado antes do POST.

O contrato de geração recebe prompt, modelo, referências, quantidade, formato,
resolução, proporção, qualidade, fundo, compressão, seed, provider, timeout e
retry. A resposta versionada expõe somente requestId, modelo, timestamps e
metadados do arquivo absoluto. A imagem é materializada localmente a partir do
base64 retornado pela API; URL de saída é apenas compatibilidade defensiva e
nunca entra no JSON público. A chave de idempotência reutiliza um artefato
válido existente, sem cache persistente de conteúdo ou retenção automática.

O diretório de saída pertence ao host: sucesso mantém o arquivo final, enquanto
falha/cancelamento remove somente arquivos novos e temporários. O limite padrão
é 25 MiB por artefato. O custo do envelope é o que o OpenRouter informou, nunca
uma estimativa; uso e saldo continuam sendo consultados separadamente.

### Smoke do pacote instalado

`scripts/smoke_imagem_empacotada.py` confere o contrato acima no `openia`
**instalado** (o do PATH, nunca este checkout), em qualquer sistema. Ele faz uma
geração real e um timeout forçado (`--timeout 1 --retries 0`) e verifica JSON
versionado, MIME, bytes iguais no JSON e no disco, caminho absoluto, timestamps,
assinatura do arquivo e ausência de temporários. Também varre stdout e stderr
atrás da chave, de headers, de URLs, de base64 longo e da pasta pessoal. O
relatório só tem códigos, números e booleanos:

```bash
pip install https://github.com/Felipe-Alcantara/Openia/archive/main.tar.gz
OPENROUTER_API_KEY=... python scripts/smoke_imagem_empacotada.py \
  --model openai/gpt-image-1-mini --work-dir /tmp/smoke-openia
```

A geração real gasta crédito: o OpenRouter recusa imagem com HTTP 402 antes de
gerar quando a conta não tem créditos suficientes (`account_limit`). Imagem e
vídeo exigem um saldo mínimo na conta (US$ 1,00 em 09/10/2026): com saldo
abaixo dele, o endpoint de imagens responde "Insufficient credits", que também
vira `account_limit`. Se o OpenRouter mandar o texto explícito do mínimo
("requires at least … for image or video output"), o código é
`minimum_balance`. Chave válida cujo **limite de gasto próprio** acabou (HTTP 403
"Key limit exceeded") sai com `key_limit` (saída 5), e não como chave rejeitada:
a pessoa precisa aumentar o limite da chave no OpenRouter, não trocá-la. O 401 e
os demais 403 continuam `authentication_error` (saída 3). No Linux, um contêiner
descartável (`docker run --rm -e OPENROUTER_API_KEY python:3.12-slim …`) é o
ambiente limpo.

## 🤖 Servidor MCP: imagem para agentes

`openia mcp` é um servidor MCP (stdio) para um agente (Claude Code e outros)
gerar imagem com a sua chave do OpenRouter. O componente é opcional:

```bash
pip install "openia[mcp] @ https://github.com/Felipe-Alcantara/Openia/archive/main.zip"
openia mcp
```

| Ferramenta | O que faz | Gasta? |
| --- | --- | --- |
| `listar_modelos_de_imagem` | ids dos modelos que geram imagem | não |
| `preco_do_modelo` | faixa de custo estimada de uma imagem, em US$ | não |
| `consultar_saldo` | teto da chave, o que resta dele e saldo da conta | não |
| `gerar_imagem` | gera **uma** imagem e devolve o caminho e o custo real | **sim** |

O que segura o gasto:

- **O teto é o limite da própria chave no OpenRouter**, que vale até com um
  agente em laço. Chave sem limite é recusada: crie em openrouter.ai → Keys uma
  chave só para os agentes, com limite de crédito e, se quiser, renovação diária.
- **Custo antes.** `gerar_imagem` exige o `custo_estimado_usd` que a pessoa vê ao
  aprovar. O servidor refaz a conta e recusa se a estimativa for maior do que o
  valor mostrado ou do que resta no teto. Sem conseguir ler limite ou preço, nada
  é gerado.
- **Custo depois.** `custoUsd` é o valor cobrado. Em modelo cobrado por token ou
  megapixel a estimativa é aproximada (`aproximado: true`), e o real pode passar dela.
- **Sem nova tentativa.** Num timeout sai um pedido só, e a resposta diz
  "resultado desconhecido": a imagem pode ter sido cobrada.
- **Pedir a sua confirmação é papel do agente.** Fora do Felixo AI Core, não
  libere `gerar_imagem` para rodar sem perguntar.

A imagem vai para a pasta de `OPENIA_MCP_SAIDA` (sem ela, `~/openia-imagens`), com
um recibo JSON ao lado: modelo, descrição, custo estimado e custo real. A chave vem
de `OPENROUTER_API_KEY` ou do Openia e não aparece em resposta, log nem recibo.

## 🧬 Escolha de Modelo (empresa → modelo)

Antes de iniciar qualquer interface, o openia deixa você escolher o modelo em
dois passos: primeiro a **empresa** (Anthropic, OpenAI, Google, …), depois o
**modelo** (a versão já vem no nome, ex.: `claude-opus-4.1`). A lista vem da API
do OpenRouter ao vivo, com cache local de 24h.

Os modelos de cada empresa são listados **do mais caro ao mais barato** (preço
de saída por milhão de tokens, mostrado em cada linha) — assim os modelos mais
capazes tendem a ficar no topo e os `free` no fim.

Como cada CLI aceita o modelo de um jeito, o registro declara a adaptação e o
openia aplica antes de abrir a ferramenta:

- **orchat**, **aichat**, **cline**, **opencode** e **Claude Code** recebem uma
  flag de modelo.
- **llm** recebe o namespace `openrouter/<empresa>/<modelo>` usado pelo plugin.
- **openclaw** executa `openclaw models set openrouter/<empresa>/<modelo>` antes
  da sessão principal.

Tudo isso também funciona sem menu. Quem preferir linha de comando pode usar
`run <interface> -m <empresa/modelo>` ou `--no-model`; no Felixo, a interface
gráfica monta os mesmos argumentos.

---

## 🧩 Interfaces Suportadas

**Chat:**

| Chave | Ferramenta | Para quê |
|---|---|---|
| `orchat` | [OrChat](https://github.com/oop7/OrChat) | Chat rico: streaming, tokens, resumo |
| `aichat` | [aichat](https://github.com/sigoden/aichat) | Chat/REPL leve, OpenAI-compatível |
| `llm`    | [llm](https://github.com/simonw/llm) | CLI extensível com plugins e logs |

**Agentes de código** (leem/editam arquivos e rodam comandos):

| Chave | Ferramenta | Instalação | Observação |
|---|---|---|---|
| `cline`    | [Cline](https://github.com/cline/cline) | npm | OpenRouter nativo |
| `opencode` | [opencode](https://opencode.ai) | script oficial (`curl \| bash`, pede confirmação) | OpenRouter via base_url |
| `openclaw` | [OpenClaw](https://github.com/openclaw/openclaw) | npm | 1ª vez: rodar `openclaw onboard` (o openia mostra o comando) |
| `claudecode` | [Claude Code](https://docs.claude.com/claude-code) | npm | Fala o protocolo Anthropic; otimizado p/ modelos Anthropic |

> **Claude Code — dois modos:** ao iniciar, o openia pergunta como autenticar:
>
> - **OpenRouter** — usa as variáveis da Anthropic (não o padrão OpenAI):
>   `ANTHROPIC_BASE_URL=https://openrouter.ai/api` (sem `/v1`),
>   `ANTHROPIC_AUTH_TOKEN` com a chave do OpenRouter e `ANTHROPIC_API_KEY` vazia.
>   O openia monta isso sozinho. Funciona melhor com modelos Anthropic.
> - **Assinatura** — roda o Claude Code com o login da sua conta Anthropic
>   (Pro/Max), sem OpenRouter. O openia remove as variáveis `ANTHROPIC_*` do
>   ambiente para não atrapalhar o login.
>
> Direto: `run claudecode --subscription` ou `run claudecode --provider`.
> Se você alterna entre os dois, pode precisar de `/login` ou `/logout` dentro
> do Claude Code; confirme com `/status`.

Adicionar uma nova interface é só registrar uma `AIInterface` em
[openia/interfaces/registry.py](openia/interfaces/registry.py) — o núcleo não muda.

---

## 🔑 Várias Chaves Nomeadas

Você pode cadastrar quantas chaves quiser, cada uma com um nome (ex.: `pessoal`,
`trabalho`), e escolher qual fica **ativa**. Tudo pelo menu (opção *Chaves do
OpenRouter*): adicionar, trocar a ativa, renomear e remover. A opção *Ver meu
uso/saldo* mostra quanto você já gastou e quanto resta na chave ativa.

---

## 🔐 Segurança da Chave

- As chaves **nunca** entram no código nem em arquivo versionado.
- São gravadas em `openia/keys.json` (no `.gitignore`). Um `.env` antigo de chave
  única é migrado automaticamente.
- No Linux/macOS o arquivo recebe permissão `600` (só o dono lê/escreve). No
  Windows as permissões POSIX não se aplicam, então o openia avisa — mantenha a
  pasta privada.
- Na execução, a chave ativa é repassada à CLI por variável de ambiente (não por
  argumento). Uma `OPENROUTER_API_KEY` já exportada tem prioridade.

---

## 🧾 Custo no Claude Code

O `/cost` nativo do Claude Code é impreciso via OpenRouter (usa preços da
Anthropic). Pelo menu, a opção *Statusline de custo no Claude Code* configura uma
statusline que mostra uso/saldo reais do OpenRouter na barra de status. Ela mexe
no `~/.claude/settings.json` (global), então o openia mostra exatamente o que será
gravado e pede confirmação antes, preservando o resto do arquivo.

---

## 🧠 Effort no Claude Code com modelos do OpenRouter

O Claude Code oferece a opção de mudar o *effort* (low/medium/high/max), que
controla o orçamento de raciocínio (thinking) do modelo. Usando o openia com
modelos customizados do OpenRouter, o efeito **depende do modelo**:

- **Modelos com raciocínio (reasoning)** — o effort **funciona**. O Claude Code
  envia o pedido no formato Anthropic (thinking/effort) e o OpenRouter traduz
  para o formato de cada provedor:
  - OpenAI (o-series, GPT-5) e DeepSeek: effort direto
    (max≈95%, high≈80%, medium≈50%, low≈20% do orçamento de raciocínio);
  - Gemini: vira o `thinkingLevel` do Google;
  - se o modelo só suporta alguns níveis, o OpenRouter mapeia para o mais próximo.
- **Modelos sem raciocínio** (a maioria dos modelos baratos) — o parâmetro é
  **ignorado silenciosamente**: mudar o effort não altera qualidade nem custo.

Para saber se um modelo aceita effort, veja se a página dele no OpenRouter lista
o parâmetro `reasoning`. Ressalva da própria doc do OpenRouter: o Claude Code é
otimizado para modelos Anthropic e pode não funcionar corretamente com outros
provedores — tool use e thinking blocks funcionam melhor em modelos Anthropic.

Fontes: [Reasoning Tokens (OpenRouter)](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens) ·
[Claude Code Integration (OpenRouter)](https://openrouter.ai/docs/cookbook/coding-agents/claude-code-integration)

---

## 💻 Multiplataforma

Funciona em Linux, macOS e Windows: o launcher usa `sys.executable` e só
biblioteca padrão; o `npm` vira `npm.cmd` no Windows; instaladores via script
usam `curl | sh` no Unix e PowerShell (`irm | iex`) no Windows. Quando um
pré-requisito falta (npm, curl, PowerShell), a mensagem diz o que instalar.

---

## 🧪 Testes

```bash
pip install pytest
python3 -m pytest -q
```

Cobrem gravação/validação de chave e permissão por SO, prioridade de env var,
montagem de ambiente provider/assinatura, catálogo de modelos e ordenação por
preço, registro de interfaces, comandos de instalação por SO e o gate de
consentimento de script, a navegação do menu (voltar/opção inválida) e o
relançamento de agentes em terminal novo e detecção externa por `--version`.
**121 testes passando.**

---

## 📚 Referência: Melhores CLIs de IA para o Terminal

Além do launcher, este repositório mantém uma referência das principais CLIs de
IA que rodam como agentes de código no terminal — capazes de ler, editar e criar
arquivos, executar comandos e interagir com o projeto de forma autônoma.

### 1. Claude Code — Anthropic

**Site:** https://claude.ai/code

Ferramenta oficial da Anthropic para desenvolvimento via terminal. Atua como um
agente completo com acesso ao filesystem, Git e execução de comandos.

- Modelos: Claude Opus 4, Sonnet 4.6, Haiku 4.5
- Context window de até 200k tokens
- Suporte a agentes paralelos e MCP (Model Context Protocol)
- Extensões para VS Code, Cursor e JetBrains
- **Open source:** Não

```bash
npm install -g @anthropic-ai/claude-code
claude
```

### 2. Gemini CLI — Google

**Site:** https://github.com/google-gemini/gemini-cli

CLI open source do Google com contexto de 1 milhão de tokens e integração com
Google Search.

- Modelo: Gemini 2.5 Pro/Flash
- 60 req/min e 1000 req/dia gratuitamente (conta pessoal Google)
- Integração com GitHub Actions e suporte a MCP
- **Open source:** Sim

```bash
npm install -g @google/gemini-cli
gemini
```

### 3. Aider — Open Source

**Site:** https://aider.chat

Um dos pioneiros em pair programming no terminal. Foco total em Git — faz commits
automáticos com mensagens inteligentes a cada alteração.

- Suporta Claude, GPT-4, DeepSeek, Gemini e qualquer LLM compatível com OpenAI
- Mapeia automaticamente o codebase inteiro; suporte a 50+ linguagens
- **Open source:** Sim (MIT)

```bash
pip install aider-install
aider --model claude-sonnet-4-5
```

### 4. OpenCode — Open Source

**Site:** https://opencode.ai

Terminal-first (TUI) com suporte a 75+ provedores de LLM, incluindo modelos
locais via Ollama. Sem vendor lock-in.

- Modos Plan e Build para revisar antes de modificar
- LSP, MCP e comandos customizados
- **Open source:** Sim

```bash
npm install -g opencode-ai
opencode
```

### 5. Codex CLI — OpenAI

**Site:** https://github.com/openai/codex

CLI open source da OpenAI escrito em Rust. Integrado ao ecossistema ChatGPT com
suporte a skills e MCP.

- Modelo recomendado: GPT-4o / o3
- Parallel tool calls via MCP
- **Open source:** Sim (MIT) — requer conta OpenAI (pago)

```bash
npm install -g @openai/codex
codex
```

### 6. Amazon Q Developer CLI — AWS

**Site:** https://docs.aws.amazon.com/amazonq

CLI da Amazon com foco em desenvolvedores AWS. Tem tier gratuito e integração
profunda com o ecossistema da AWS.

- Modelo: Claude 3.7 Sonnet (por baixo)
- Autocompletar de comandos shell; `q chat --resume` persiste conversas
- **Open source:** Não — **Plano gratuito:** Sim

```bash
# Instalar via AWS CLI ou pacote direto
q chat
```

### 7. Goose — Block / Linux Foundation

**Site:** https://block.github.io/goose

Agente open source de propósito geral (não só código), desenvolvido pelo Block e
agora sob a Linux Foundation. Construído em Rust.

- Suporta 25+ provedores LLM e 70+ extensões via MCP
- Desktop app + CLI + API
- **Open source:** Sim (Apache 2.0)

```bash
# via script de instalação oficial
curl -fsSL https://github.com/block/goose/releases/latest/download/install.sh | bash
goose
```

### Comparativo rápido

| Ferramenta | Open Source | Gratuito | Destaque |
|---|---|---|---|
| Claude Code | Não | Sim (com limites) | Melhor agente geral, integração completa |
| Gemini CLI | Sim | Sim (generoso) | 1M tokens, Google Search grounding |
| Aider | Sim | Sim | Git-first, commits automáticos |
| OpenCode | Sim | Sim | 75+ providers, sem lock-in |
| Codex CLI | Sim | Não | Ecossistema OpenAI |
| Amazon Q CLI | Não | Sim | Foco AWS |
| Goose | Sim | Sim | Propósito geral, 70+ extensões MCP |

### Como escolher

- **Quer o melhor agente sem se preocupar com custo?** → Claude Code
- **Quer gratuito e open source?** → Gemini CLI ou Aider
- **Quer usar múltiplos providers sem lock-in?** → OpenCode
- **Trabalha com AWS?** → Amazon Q CLI
- **Quer além de código (pesquisa, automação)?** → Goose

---

## ⚠️ Limitações

- **Instalação direto no sistema** (pip/npm global), sem venv/pipx — simples,
  mas sem isolamento; atualizar uma CLI pode afetar dependências do sistema.
- **`openclaw`** pode precisar do passo `onboard` inicial para registrar o
  provedor; o modelo é aplicado automaticamente depois que essa configuração
  local existe.
- **Preço como proxy de qualidade** é imperfeito: um modelo novo e bom pode ser
  barato e cair no fim da lista. É um critério prático, não um ranking de capacidade.

---

## 📝 Licença

Este projeto está sob a licença MIT — veja o arquivo [LICENSE](LICENSE).

## 👤 Autor

**Felipe Martin**
- GitHub: [@Felipe-Alcantara](https://github.com/Felipe-Alcantara)
- Repositório: [Openia](https://github.com/Felipe-Alcantara/Openia)

## 🤝 Contribuições

Contribuições são bem-vindas! Sinta-se à vontade para:
- Reportar bugs
- Sugerir novas interfaces (basta uma nova `AIInterface` em [registry.py](openia/interfaces/registry.py))
- Melhorar a documentação

Ideias abertas à comunidade: suporte opcional a isolamento via pipx/venv,
listar/escolher modelos direto no menu para mais CLIs, e novos agentes de código
no registro.

---

⭐ Se este projeto foi útil, considere dar uma estrela no GitHub!
