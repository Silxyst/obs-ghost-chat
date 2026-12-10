# Auto-update (OBS Ghost Chat) — Design curto

## Intenção / por quê
- O usuário pediu: "Quero que voce analisa o Projeto e veja a possibilidade de Cria um sistema de atualização automática para as pessoas atualizarem o app sem ter que ir atras de links e etc" e escolheu a opção 2 (baixar e instalar sozinho) por ser "melhor e fica mais fácil de mandar Update para o Publico". Também pediu: "faz oq for melhor e que fique parecido com os updates de apps que temos atualmente."
- Objetivo: atualizar o EXE oficial pelo próprio app, com UX moderna e segura, sem o usuário caçar links.

## Metas
- Checar automaticamente a última release oficial no GitHub.
- Avisar quando houver versão nova e permitir atualizar com 1 clique.
- Baixar, validar SHA256, instalar e reiniciar com segurança.
- Funcionar no modo EXE (frozen). No modo código-fonte, apenas avisar/abrir release.

## Não-metas / anti-metas
- Sem update silencioso sem confirmação (não interromper jogo).
- Sem canais beta/rolling, sem downgrade automático.
- Sem assinatura de código/instalador MSI (fora do escopo).
- Sem dependências novas (usar stdlib `urllib`/`hashlib`/`subprocess` + PySide6 já presente).

## Restrições
- Windows only. Distribuição atual: PyInstaller `--onefile --noconsole`.
- EXE em execução fica bloqueado no Windows => instalação exige swap via script auxiliar após o app fechar.
- Fonte da verdade de versão precisa ser única. Hoje: `version_info.txt` = 1.2.0.0 (desatualizado) e não existe `APP_VERSION` no código; release atual é v1.3.1.
- Segurança: usar apenas GitHub Releases oficial (HTTPS), validar nome do asset e SHA256 publicado; não executar conteúdo baixado além do EXE verificado.

## Abordagens consideradas
1. **Aviso + abrir link (rejeitada como principal):** simples, mas não atende "instalar sozinho".
2. **Baixar e instalar sozinho com confirmação (ESCOLHIDA):** checa sozinho, mostra aviso estilo app moderno, 1 clique "Atualizar e reiniciar", barra de progresso, SHA256, swap seguro e relaunch. Melhor UX com risco controlado.
3. **Framework updater externo (WinSparkle/Velopack) (rejeitada):** robusto, mas dependência/empacotamento demais para o porte do projeto.

## Design (como será construído)
- **Versão:** adicionar `APP_VERSION = "1.3.1"` em `overlay_core.py` (ou constante dedicada) e usar no updater/UI; manter `version_info.txt` sincronizado no fluxo de build/release.
- **Módulo `updater.py`:**
  - `get_latest_release()` via `urllib.request` para `https://api.github.com/repos/Silxyst/obs-ghost-chat/releases/latest` (User-Agent definido, timeout).
  - Parse de `tag_name`, `body` (notas curtas), assets (`OBSGhostChat.exe`, `OBSGhostChat.exe.sha256.txt`).
  - `is_newer(latest, current)` comparação semver simples.
  - `download_with_progress(url, dest, progress_cb)` + `sha256_file(path)`.
  - `install_update(downloaded_exe, target_exe)`: grava script `.cmd` em `%APPDATA%\OBSGhostChat\updates\apply_update.cmd` que aguarda o PID, move EXE atual para `.bak`, move novo para o destino, relancha, loga erro; executa detached (`subprocess.Popen`/`CREATE_NO_WINDOW`) e retorna para o app fechar.
  - Em modo não-frozen, `can_self_update() == False`.
- **UI/integração (`chat_overlay.py`):**
  - Checagem automática em background `QTimer.singleShot` (~8s após start), em thread worker (`threading`/`QThread`) para não travar UI.
  - Menu da bandeja: ação **"Verificar atualizações..."**.
  - Diálogo moderno simples (QDialog): estado "verificando" / "disponível" (versão + notas) / "baixando" (QProgressBar) / "erro" / "já atualizado". Botões: **Atualizar e reiniciar** / **Depois**.
  - Ao confirmar, baixa+valida+instala; em sucesso chama fechamento limpo do app para o script concluir swap.
- **Config:** guardar só o mínimo útil (opcional): `skipped_update_version` não necessário no v1; "Depois" apenas fecha o diálogo. (Manter simples.)
- **Build/release:** `build_exe.bat` já gera SHA256; README ganha nota curta de auto-update; release continua publicando EXE + SHA256.
- **Erros:** rede/JSON/asset ausente/hash inválido => mensagem clara, nenhum arquivo substituído.

## Decisões do usuário (registradas)
- Escolheu opção 2 (baixar e instalar sozinho).
- "faz oq for melhor e que fique parecido com os updates de apps que temos atualmente." => auto-check + aviso + 1 clique atualizar/reiniciar + progresso + SHA256 (não silencioso).

## Aprovação
- Design aprovado no chat pelo usuário ("pode fazer" / "faz oq for melhor..."). Seguir para plano/implementação.
