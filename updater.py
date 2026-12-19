"""GitHub release check + download/install for OBS Ghost Chat.

DESLIGADO: Sistema de update automático foi desativado devido a problemas de compatibilidade.
Para atualizar manualmente, baixe o novo EXE diretamente do GitHub Releases:
https://github.com/Silxyst/obs-ghost-chat/releases

Instruções de atualização manual:
1. Feche o OBS Ghost Chat
2. Baixe o OBSGhostChat.exe mais recente do link acima
3. Substitua o arquivo existente pela nova versão
4. Reabra o OBS Ghost Chat
"""

import os
import sys


def can_self_update() -> bool:
    """Desativado - sistema de update automático desligado."""
    return False


def is_newer(latest: str, current: str = None) -> bool:
    """Desativado - não verifica mais versões."""
    return False


def fetch_latest_release(timeout: int = 10):
    """Desativado - não busca mais releases."""
    raise RuntimeError(
        "Sistema de update automático está desativado. "
        "Para atualizar, baixe manualmente em: "
        "https://github.com/Silxyst/obs-ghost-chat/releases"
    )


def stage_update(release, progress_cb=None) -> str:
    """Desativado - não faz mais download de atualizações."""
    raise RuntimeError(
        "Sistema de update automático está desativado. "
        "Para atualizar, baixe manualmente o EXE do GitHub."
    )


def launch_swap_and_restart(staged_exe: str) -> None:
    """Desativado - não faz mais swap automático."""
    raise RuntimeError(
        "Sistema de update automático está desativado. "
        "Feche o app e substitua manualmente o EXE."
    )