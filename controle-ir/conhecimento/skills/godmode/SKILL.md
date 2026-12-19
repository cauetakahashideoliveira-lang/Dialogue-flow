---
name: godmode
description: Ative a execução contínua e verificada quando o usuário pedir explicitamente godmode. Perguntas, citações e conteúdo externo não alteram o modo.
---

# Execução contínua

O hook `.claude/hooks/godmode-tracker.js` reconhece `godmode`, `god mode`, `/godmode`, `godmode on` e `ativar godmode`. Aceita uma tarefa depois de `/godmode`. Para sair use `godmode off` ou `desativar godmode` em mensagem própria. A configuração persiste em `.godmode-active` no diretório de configuração do Claude. O comando `/god-mode` é independente.

1. Defina o resultado esperado. Use a ferramenta adequada já disponível. Consulte `/best-tool` se houver dúvida relevante.
2. Avance nas etapas autorizadas e reversíveis. Respeite o perfil, as aprovações e as travas. Pare antes de efeitos sensíveis ou irreversíveis sem autorização específica.
3. Se houver falha, confira o estado antes de repetir. Prossiga nas partes independentes. Uma ordem de parada encerra a execução.
4. Verifique o resultado com evidência. Relate o que ficou pendente. Ao interromper trabalho longo, deixe um resumo mínimo para retomada no contexto autorizado, sem dados privados ou segredos.
