# Sistema de Auto-Update (v1.4.0 — Ativo)

O sistema de atualização automática em `updater.py` foi reescrito e reativado na **v1.4.0**:

## O que foi corrigido
1. **Troca segura do `.exe` no PyInstaller `--onefile`:** o `apply_update.cmd` agora aguarda **ambos** os processos (`CHILD_PID` + `PARENT_PID` do bootloader) encerrarem e executa até **15 tentativas** no `move /Y` com rollback automático do `.bak` em caso de erro.
2. **Download resiliente com `requests`:** usa `requests` (SSL via `certifi` dentro do `.exe` empacotado), 3 tentativas automáticas com backoff, barra de progresso em MB/percentual e suporte a cancelamento sem travar o Qt.
3. **Validação sem quebra por SHA256 ausente:** valida tamanho exato (`Content-Length`) + cabeçalho PE (`MZ`), e só verifica `.sha256` se o asset estiver presente na release.
4. **Limpeza automática:** `cleanup_old_backup()` remove o `OBSGhostChat.exe.bak` na próxima inicialização.
5. **Trava de instância única resiliente:** falha de permissão no named pipe (`QLocalServer`) não derruba mais o app silenciosamente.

## Como publicar uma nova versão
```bash
# 1. Atualizar APP_VERSION em overlay_core.py e version_info.txt
# 2. Gerar o executável
python -m PyInstaller --noconfirm OBSGhostChat.spec
# 3. Criar release no GitHub com OBSGhostChat.exe anexado
gh release create vX.Y.Z dist/OBSGhostChat.exe --title "OBS Ghost Chat vX.Y.Z" --notes "Notas da release"
```
