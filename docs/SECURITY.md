# Segurança e Anti-Pirataria (prático)

Este documento define medidas simples (sem complexidade desnecessária) para proteger usuários e reduzir pirataria/redistribuição não autorizada.

## A) Distribuição e integridade (anti-falsificação)

### Canal oficial
- Distribua o EXE **somente** no canal oficial: https://github.com/Silxyst/obs-ghost-chat/releases/latest
- Não baixe/recomende “reuploads” (MediaFire, Discord aleatório, sites espelho).

### Hash SHA256 (obrigatório em release)
Após gerar o build:
- `build_exe.bat` gera `dist\OBSGhostChat.exe.sha256.txt`.
- Publique o hash SHA256 nas notas da release.

Verificação (PowerShell):
```powershell
Get-FileHash -Algorithm SHA256 .\OBSGhostChat.exe
```
O valor deve bater com o publicado na release oficial.

### Assinatura digital (recomendado quando houver certificado)
- Assinar o `OBSGhostChat.exe` com Authenticode (certificado de code signing).
- Benefícios: maior confiança, menos alerta SmartScreen/AV, prova de origem.
- Sem certificado: manter SHA256 + canal oficial como mínimo.

### Anti-pirataria simples (realista)
- Medida simples e legítima: **marca oficial + hash + canal único + atualização pelo release oficial**.
- Isso não impede cópia 100% (nenhuma solução simples impede), mas reduz muito golpe/trojanização e cópia falsa.
- Evitar DRM/obfuscação pesada: aumenta falso positivo de antivírus e suporte.

## B) Hardening do app e dados locais

### Dados sensíveis locais
- `config.json`: configurações do usuário (pode conter nomes/canais/URLs).
- `profile_data/`: sessão/cookies do WebEngine (sensível; equivale a sessão logada).
- Não compartilhar essas pastas/arquivos. Ao pedir suporte, remover dados pessoais/cookies.

### URLs customizadas
- O app deve aceitar apenas `http://` e `https://`.
- Bloquear esquemas perigosos: `file:`, `javascript:`, `data:`, `vbscript:`.
- Preferir sempre `https://`.

### Login/WebView
- Abrir login apenas em URLs http(s) válidas.
- Cookies de login são temporários para importação e devem ser removidos após uso.
- Não registrar cookies/tokens em logs.

### Build/ambiente
- Gerar EXE limpo em máquina confiável.
- Não incluir `config.json`/`profile_data` no build/release.
- Antes de publicar: testar EXE, confirmar hash, confirmar versão.

## Checklist de release segura
- [ ] Build gerado do código da tag/commit correto
- [ ] `OBSGhostChat.exe` testado
- [ ] SHA256 gerado e publicado
- [ ] Release notes incluem hash + canal oficial
- [ ] (Se disponível) EXE assinado
- [ ] Sem arquivos sensíveis (`config.json`, `profile_data`, cookies) no pacote

## Observação importante (licença x venda)
O repositório atualmente contém licença MIT (`LICENSE`). Se o app é vendido comercialmente com restrição de redistribuição, revisar a estratégia de licença/publicação (isso é decisão legal/do autor) para evitar conflito entre “venda” e permissão MIT.
