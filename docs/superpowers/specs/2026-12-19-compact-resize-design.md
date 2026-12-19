# Design: redimensionamento compacto da aba (overlay)

Data: 2026-12-19

## Intenção
Permitir que o usuário reduza a janela do overlay ("aba") bem mais do que os limites atuais (200×180 nas configurações, 200×100 nas alças), sem gastar o espaço ganho com moldura, e com um jeito rápido de alternar entre tamanhos.

## Por que
O Qt aceita janelas de 120×80 — os limites são apenas da interface. Porém, com a janela destravada, a barra superior (32 px) e a inferior (20 px) continuam visíveis, restando poucos pixels de chat. Reduzir sem ocultar a moldura não traz benefício prático.

## Objetivos
- Mínimo real de 120×80 por alças e por configurações.
- Modo compacto automático que libera espaço do chat.
- Presets de tamanho e atalho global para alternar entre eles.

## Não-objetivos
- Mudar o tamanho padrão (continua 370×520).
- Reformular completely o sistema de alças ou introduzir barras flutuantes.
- Adicionar redimensionamento pelos cantos superiores.

## Abordagens consideradas
1. **Mínimos menores + modo compacto + presets (escolhida):** mudança pequena, previsível, preserva o fluxo atual de arrastar alças.
2. **Barras flutuantes:** mais espaço, porém mudança maior e risco de capturar cliques destinados ao jogo.
3. **Só presets:** alterna tamanhos rapidamente, mas não resolve o espaço gasto pelas barras.

A abordagem 1 foi escolhida pelo usuário, com o atalho alterado de F11 para **F3**.

## Desenho aprovado
- `overlay_core.py`: `HOTKEY_SIZE_ID = 4`, `HOTKEY_MAP["F3"] = 0x72`, `DEFAULT_CONFIG["hotkey_size"] = "F3"`; `HotkeyFilter` aceita um quarto callback (`on_size`) e despacha `HOTKEY_SIZE_ID`.
- `chat_overlay.py`: importa `HOTKEY_SIZE_ID`; registra/desregistra o quarto atalho; alças com mínimos `120` (largura) e `80` (altura); `_update_compact_mode()` chamado em `resizeEvent` esconde a barra superior e reduz a inferior para 14 px quando `largura < 200 ou altura < 160` (destravado), mantendo as alças visíveis; `_cycle_size()` alterna Mini (120×80), Compacto (200×140) e Normal (370×520), salvando a geometria e mostrando aviso na tela.
- `settings_ui.py`: spins de largura/altura com mínimos 120/80; linha de presets com os três tamanhos; combo de atalho `Tamanho da aba` ligado a `hotkey_size`.

## Restrições
- Config é JSON editável pelo usuário: todos os valores lidos passam pelos helpers `safe_*` / `merge_config`.
- Modos travado e interativo continuam sem barras; o modo compacto só atua quando destravado.
- Nenhuma dependência nova.

## Validação
- `python -m py_compile` nos módulos alterados.
- Teste headless: mínimos aplicados, presets aplicados, modo compacto alternando corretamente.
- Rebuild do EXE mantendo o backup da versão anterior.
