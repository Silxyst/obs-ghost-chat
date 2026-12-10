# TODO (Amanhã) — Segurança do Projeto

## Prioridade: segurança / anti-pirataria / proteção

Anotar para próxima sessão:

- [ ] Revisar estratégia de **segurança do projeto** (código, build, distribuição).
- [ ] Definir medidas contra **pirataria** e redistribuição não autorizada do executável.
- [ ] Avaliar proteção do **EXE/release** (assinatura digital, integridade/hash, versionamento, canal oficial de download).
- [ ] Revisar exposição de dados locais/sensíveis (`config.json`, `profile_data/`, cookies/sessão).
- [ ] Revisar permissões e riscos de integração (login, WebView/cookies, URLs customizadas).
- [ ] Verificar boas práticas para **updates/releases** (notas, checksums, validação de origem).
- [ ] Mapear ameaças principais e prioridade de correção (rápido impacto vs. esforço).

## Observações
- Foco em medidas práticas e legais (sem “segurança por obscuridade” como única defesa).
- Antes de aplicar proteções fortes, validar impacto em UX, falso positivo de antivírus e manutenção do build.
