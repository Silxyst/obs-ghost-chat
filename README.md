<div align="center">

# 👻 OBS Ghost Chat

Seu chat ao vivo sobre o jogo. Sem precisar sair da gameplay.

[![Windows 10/11](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Release](https://img.shields.io/github/v/release/Silxyst/obs-ghost-chat?style=for-the-badge&label=Download&color=1f6feb)](https://github.com/Silxyst/obs-ghost-chat/releases/latest)
[![License](https://img.shields.io/badge/License-MIT-2ea44f?style=for-the-badge)](LICENSE)

**Leia, acompanhe e responda ao chat sem minimizar o jogo ou manter o OBS aberto.**

[Download](https://github.com/Silxyst/obs-ghost-chat/releases/latest) ·
[Instalação](#-instalação) ·
[Recursos](#-recursos) ·
[Como usar](#-primeiros-passos) ·
[Atalhos](#-atalhos) ·
[Contribuir](#-contribuindo)

<img src="assets/obs-ghost-chat-hero.svg" alt="Ilustração animada do OBS Ghost Chat com overlay sobre um jogo" width="100%">

<img src="assets/obs-ghost-chat-live-loop.svg" alt="Animação do mascote Ghost Chat e indicador de conexão" width="100%">

</div>

> [!IMPORTANT]
> O OBS Ghost Chat foi desenvolvido para Windows e funciona melhor com jogos em **Borderless Windowed (janela sem bordas)**. O modo Exclusive Fullscreen pode impedir que janelas externas apareçam sobre o jogo.

## 👻 O que é o OBS Ghost Chat?

O OBS Ghost Chat é um overlay de chat para Windows. Ele exibe o chat da sua transmissão em uma janela flutuante, sempre no topo, para que você acompanhe as mensagens enquanto joga.

O aplicativo usa uma janela própria com controles de clique, visibilidade e captura. Você pode posicionar e redimensionar o overlay, travá-lo para continuar jogando e alternar para um modo interativo quando precisar rolar o chat ou responder.

<div align="center">

<img src="assets/obs-ghost-chat-flow.svg" alt="Fluxo de funcionamento do OBS Ghost Chat" width="100%">

</div>

### Como funciona a exclusão de captura

Quando habilitada, a opção **Invisível na captura** solicita ao Windows a exclusão da janela usando `WDA_EXCLUDEFROMCAPTURE`. No modo bloqueado, o aplicativo também usa `WS_EX_TRANSPARENT` para permitir que os cliques atravessem o overlay.

**Importante:** a exclusão depende do Windows, do compositor e do método de captura utilizado. Ela não é uma garantia universal para todos os jogos, gravadores, placas de captura ou configurações do OBS. Faça um teste privado de gravação antes de entrar ao vivo.

<div align="center">

<img src="assets/obs-ghost-chat-obs-shield.svg" alt="Diagrama ilustrativo da diferença entre a tela do jogador e a saída da captura">

</div>

## 🎮 Galeria SVG interativa

As artes do README são exibidas como imagens estáticas pelo GitHub. Para interagir com elas, abra a [**galeria SVG interativa**](https://htmlpreview.github.io/?https://github.com/Silxyst/obs-ghost-chat/blob/main/docs/interativo.html) (ou abra `docs/interativo.html` localmente): passe o mouse para efeitos de destaque e clique (ou pressione Enter) para disparar animações. A galeria também inclui controles para reproduzir todas as animações ou limpá-las.

## ✨ Recursos

As ilustrações deste README usam SVG vetorial. Algumas incluem animações leves de movimento, brilho e fluxo; navegadores ou visualizadores que bloqueiam animações ainda exibem a arte estática.

| Recurso | O que faz |
|---|---|
| 👻 **Exclusão de captura** | Solicita ao Windows que exclua a janela de capturas compatíveis |
| 🖱️ **Click-through** | Permite que o mouse atravesse o overlay quando está bloqueado |
| 🎮 **Sempre no topo** | Mantém o chat sobre as janelas do jogo |
| 🌐 **Múltiplas plataformas** | Twitch, YouTube, Kick e URL personalizada |
| 🔐 **Login integrado** | Abre uma janela de login para autenticar e interagir com o chat |
| 📡 **Detecção do OBS** | Tenta identificar o canal Twitch salvo nos perfis locais do OBS Studio |
| 🎨 **Temas e personalização** | 20 temas com efeitos scanlines/glow e cores personalizáveis |
| 🧹 **Filtros de chat** | Oculta bots configurados, comandos, badges e horários |
| 🔔 **Alertas sonoros** | Notificações discretas para menções e novas mensagens |
| 📊 **Status do chat** | Indicador de conexão, contagem de mensagens e tempo desde a última mensagem |
| 🧪 **Teste de URL** | Auto-detecção de plataforma ao colar URL e botão para validar o chat antes de aplicar |
| ⏳ **Auto-Fade** | Esmaece mensagens antigas automaticamente |
| 🎮 **Perfis por jogo** | Salva e alterna configurações pelo menu da bandeja do sistema |
| 🔄 **Reconexão automática** | Tenta reconectar o chat com backoff, trata queda do WebEngine e mantém o CSS ativo |
| ⬆️ **Atualização manual** | Baixe a versão mais recente em [GitHub Releases](https://github.com/Silxyst/obs-ghost-chat/releases) (sistema automático desativado em v1.3.9) |
| ✨ **Animações sutis** | Fade suave nos avisos e pulso discreto no status durante reconexão |
| ⚡ **Ajustes de recursos** | Opção para reduzir o uso de GPU e limite de mensagens no DOM |
| ⌨️ **Atalhos globais** | Bloquear, ocultar e ativar o modo interativo |
| 🚀 **Inicialização automática** | Opção para iniciar junto com o Windows |
| 🔒 **Instância única** | Evita abrir várias cópias do aplicativo ao mesmo tempo |

## 🎨 Temas

<div align="center">

<img src="assets/obs-ghost-chat-themes.svg" alt="Visão geral dos temas do OBS Ghost Chat" width="100%">

</div>

| Tema | Aparência | Indicado para |
|:---|:---|:---|
| **Ghost Glass** | Vidro escuro translúcido | Visual discreto e equilibrado |
| **PureHUD** | Fundo transparente e texto destacado | Integração visual com o jogo |
| **Cyber Neon** | Fundo escuro com detalhes neon | Setups com estética gamer |
| **Minimalist Compact** | Mensagens mais próximas | Chats movimentados |
| **Streamer Frosted** | Azul-escuro com bordas suaves | Leitura confortável |
| **Retro CRT** | Linhas de monitor antigo estilo CRT | Estilo retrô/nostálgico |
| **Dark Blood** | Vermelho sangue escuro | Temas de horror/survival |
| **Ocean Deep** | Azul oceano profundo | Visual calmo e imersivo |
| **Sunset Glow** | Laranja/rosa pôr do sol | Estética quente/crepúsculo |
| **Matrix Code** | Verde matrix monoespaçado | Dev/coding streams |
| **Pastel Dream** | Cores pastel suaves | Estilo kawaii/cozy |
| **Industrial Steel** | Cinza metálico frio | Minimalista/profissional |
| **Arcade Neon** | Neon rosa/ciano estilo arcade | Estilo arcade anos 80 |
| **Forest Night** | Verde floresta escuro | Natural/relaxante |
| **Monochrome Pro** | Preto e branco puro | Máximo contraste/legibilidade |
| **Dark Mode** | Escuro neutro alternativo | Uso confortável por longas sessões |
| **High Contrast** | Alto contraste forte | Acessibilidade e leitura máxima |
| **Transparent Max** | Fundo quase totalmente transparente | Só o texto na tela |
| **Chat Bubble** | Bolhas suaves arredondadas | Visual moderno estilo chat |
| **Custom** | Totalmente personalizável | Controle total das configurações |

### Personalização Avançada

Além de escolher um tema preset, você pode ajustar:

| Opção | Descrição |
|---|---|
| **Cor do Texto** | Cor das mensagens do chat |
| **Cor do Autor** | Cor do nome do autor da mensagem |
| **Fonte** | Família de fonte (IBM Plex Sans, Inter, etc.) |
| **Padding da Mensagem** | Espaço interno ao redor das mensagens |
| **Peso do Autor** | Negrito/regular do nome do autor |
| **Opacidade do Timestamp** | Quão transparente está a data/hora |
| **Scanlines** | Linhas de monitor sobrepostas (ativo em Retro CRT e Matrix Code) |
| **Glow** | Efeito de brilho ao redor do texto (ativo em Arcade Neon) |

A prévia ao vivo permite conferir todas as mudanças antes de salvá-las.

## 🚀 Instalação

### Opção 1: Executável (recomendado)

1. Abra a página de [Releases](https://github.com/Silxyst/obs-ghost-chat/releases/latest).
2. Baixe `OBSGhostChat.exe`.
3. Execute o arquivo no Windows.

O executável distribuído nas Releases não exige uma instalação separada do Python. Na primeira execução, o Windows pode exibir um aviso de segurança para aplicativos baixados da internet.

### Opção 2: Executar pelo código-fonte

**Requisitos**

- Windows 10 ou Windows 11.
- Python 3.10 ou superior.
- Git (opcional, para clonar o repositório).

**1. Clone o projeto**

```bash
git clone https://github.com/Silxyst/obs-ghost-chat.git
cd obs-ghost-chat
```

**2. Crie e ative um ambiente virtual (recomendado)**

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
```

Se o PowerShell bloquear a ativação, você também pode usar o Prompt de Comando:

```bat
.venv\Scripts\activate.bat
```

**3. Instale as dependências**

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**4. Inicie o aplicativo**

```bash
python chat_overlay.py
```

Ou, no Windows, execute:

```bat
start_overlay.bat
```

### ⚠️ Sobre Atualização

O sistema de atualização automática foi **desativado em v1.3.9** devido a problemas de compatibilidade. Para atualizar o OBS Ghost Chat:

1. **Feche** o OBS Ghost Chat
2. **Baixe** o `OBSGhostChat.exe` mais recente em [GitHub Releases](https://github.com/Silxyst/obs-ghost-chat/releases)
3. **Substitua** o arquivo existente pela nova versão
4. **Reabra** o aplicativo

Para mais detalhes ou se quiser ajudar a reparar o sistema de update, veja `UPDATE_FIX_GUIDE.md`.

## 🕹️ Primeiros passos

1. Abra o OBS Ghost Chat.
2. Em **Configurações**, selecione Twitch, YouTube, Kick ou URL Customizada.
3. Informe o canal, ID da transmissão ou URL solicitada pela plataforma.
4. Se precisar enviar mensagens, use **Conectar Conta** para fazer login.
5. Com o overlay desbloqueado, arraste a barra superior para mover a janela.
6. Redimensione pelas alças na barra inferior (← largura, ↑↓ altura, → largura).
7. Posicione o chat onde não atrapalhe a interface do jogo.
8. Pressione **F8** para bloquear o overlay e voltar a clicar normalmente no jogo.
9. Use **F10** quando precisar interagir com o chat.

> [!TIP]
> Antes de uma transmissão, faça uma gravação de teste no mesmo jogo, modo de tela e método de captura que pretende usar ao vivo. Confira também se o chat não está cobrindo HUDs ou informações importantes.

## ⌨️ Atalhos

| Padrão | Ação |
|:---:|---|
| **F8** | Bloquear ou desbloquear o overlay |
| **F9** | Mostrar ou ocultar o chat |
| **F10** | Alternar temporariamente o modo interativo |

<div align="center">

<img src="assets/obs-ghost-chat-modes.svg" alt="Demonstração dos modos de bloqueio, ocultação e interação">

</div>

- **Bloqueado:** os cliques atravessam o overlay, permitindo continuar jogando.
- **Desbloqueado:** permite mover, redimensionar e configurar a janela.
- **Interativo:** permite usar o chat temporariamente, sem precisar deixar os controles de edição abertos.

Os atalhos podem ser alterados em **Configurações → Atalhos**. As teclas disponíveis incluem F6 a F11, Insert, Home, Page Up e Page Down. Use o botão `...` para capturar uma tecla rapidamente (com bloqueio de duplicidade).

## 🌐 Plataformas

| Plataforma | Entrada esperada |
|---|---|
| **Twitch** | Nome do canal |
| **YouTube** | ID da live, URL com `v=`, link `youtu.be` ou URL `/live/` |
| **Kick** | Nome do canal |
| **URL Customizada** | Endereço completo de uma página de chat compatível |

O carregamento, login e envio de mensagens dependem da disponibilidade e das regras de cada plataforma. Alterações nos sites podem exigir ajustes no aplicativo.

## ⚙️ Configurações e dados locais

O aplicativo salva preferências, posição, tamanho, perfis e dados da sessão do navegador localmente.

- **Executável:** os arquivos ficam em `%APPDATA%\OBSGhostChat`.
- **Código-fonte:** os arquivos ficam na pasta do projeto.

A pasta pode conter `config.json` e `profile_data`. Esta última pode armazenar dados de sessão e cookies usados no login. **Não compartilhe nem publique esses arquivos.** O repositório inclui `config.example.json` como modelo, sem necessidade de enviar suas credenciais.

## 🧰 Gerar o executável

Para gerar uma versão própria a partir do código-fonte:

```bash
pip install -r requirements.txt
pip install pyinstaller
build_exe.bat
```

Ao concluir, o build gera:

```text
dist/
├── OBSGhostChat.exe
└── OBSGhostChat.exe.sha256.txt
```

O arquivo `.sha256.txt` serve para verificar a integridade do EXE antes de distribuir.

## 🗂️ Estrutura do projeto

```text
obs-ghost-chat/
├── assets/                 # Ícone e ilustrações SVG
├── docs/                   # Documentação (segurança, notas e galeria interativa)
├── chat_overlay.py         # Janela principal, bandeja e ciclo do aplicativo
├── overlay_core.py         # APIs Win32, atalhos, configuração e OBS
├── settings_ui.py          # Configurações, temas e prévia ao vivo
├── themes.py               # Temas, CSS, filtros e Auto-Fade
├── login_helper.py         # Auxiliar de autenticação
├── config.example.json     # Exemplo de configuração
├── requirements.txt        # Dependências Python
├── start_overlay.bat       # Inicialização pelo Windows
├── build_exe.bat           # Geração do executável (+ SHA256)
├── OBSGhostChat.spec       # Spec do PyInstaller
├── version_info.txt        # Metadados do executável
└── LICENSE                 # Licença MIT
```

## 🔒 Segurança e download oficial

- **Baixe apenas do canal oficial:** [GitHub Releases](https://github.com/Silxyst/obs-ghost-chat/releases/latest).
- **Verifique integridade (SHA256):** cada release publica o hash do `OBSGhostChat.exe`.
  ```powershell
  Get-FileHash -Algorithm SHA256 .\OBSGhostChat.exe
  ```
- **Evite cópias não oficiais/reuploads:** podem conter malware ou modificações (risco de pirataria/falsificação).
- **Dados sensíveis locais:** `config.json` e `profile_data/` (cookies/sessão) ficam no PC do usuário. Não compartilhe esses arquivos.
- **URLs personalizadas:** use apenas `https://` confiável (o app bloqueia esquemas perigosos como `file:`, `javascript:` e `data:`).
- Guia completo: [`docs/SECURITY.md`](docs/SECURITY.md).

## 🛠️ Solução de problemas

<details>
<summary><strong>O overlay não aparece sobre o jogo</strong></summary>

- Use **Borderless Windowed** ou modo janela.
- Verifique se o overlay não está oculto com F9.
- Confira se o jogo ou outro aplicativo não está cobrindo janelas sempre no topo.
- Alguns jogos e modos de tela cheia exclusivos não permitem esse tipo de overlay.

</details>

<details>
<summary><strong>O chat aparece na gravação ou transmissão</strong></summary>

- Confira se **Invisível na captura** está habilitado nas configurações.
- Verifique o método de captura selecionado no OBS.
- Faça uma gravação local de teste antes de transmitir.
- A exclusão de captura depende da compatibilidade do Windows e do método utilizado; não é garantida em todos os cenários.

</details>

<details>
<summary><strong>Não consigo clicar no chat</strong></summary>

- Pressione F8 para desbloquear o overlay.
- Pressione F10 para entrar no modo interativo.
- Pressione novamente o atalho para retornar ao modo anterior.

</details>

<details>
<summary><strong>O chat de uma plataforma não carrega ou não permite responder</strong></summary>

- Confira se o canal, ID ou URL estão corretos.
- Use **Conectar Conta** quando a plataforma exigir autenticação.
- Verifique se a transmissão está ao vivo e se o chat está habilitado.
- O app tenta reconectar automaticamente em caso de falha (backoff). Você também pode usar o botão **↻** para forçar recarregar.
- Serviços externos podem alterar suas páginas e regras sem aviso.

</details>

<details>
<summary><strong>O aplicativo não inicia</strong></summary>

- Se estiver usando o código-fonte, confirme a versão do Python e instale novamente as dependências.
- Feche uma instância anterior do OBS Ghost Chat.
- Se o problema persistir, abra uma issue com a mensagem de erro e os passos para reproduzi-lo. Remova nomes de usuário, tokens, cookies e outros dados pessoais dos logs.

</details>

## 🤝 Contribuindo

Contribuições, correções e sugestões são bem-vindas.

1. Faça um fork do repositório.
2. Crie uma branch para sua alteração.
3. Faça mudanças pequenas e bem descritas.
4. Teste no Windows antes de abrir o Pull Request.
5. Explique o problema resolvido e como validar a mudança.

Para relatar um bug, inclua a versão do Windows, a versão do aplicativo, a plataforma utilizada e os passos para reproduzir o problema. Remova nomes de usuário, tokens, cookies e outros dados pessoais dos logs.

## 📄 Licença

Este projeto está licenciado sob os termos da [MIT License](LICENSE).

<div align="center">

## 👻 OBS Ghost Chat

**Seu chat. Seu jogo. Seu foco.**

[![GitHub stars](https://img.shields.io/github/stars/Silxyst/obs-ghost-chat?style=social)](https://github.com/Silxyst/obs-ghost-chat)

Se o projeto foi útil, considere deixar uma ⭐ no GitHub.

</div>
</div>
