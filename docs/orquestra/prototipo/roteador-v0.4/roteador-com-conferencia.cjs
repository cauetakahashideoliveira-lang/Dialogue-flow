#!/usr/bin/env node
'use strict';
// Protótipo v0.4 (só para a bateria): roteador de leitura no UserPromptSubmit.
// Pergunta de entendimento que exige ler vários arquivos → contexto extra pedindo UMA delegação ao orquestra:leitor.
let s = '';
process.stdin.on('data', d => (s += d)).on('end', () => {
  let j = {};
  try { j = JSON.parse(s); } catch { /* entrada inválida: não faz nada */ }
  const p = String(j.prompt || '');
  const semNegacao = p.replace(/n[ãa]o (altere|mude|modifique|edite)[^.]*/gi, '');
  const ler = /\b(explique|explica|como funciona|entender|entenda|descreva|mapeie|analise|arquitetura|fluxo)\b/i.test(p);
  const muda = /\b(mude|altere|corrija|conserte|implemente|adicione|crie|remova|renomeie|refatore|rode|execute|instale)\b/i.test(semNegacao);
  const sid0 = String(j.session_id || '');
  if (!(ler && !muda && p.length >= 60) && /^[-a-zA-Z0-9_]{1,128}$/.test(sid0)) {
    // pedido novo que não é de leitura: a rota anterior (se houver) deixa de valer
    const fs = require('fs'), path = require('path'), os = require('os');
    const f = path.join(os.homedir(), '.orquestra', 'rota-' + sid0 + '.json');
    try { if (fs.existsSync(f)) fs.writeFileSync(f, JSON.stringify({ ativo: false, ts: Date.now() }), { mode: 0o600 }); } catch { /* nada */ }
  }
  if (ler && !muda && p.length >= 60) {
    const sid = String(j.session_id || '');
    if (/^[-a-zA-Z0-9_]{1,128}$/.test(sid)) {
      const fs = require('fs'), path = require('path'), os = require('os');
      const dir = path.join(os.homedir(), '.orquestra');
      try { fs.mkdirSync(dir, { recursive: true, mode: 0o700 }); fs.writeFileSync(path.join(dir, 'rota-' + sid + '.json'), JSON.stringify({ ativo: true, ts: Date.now() }), { mode: 0o600 }); } catch { /* sem rota */ }
    }
    process.stdout.write(JSON.stringify({ hookSpecificOutput: { hookEventName: 'UserPromptSubmit', additionalContext:
      'Orquestra: esta pergunta exige ler vários arquivos. Delegue a leitura a UM agente orquestra:leitor (passe a pergunta e os caminhos prováveis). Quando o relatório voltar, confira você mesmo as 3 a 5 afirmações mais importantes (Read com offset e limit de até 60 linhas em cada citação) e corrija o que não bater antes de responder.' } }));
  }
});
