#!/usr/bin/env node
'use strict';
// Testes do protótipo do roteador de leitura (v0.4). Rode: node testa-roteador.cjs
// Usa um HOME temporário: não toca no ~/.orquestra real.
const { spawnSync } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path'), assert = require('assert');

const HOME = fs.mkdtempSync(path.join(os.tmpdir(), 'orq-rota-'));
const env = { ...process.env, HOME, USERPROFILE: HOME };
const sid = 'sessao-de-teste-1';
const rodar = (script, payload) => {
  const r = spawnSync(process.execPath, [path.join(__dirname, script)], { input: JSON.stringify(payload), env, encoding: 'utf8' });
  assert.strictEqual(r.status, 0, script + ' saiu com ' + r.status + ': ' + r.stderr);
  return r.stdout ? JSON.parse(r.stdout) : null;
};
const rota = () => JSON.parse(fs.readFileSync(path.join(HOME, '.orquestra', 'rota-' + sid + '.json'), 'utf8')).ativo;
const negou = out => !!(out && out.hookSpecificOutput && out.hookSpecificOutput.permissionDecision === 'deny');
let n = 0;
const caso = (nome, f) => { f(); n++; console.log('ok', nome); };

const PERGUNTA = 'Explique como funciona o canal direto entre o celular e a Central: como a conexão é aberta, o que acontece ' +
  'quando ela cai e como o sistema volta ao ngrok. Não altere nenhum arquivo.';

caso('pergunta de leitura liga a rota e pede delegação', () => {
  const out = rodar('roteador.cjs', { session_id: sid, prompt: PERGUNTA });
  assert.match(out.hookSpecificOutput.additionalContext, /orquestra:leitor/);
  assert.strictEqual(rota(), true);
});
caso('Read sem limit no principal é negado', () => {
  assert.ok(negou(rodar('guarda.cjs', { session_id: sid, tool_name: 'Read', tool_input: { file_path: 'a.py' } })));
});
caso('Read com limit 60 passa', () => {
  assert.ok(!negou(rodar('guarda.cjs', { session_id: sid, tool_name: 'Read', tool_input: { file_path: 'a.py', offset: 10, limit: 60 } })));
});
caso('Read com limit 500 é negado', () => {
  assert.ok(negou(rodar('guarda.cjs', { session_id: sid, tool_name: 'Read', tool_input: { file_path: 'a.py', limit: 500 } })));
});
caso('leitura do subagente (agent_id) passa', () => {
  assert.ok(!negou(rodar('guarda.cjs', { session_id: sid, agent_id: 'x1', tool_name: 'Read', tool_input: { file_path: 'a.py' } })));
});
caso('cat de código pelo Bash é negado', () => {
  assert.ok(negou(rodar('guarda.cjs', { session_id: sid, tool_name: 'Bash', tool_input: { command: 'cat controle_ir/canal.py' } })));
});
caso('sed -n de código pelo Bash é negado', () => {
  assert.ok(negou(rodar('guarda.cjs', { session_id: sid, tool_name: 'Bash', tool_input: { command: "sed -n '1,400p' painel/src/index.js" } })));
});
caso('comando de teste passa', () => {
  assert.ok(!negou(rodar('guarda.cjs', { session_id: sid, tool_name: 'Bash', tool_input: { command: 'python3 -m unittest discover -s testes' } })));
});
caso('fim do subagente desliga a rota e libera a leitura', () => {
  rodar('desliga_rota.cjs', { session_id: sid, agent_type: 'orquestra:leitor' });
  assert.strictEqual(rota(), false);
  assert.ok(!negou(rodar('guarda.cjs', { session_id: sid, tool_name: 'Read', tool_input: { file_path: 'a.py' } })));
});
caso('pedido de mudança não liga a rota (e desliga a anterior)', () => {
  rodar('roteador.cjs', { session_id: sid, prompt: PERGUNTA });
  assert.strictEqual(rota(), true);
  const out = rodar('roteador.cjs', { session_id: sid, prompt: 'Corrija o bug do backoff em controle_ir/canal.py e rode os testes do módulo.' });
  assert.strictEqual(out, null);
  assert.strictEqual(rota(), false);
});
caso('pergunta curta não liga a rota', () => {
  assert.strictEqual(rodar('roteador.cjs', { session_id: sid, prompt: 'Explique o backoff.' }), null);
});
caso('session_id inválido é ignorado', () => {
  assert.strictEqual(rodar('guarda.cjs', { session_id: '../../etc', tool_name: 'Read', tool_input: { file_path: 'a.py' } }), null);
});
fs.rmSync(HOME, { recursive: true, force: true });
console.log(n + ' casos ok');
