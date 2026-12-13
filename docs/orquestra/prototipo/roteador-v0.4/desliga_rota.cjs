#!/usr/bin/env node
'use strict';
// Protótipo v0.4: ao terminar um subagente, desliga a rota (o principal volta a ler livremente).
const fs = require('fs'), path = require('path'), os = require('os');
let s = '';
process.stdin.on('data', d => (s += d)).on('end', () => {
  let j = {};
  try { j = JSON.parse(s); } catch { return; }
  const sid = String(j.session_id || '');
  if (!/^[-a-zA-Z0-9_]{1,128}$/.test(sid)) return;
  const f = path.join(os.homedir(), '.orquestra', 'rota-' + sid + '.json');
  try { if (fs.existsSync(f)) fs.writeFileSync(f, JSON.stringify({ ativo: false, ts: Date.now(), agente: j.agent_type || null }), { mode: 0o600 }); } catch { /* nada */ }
});
