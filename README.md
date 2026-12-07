<div align="center">

# 👻 OBS Ghost Chat

### Chat ao vivo dentro do seu jogo. Invisível na transmissão.

[![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

**Twitch · YouTube · Kick · StreamElements · Streamlabs**

<p>
  <a href="#-instalação-rápida">Instalação</a> •
  <a href="#-recursos">Recursos</a> •
  <a href="#-como-usar">Como usar</a> •
  <a href="#-temas">Temas</a> •
  <a href="#-atalhos">Atalhos</a>
</p>

</div>

---

## 🎮 Chat no jogo. Zero distrações.

O **OBS Ghost Chat** transforma o chat da sua transmissão em uma interface discreta, sempre visível sobre o jogo — sem abrir outra janela, sem alternar apps e sem afetar o fluxo da gameplay.

> Continue jogando, leia mensagens e responda quando quiser. Sua audiência vê tudo; o OBS não vê o overlay.

<table>
<tr>
<td width="50%" align="center">

### 🙈 Invisível na captura

Não aparece no OBS ou em ferramentas de captura de tela.

</td>
<td width="50%" align="center">

### 🖱️ Cliques transparentes

Trave o overlay e jogue normalmente por cima dele.

</td>
</tr>
<tr>
<td width="50%" align="center">

### ⚡ Controles em tempo real

Oculte, bloqueie ou interaja usando atalhos globais.

</td>
<td width="50%" align="center">

### 🎨 Visual totalmente personalizável

Escolha temas, posições, transparência e disposição.

</td>
</tr>
</table>

---

## ✨ Recursos

- **👻 Captura fantasma** — usa `WDA_EXCLUDEFROMCAPTURE` para remover o overlay das capturas do Windows e do OBS.
- **🪟 Clique livre** — usa `WS_EX_TRANSPARENT` para impedir interferência com o jogo quando bloqueado.
- **📡 Detecção automática do OBS** — encontra seu canal Twitch conectado no perfil do OBS Studio.
- **🌐 Suporte multiplataforma** — presets para Twitch, YouTube e Kick, além de URLs personalizadas.
- **🎨 Quatro temas** — `Ghost Glass`, `PureHUD`, `Cyber Neon` e `Minimalist Compact`.
- **👁️ Prévia ao vivo** — visualize mudanças de tema e aparência antes de aplicar.
- **⌨️ Atalhos globais** — controle o overlay mesmo enquanto o jogo está em foco.
- **💾 Configuração persistente** — lembra posição, monitor, tema, tamanho e sessão de login.
- **📌 Sempre por cima** — mantém o chat visível sem roubar o foco ou atrapalhar os controles.
- **🧭 Presets de canto** — posicione rapidamente em qualquer uma das quatro extremidades da tela.
- **🔁 Instância única** — evita iniciar várias cópias do aplicativo por acidente.
- **✨ Destaques de menções** — identifica mensagens importantes e mantém o chat atualizado automaticamente.

---

## 🎨 Temas

| Tema | Estilo | Ideal para |
|:---|:---|:---|
| **Ghost Glass** | Vidro escuro translúcido e cantos arredondados | Visual moderno e discreto |
| **PureHUD** | Fundo transparente e texto com contraste reforçado | Máxima transparência |
| **Cyber Neon** | Vidro escuro com brilho suave ciano/roxo | Streams gamer e setups neon |
| **Minimalist Compact** | Espaçamento reduzido e alta densidade | Chats muito movimentados |

<details>
<summary><strong>🖼️ Visualizar modelos de interface</strong></summary>

> As capturas de tela são ideais para a página do projeto, mas ainda não foram incluídas neste repositório.
> 
> Adicione imagens em uma pasta como `assets/` e use:
>
> ```markdown
> ![Prévia do OBS Ghost Chat](assets/preview.png)
> ```

</details>

---

## 🚀 Instalação rápida

### ✅ Requisitos

- Windows 10 ou 11
- Python **3.10+**
- OBS Studio, opcional para detecção automática do canal Twitch

### 1️⃣ Clone o projeto

```bash
git clone https://github.com/Silxyst/obs-ghost-chat.git
cd obs-ghost-chat
```

### 2️⃣ Instale as dependências

```bash
pip install -r requirements.txt
```

### 3️⃣ Inicie o overlay

```bash
python chat_overlay.py
```

Ou execute:

```bash
start_overlay.bat
```

O arquivo `.bat` inicia o programa silenciosamente via `pythonw`, sem abrir uma janela do terminal.

---

## 🕹️ Como usar

1. Abra o aplicativo e escolha **Twitch**, **YouTube**, **Kick** ou uma URL personalizada.
2. Posicione e redimensione o overlay enquanto ele estiver desbloqueado.
3. Pressione **`F8`** para bloquear a janela e ativar o clique transparente.
4. Use **`F9`** para ocultar ou mostrar o overlay.
5. Pressione **`F10`** para entrar temporariamente no modo interativo.

> 💡 Para melhor compatibilidade, use o jogo em modo **Borderless Windowed**. Windows bloqueia overlays tradicionais em aplicativos executados em Exclusive Fullscreen.

---

## ⌨️ Atalhos

| Tecla | Ação |
|:---:|:---|
| **F8** | Bloquear / desbloquear o overlay |
| **F9** | Mostrar / ocultar o overlay |
| **F10** | Alternar modo interativo |

Os atalhos podem ser alterados pela interface de configurações.

- 🔒 **Modo bloqueado:** o overlay não recebe entrada do mouse e não rouba o foco.
- 🔓 **Modo desbloqueado:** mova, redimensione e ajuste a posição da janela.
- 💬 **Modo interativo:** role o chat ou envie uma resposta sem exibir os controles da janela.

---

## 🧰 Plataformas compatíveis

| Plataforma | Exemplos de URL |
|:---|:---|
| **Twitch** | `https://www.twitch.tv/<canal>/chat?popout=` |
| **YouTube** | Link padrão de live ou `youtube.com/live/...` |
| **Kick** | `https://kick.com/<canal>/chatroom` |
| **Personalizado** | StreamElements, Streamlabs ou qualquer URL de chat compatível |

---

## 🔧 Compilar para `.exe`

Transforme o projeto em um aplicativo independente para Windows:

```bash
pip install pyinstaller
build_exe.bat
```

O executável será criado pelo PyInstaller com o launcher incluído no projeto.

---

## 📁 Estrutura do projeto

```text
obs-ghost-chat/
├── chat_overlay.py       # Janela principal, tray icon, toast e loop do aplicativo
├── overlay_core.py       # APIs Win32, captura, clique transparente e detecção do OBS
├── settings_ui.py        # Interface de configurações com prévia ao vivo
├── themes.py             # Temas e injeção dinâmica de CSS
├── config.example.json   # Modelo de configuração
├── start_overlay.bat     # Inicialização silenciosa
├── build_exe.bat         # Compilação com PyInstaller
├── requirements.txt      # Dependências Python
└── LICENSE               # Licença MIT
```

---

## ⚠️ Observações importantes

- O overlay foi desenvolvido para **Windows 10/11**.
- O recurso de invisibilidade para captura depende da API do Windows `WDA_EXCLUDEFROMCAPTURE`.
- Nem todo software ou modo de captura suporta exclusão de janelas da mesma forma.
- O modo de tela cheia exclusiva do Windows pode impedir overlays externos de aparecerem sobre o jogo.
- Use o overlay apenas em aplicações e transmissões nas quais você tenha autorização para visualizar o chat.

---

## 🤝 Contribuições

Contribuições são bem-vindas! Para sugerir melhorias:

1. Faça um fork do projeto.
2. Crie uma branch para sua mudança.
3. Envie um Pull Request explicando o que foi alterado.

---

<div align="center">

### 👻 OBS Ghost Chat

**Feito para jogar sem perder o chat.**

[![Star](https://img.shields.io/github/stars/Silxyst/obs-ghost-chat?style=social)](https://github.com/Silxyst/obs-ghost-chat)

⭐ Se o projeto foi útil, considere deixar uma estrela no repositório!

</div>
