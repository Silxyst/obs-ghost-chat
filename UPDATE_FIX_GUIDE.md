# Guia de Reparo do Sistema de Update

## Problemas Atuais
- **v1.3.7**: O app não consegue fazer update automático
- **Possível causa**: SHA256 asset ausente ou difícil de processar
- **Resultado**: Usuários precisam atualizar manualmente

## Estado Atual (v1.3.8)
- Código foi reescrito para buscar **APENAS o EXE** (sem SHA256)
- Release v1.3.8 no GitHub: `OBSGhostChat.exe`
- **SISTEMA DE UPDATE AUTOMÁTICO DESATIVADO**

## Instruções para Outra IA

### Se precisar reparar o sistema de update automático:

1. **Verifique o updater.py**
   ```python
   # Linha 78-79: Verifica se EXE está sendo buscado
   if not version or not exe_url:
       raise RuntimeError("Release incompleta: não encontrei o arquivo EXE...")
   
   # Linha 143-148: Validação do EXE baixado
   if not _is_valid_windows_exe(exe_path):
       raise RuntimeError("Download inválido: o arquivo EXE não passou na validação.")
   ```

2. **Build do EXE**
   ```bash
   python -m PyInstaller --noconfirm OBSGhostChat.spec
   ```

3. **Upload para GitHub**
   ```bash
   gh release upload "v1.3.8" dist/OBSGhostChat.exe --clobber
   ```

### Se precisar reativar o sistema de update:
1. Verifique se `APP_VERSION` em `overlay_core.py` está correto
2. Verifique se `version_info.txt` está sincronizado
3. Recrie o EXE com PyInstaller

### Build Manual
```bash
# 1. Atualizar versão em overlay_core.py
# 2. Atualizar version_info.txt
# 3. Build
python -m PyInstaller --noconfirm OBSGhostChat.spec
# 4. Tag no GitHub
git tag -a "v1.3.8" -m "mensagem"
git push origin "v1.3.8"
# 5. Upload
gh release upload "v1.3.8" dist/OBSGhostChat.exe --clobber
```

## Arquivos Chave

| Arquivo | Função |
|---------|--------|
| `updater.py` | Sistema de update automático (DESATIVADO) |
| `overlay_core.py` | Contém `APP_VERSION` |
| `version_info.txt` | Informações de versão do executável |
| `themes.py` | Definições de temas visuais |
| `OBSGhostChat.spec` | Configuração do PyInstaller |

## Próxiros Passos (opcional)
Se quiser tentar um sistema de update mais robusto:
- Considerar usar `requests` + `hashlib` em vez de `urllib`
- Implementar verificação de assinatura digital (não apenas hash)
- Adicionar retry automático em falhas de download