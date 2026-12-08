<div align="center">

# 👻 OBS Ghost Chat

### O chat da sua live dentro do jogo — sem aparecer na transmissão

[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Release](https://img.shields.io/github/v/release/Silxyst/obs-ghost-chat?style=for-the-badge&label=Download%20.EXE&color=1f6feb)](https://github.com/Silxyst/obs-ghost-chat/releases/latest)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/License-MIT-2EA44F?style=for-the-badge)](LICENSE)
[![Platforms](https://img.shields.io/badge/Twitch%20%7C%20YouTube%20%7C%20Kick-9146FF?style=for-the-badge)](#-plataformas)

**Leia, acompanhe e responda ao chat sem sair do jogo.**

[**Download (.EXE)**](https://github.com/Silxyst/obs-ghost-chat/releases/latest) · [**Instalação**](#-instalação-rápida) · [**Recursos**](#-recursos) · [**Como usar**](#-como-usar) · [**Temas**](#-temas) · [**Atalhos**](#-atalhos)

<img src="assets/obs-ghost-chat-hero.svg" alt="Ilustração do OBS Ghost Chat exibindo chat ao vivo sobre um jogo" width="100%">

</div>

> [!IMPORTANT]
> Desenvolvido para Windows com foco em jogos em **Borderless Windowed**. O modo Exclusive Fullscreen pode impedir que overlays externos sejam exibidos.

## 🧭 Como funciona

<div align="center">

<img src="assets/obs-ghost-chat-obs-shield.svg" alt="Comparação: seu monitor com o chat visível vs sua live no OBS 100% limpa" width="100%">

<br><br>

<img src="assets/obs-ghost-chat-flow.svg" alt="Fluxo do chat da plataforma para o OBS Ghost Chat e a transmissão limpa" width="100%">

</div>

O OBS Ghost Chat captura a interface de chat da plataforma escolhida e cria uma janela leve sobre o jogo. Quando você trava o overlay, os controles passam a ser transparentes e a própria janela é excluída da captura do Windows.

<table>
<tr>
<td width="50%">

### 🙈 Invisível na captura

Usa `WDA_EXCLUDEFROMCAPTURE` para não aparecer em OBS, capturas de tela e gravações compatíveis.

</td>
<td width="50%">

### 🖱️ Clique livre

Usa `WS_EX_TRANSPARENT` para que você continue jogando normalmente com o overlay bloqueado.

</td>
</tr>
<tr>
<td width="50%">

### 🎮 Sempre no jogo

Sempre por cima, sem alt-tab, sem abrir o OBS ou uma janela separada do navegador.

</td>
<td width="50%">

### ⚡ Controle rápido

Use atalhos globais para bloquear, ocultar ou interagir com o chat sem sair da gameplay.

</td>
</tr>
</table>

## ✨ Recursos

- **👻 Overlay invisível para captura** — integração com a API `WDA_EXCLUDEFROMCAPTURE` do Windows.
- **🖱️ Click-through (`WS_EX_TRANSPARENT`)** — cliques atravessam o overlay no modo bloqueado.
- **🌐 Múltiplas plataformas** — Twitch, YouTube, Kick e URLs personalizadas.
- **🔐 Login integrado via Edge WebView2** — conecte sua conta para responder no chat sem erro de navegador não suportado.
- **📡 Detecção automática do OBS** — lê o canal Twitch conectado no perfil do OBS Studio.
- **🎨 Cinco temas + personalização total** — cores de fundo, borda, destaque, arredondamento, espaçamento e **prévia ao vivo**.
- **🤖 Filtro anti-ruído** — oculte mensagens de bots (`Nightbot`, `StreamElements`, etc.), horários, badges e comandos (`!comando`).
- **🔔 Alertas sonoros discretos** — bip suave ao receber `@menções` ou novas mensagens.
- **⏳ Auto-Fade** — esmaece mensagens antigas automaticamente após alguns segundos.
- **🎮 Perfis rápidos por jogo** — alterne layouts direto pelo ícone da bandeja.
- **⚡ Leve para jogar** — economia de VRAM (`--disable-gpu`) e poda automática de DOM (`> 80` mensagens).
- **⌨️ Atalhos globais configuráveis** — F8, F9 e F10 por padrão, além de inicialização automática com o Windows.
- **🔁 Instância única** — evita executar várias cópias ao mesmo tempo.

## 🎨 Temas

<div align="center">

<img src="assets/obs-ghost-chat-themes.svg" alt="Showcase dos 5 temas do OBS Ghost Chat" width="100%">

</div>

| Tema | Aparência | Melhor para |
|:---:|:---|:---|
| **Ghost Glass** | Vidro escuro translúcido com cantos suaves | Um visual moderno e discreto |
| **PureHUD** | Fundo transparente e texto com sombra reforçada | Máxima integração com o jogo |
| **Cyber Neon** | Vidro escuro com detalhes ciano e roxo | Streams gamer e setups neon |
| **Minimalist Compact** | Espaçamento reduzido e conteúdo mais denso | Chats com muito movimento |
| **Streamer Frosted** | Azul-escuro elegante com borda suave | Leitura limpa em jogos claros |

A interface permite testar cada tema em tempo real antes de confirmar as alterações.

## 🚀 Instalação rápida

### Opção 1 — Executável pronto (Recomendado)

Não precisa instalar Python: baixe o **`OBSGhostChat.exe`** direto na aba [**Releases**](https://github.com/Silxyst/obs-ghost-chat/releases/latest) e abra com dois cliques.

### Opção 2 — Rodar pelo código-fonte (Python 3.10+)

### 1. Clone o repositório

```bash
git clone https://github.com/Silxyst/obs-ghost-chat.git
cd obs-ghost-chat
```

### 2. Instale as dependências

```bash
pip install -r requirements.txt
```

### 3. Execute o aplicativo

```bash
python chat_overlay.py
```

Também é possível iniciar silenciosamente no Windows:

```bat
start_overlay.bat
```

## 🕹️ Como usar

1. Inicie o aplicativo e escolha Twitch, YouTube, Kick ou uma URL personalizada.
2. Com o overlay desbloqueado, mova-o e ajuste o tamanho.
3. Use os presets dos cantos para posicioná-lo rapidamente.
4. Pressione **F8** para travar o clique transparente.
5. Use **F9** para ocultar ou mostrar o chat.
6. Pressione **F10** para entrar temporariamente no modo interativo.

> [!TIP]
> Jogue em modo **Borderless Windowed** para permitir que o overlay apareça sobre a janela do jogo.

## ⌨️ Atalhos

<div align="center">

<img src="assets/obs-ghost-chat-modes.svg" alt="Modos F8, F9 e F10 do OBS Ghost Chat" width="100%">

</div>

| Tecla | Comportamento |
|:---:|:---|
| **F8** | Bloqueia ou desbloqueia o overlay |
| **F9** | Mostra ou oculta o chat |
| **F10** | Alterna temporariamente o modo interativo |

- **🔒 Bloqueado:** mouse atravessa o overlay e não interfere com o jogo.
- **🔓 Desbloqueado:** permite mover, redimensionar e configurar a janela.
- **💬 Interativo:** permite rolar ou responder sem mostrar os controles da janela.

Os atalhos podem ser alterados pela tela de configurações.

## 🧰 Plataformas

| Plataforma | Exemplo |
|:---|:---|
| **Twitch** | `https://www.twitch.tv/<canal>/chat?popout=` |
| **YouTube** | URL da live ou de um chat compatível em `/live/` |
| **Kick** | `https://kick.com/<canal>/chatroom` |
| **Personalizado** | StreamElements, Streamlabs ou outra URL compatível |

> Os modelos de plataforma e o chat integrado dependem da disponibilidade, autenticação e estrutura de cada serviço externo.

## 🔧 Gerar um executável

```bash
pip install pyinstaller
build_exe.bat
```

O PyInstaller cria uma versão independente para Windows com base no projeto.

## 📁 Estrutura do projeto

```text
obs-ghost-chat/
├── assets/
│   ├── icon.ico                       # Ícone do aplicativo e executável
│   ├── obs-ghost-chat-hero.svg        # Ilustração principal do README
│   ├── obs-ghost-chat-obs-shield.svg  # Comparativo Monitor vs Live do OBS
│   ├── obs-ghost-chat-flow.svg        # Diagrama de funcionamento
│   ├── obs-ghost-chat-themes.svg      # Showcase visual dos 5 temas
│   └── obs-ghost-chat-modes.svg       # Cards visuais dos modos F8/F9/F10
├── chat_overlay.py              # Janela principal, OSD, bandeja e loop do app
├── overlay_core.py              # Win32, captura, hotkeys, autostart e detecção do OBS
├── settings_ui.py               # Interface em abas, perfis e prévia ao vivo
├── themes.py                    # Temas, CSS dinâmico, filtros e auto-fade
├── login_helper.py              # Janela de login via Edge WebView2
├── config.example.json          # Modelo de configuração
├── version_info.txt             # Metadados do executável Windows
├── start_overlay.bat            # Inicialização silenciosa
├── build_exe.bat                # Compilação com PyInstaller
├── requirements.txt             # Dependências Python
└── LICENSE
```

## ⚠️ Observações

- Recurso desenvolvido para Windows 10 e 11.
- Exclusão da captura depende da API `WDA_EXCLUDEFROMCAPTURE`.
- Aplicativos e capturas externas podem ter comportamentos diferentes.
- Jogos em Exclusive Fullscreen não oferecem compatibilidade garantida com overlays.
- Use o projeto apenas em plataformas e transmissões nas quais você tenha autorização.

## 🤝 Contribuir

Contribuições são bem-vindas.

1. Faça um fork do repositório.
2. Crie uma branch para sua melhoria.
3. Faça commit das alterações.
4. Abra um Pull Request com uma descrição clara.

<div align="center">

## 👻 OBS Ghost Chat

**Feito para você acompanhar o chat sem perder o foco no jogo.**

[![GitHub stars](https://img.shields.io/github/stars/Silxyst/obs-ghost-chat?style=social)](https://github.com/Silxyst/obs-ghost-chat)

⭐ Gostou do projeto? Considere deixar uma estrela.

</div>
