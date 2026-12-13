#!/usr/bin/env node
'use strict';
// Protótipo v0.4 (só para a bateria): com a "rota" de leitura ligada, nega leitura extensa no contexto PRINCIPAL
// (Read sem limit ≤ 120 linhas, ou cat/sed/head/tail/nl de arquivo de código pelo Bash). Subagente (agent_id) passa.
const fs = require('fs'), path = require('path'), os = require('os');
let s = '';
process.stdin.on('data', d => (s += d)).on('end', () => {
  let j = {};
  try { j = JSON.parse(s); } catch { return; }
  if (j.agent_id) return;  // leitura do subagente: liberada
  const sid = String(j.session_id || '');
  if (!/^[-a-zA-Z0-9_]{1,128}$/.test(sid)) return;
  let rota = null;
  try { rota = JSON.parse(fs.readFileSync(path.join(os.homedir(), '.orquestra', 'rota-' + sid + '.json'), 'utf8')); } catch { return; }
  if (!rota || !rota.ativo) return;
  const t = j.tool_input || {};
  let extensa = false;
  if (j.tool_name === 'Read') extensa = !(typeof t.limit === 'number' && t.limit <= 120);
  if (j.tool_name === 'Bash') extensa = /(^|[;&|]\s*)(cat|nl|less|more|head|tail|sed\s+-n)\b[^|;&]*\.(py|js|cjs|mjs|ts|md|json|sh|html)\b/.test(String(t.command || ''));
  if (!extensa) return;
  process.stdout.write(JSON.stringify({ hookSpecificOutput: { hookEventName: 'PreToolUse', permissionDecision: 'deny',
    permissionDecisionReason: 'Orquestra (roteador): nesta pergunta a leitura extensa fica com o subagente. Delegue a UM orquestra:leitor (pergunta + caminhos prováveis); depois confira as 3 a 5 afirmações mais importantes do relatório com Read (offset e limit de até 60 linhas) antes de responder.' } }));
});
