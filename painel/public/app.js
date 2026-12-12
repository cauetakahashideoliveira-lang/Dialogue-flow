// Central de Controle — interface. A digital (passkey) é pedida para entrar e de novo antes de aumentar poder.
const $ = id => document.getElementById(id);
const { startRegistration, startAuthentication } = window.SimpleWebAuthnBrowser;
let dados = null, leitura = 0, aceleradoAte = 0, revisao = 0;
const ehPC = a => /^pc-/.test(a.versao || '');
const ativos = () => (dados?.aparelhos || []).filter(a => !a.revogado);
const celular = () => ativos().find(a => !ehPC(a));
const selecionado = () => ativos().find(a => a.id === $('alvo').value);

function aviso(txt, tipo = '') { $('msg').textContent = txt; $('msg').className = tipo || 'suave'; }
async function api(rota, corpo = {}) {
  const r = await fetch(`/api/${rota}`, { method: 'POST', credentials: 'same-origin',
    headers: { 'content-type': 'application/json', 'x-painel': '1' }, body: JSON.stringify(corpo) });
  const j = await r.json().catch(() => ({ erro: `HTTP ${r.status}` }));
  if (!r.ok) throw Object.assign(new Error(j.erro || `HTTP ${r.status}`), { status: r.status });
  return j;
}
const hora = t => t ? new Date(t * 1000).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' }) : '—';
const ha = t => { if (!t) return 'nunca'; const s = Math.max(0, Math.round(Date.now() / 1000 - t));
  return s < 90 ? `há ${s} s` : s < 5400 ? `há ${Math.round(s / 60)} min` : `há ${Math.round(s / 3600)} h`; };
function el(tag, txt, cls) { const e = document.createElement(tag); if (txt != null) e.textContent = txt; if (cls) e.className = cls; return e; }

// O Safari (iPad/iPhone) só abre o Face ID se o pedido da passkey vier logo depois do toque. Por isso as opções
// do desafio são buscadas ANTES (ao abrir a página e depois de cada uso) e a digital vem antes da ação.
let preLogin = null, preLoginEm = 0, digitalEm = 0;
function prepararLogin() {
  api('login/opcoes').then(p => { preLogin = p; preLoginEm = Date.now(); }).catch(() => { preLogin = null; });
}
async function digital() {  // confirmação com passkey (entrar ou renovar antes de uma ação sensível)
  let p = preLogin && Date.now() - preLoginEm < 240000 ? preLogin : null;
  preLogin = null;
  try {
    if (!p) p = await api('login/opcoes');
    const resposta = await startAuthentication({ optionsJSON: p.opcoes });
    const r = await api('login/verificar', { desafio_id: p.desafio_id, resposta });
    digitalEm = Date.now();
    return r;
  } finally { prepararLogin(); }
}
async function comDigital(fn) {
  if (Date.now() - digitalEm > 100000) await digital();  // a digital primeiro, ainda dentro do toque
  try { return await fn(); } catch (e) {
    if (e.status !== 403 || !/digital/.test(e.message)) throw e;
    digitalEm = 0;  // no Chrome dá para pedir de novo aqui; no Safari, o toque seguinte resolve
    try { await digital(); } catch { throw new Error('confirme a digital de novo: toque outra vez no botão'); }
    return fn();
  }
}

function render() {
  $('entrar').classList.toggle('escondido', !!dados); $('logado').classList.toggle('escondido', !dados);
  $('btSair').classList.toggle('escondido', !dados);
  if (!dados) return;
  const cel = $('celulares'); cel.replaceChildren();
  const aparelhos = ativos(), cel0 = celular(), alvo = $('alvo'), anterior = selecionado();
  $('saude').replaceChildren(); $('revogacoes').replaceChildren();
  if (!aparelhos.length) cel.append(el('p', 'Cadastre um aparelho abaixo para começar.', 'suave'));
  if (JSON.stringify([...alvo.options].map(o => [o.value, o.text])) !== JSON.stringify(aparelhos.map(a => [a.id, a.nome]))) {
    alvo.replaceChildren(...aparelhos.map(a => new Option(a.nome, a.id)));
    alvo.value = (anterior || cel0 || aparelhos[0])?.id || '';
  }
  alvo.hidden = $('escolhaAlvo').hidden = aparelhos.length < 2;
  $('opcoesTempo').hidden = $('btDesarmar').hidden = $('btEmergencia').hidden = !aparelhos.length;
  $('btSincronizar').disabled = !aparelhos.length;
  $('permite').disabled = $('btTela').disabled = !cel0;
  if (cel0) $('permite').value = cel0.estado.desarmado_permite;
  mostrarPrazo();
  for (const a of aparelhos) {
    const e = a.estado, agora = dados.agora;
    const travado = e.travado, armado = !travado && e.armado_ate > agora;
    const st = el('div', travado ? 'TRAVADO (emergência)' : armado ? `ARMADO até ${hora(e.armado_ate)}` : 'Desarmado',
      `estado ${travado ? 'perigo-t' : armado ? 'alerta' : 'ok'}`);
    // a verdade do aparelho: o estado real que ele relata (efetivo) pode divergir do que a Central pediu
    const pc = ehPC(a), onde = pc ? 'no PC' : 'no celular', ef = a.efetivo;
    const contatoRecente = a.ultimo_contato > 0 && agora - a.ultimo_contato <= 90;
    const ap = el('div', null, 'detalhe');
    if (!contatoRecente) {
      ap.append(el('div', `Sem confirmação recente. Último contato ${ha(a.ultimo_contato)}.`, 'alerta'));
      if (!pc) ap.append(el('div', 'Abra Armar Controle IR no widget para reconectar.', 'suave'));
    } else if (ef && ef.travado && !travado) {
      st.textContent = 'Central · ' + st.textContent;
      st.className = 'suave';
      ap.append(el('div', `TRAVADO ${onde}`, 'estado perigo-t'),
        el('div', !ef.atual && armado && e.seq_armar > ef.seq ? `Solta quando ${pc ? 'o PC' : 'o celular'} buscar o estado novo.`
          : pc ? 'Arme com a digital para soltar.' : 'Arme com a digital para soltar (no próprio celular: controle-ir exec destravar)', 'suave'));
    } else if (ef && ef.atual && armado && !ef.armado) {
      st.textContent = 'Central · ' + st.textContent;
      st.className = 'suave';
      ap.append(el('div', `desarmado ${onde} (veto local): arme de novo para valer`, 'alerta'));
    } else {
      ap.append(el('div', a.aplicado ? `✓ aplicado ${onde}` : `pendente · ${pc ? 'o PC' : 'o celular'} ainda não confirmou`, a.aplicado ? 'ok' : 'alerta'));
    }
    if (!a.aplicado && st.classList.contains('estado')) {
      st.textContent = 'Central · ' + st.textContent;
      if (!travado) st.className = 'suave';
    }
    const cartao = el('article'), topo = el('div', null, 'cabeca');
    const conectado = a.canal?.conectado;
    topo.append(el('strong', a.nome), el('span', conectado ? '● Canal ativo' : contatoRecente ? '● Sem canal direto' : '● Sem contato',
      conectado ? 'ok' : 'alerta'));
    cartao.append(topo, st, ap);
    cel.append(cartao);
    const relato = a.em_uso_em > 0 && agora - a.em_uso_em <= 90 ? a.em_uso : null;
    const lista = el('ul', null, 'saude');
    function indicador(nome, valor, sim, nao) {
      const medido = typeof valor === 'boolean';
      const linha = el('li');
      linha.append(el('span', nome));
      linha.append(el('strong', medido ? (valor ? sim : nao) : 'Sem confirmação recente',
        medido ? (valor ? 'ok' : 'perigo-t') : 'suave'));
      lista.append(linha);
    }
    indicador('Sessão do painel', true, 'Autenticada');
    indicador('Serviço Controle IR', contatoRecente ? true : null, 'Respondendo');
    indicador('Canal direto', a.canal?.conectado, 'Conectado', 'Desconectado');
    if (!pc) {
      indicador('Emissor IR', relato?.emissor_ir, 'Disponível', 'Indisponível');
      indicador('Shizuku', relato?.shizuku, 'Respondendo', 'Falhou na consulta');
    }
    indicador(`Controle armado ${onde}`, contatoRecente && (ef?.atual || a.aplicado) ? Boolean(ef?.atual ? ef.armado : armado) : null,
      'Armado', travado || (ef && ef.travado) ? 'Travado' : 'Desarmado');
    $('saude').append(el('strong', a.nome), lista, el('p', `Último contato ${ha(a.ultimo_contato)} · versão ${a.versao || '?'}`, 'suave'));
    const rv = el('button', `Revogar ${a.nome}`, 'sec');
    rv.onclick = () => { if (confirm(`Remover o acesso de ${a.nome}? Será necessário parear de novo.`))
      acao(() => comDigital(() => api('revogar', { tipo: 'aparelho', id: a.id })), 'Aparelho revogado'); };
    $('revogacoes').append(rv);
  }
  // ---- agora no celular: o que está em uso (relato do celular + chamadas dos últimos 2 min)
  const eu = $('emUso'); eu.replaceChildren();
  const uso = cel0 && dados.agora - cel0.em_uso_em <= 90 ? cel0.em_uso : null, chips = [];
  if (uso) {
    for (const p of uso['câmera'] || []) chips.push([`📷 câmera: ${p}`, true]);
    for (const p of uso.microfone || []) chips.push([`🎙️ microfone: ${p}`, true]);
    for (const i of uso.itens || []) chips.push([`${{ terminal: '⌨️', capacidade: '⚙️', tela: '🖥️' }[i.tipo] || '•'} ${i.desc}${
      i.recursos && i.recursos.length ? ' (' + i.recursos.join(', ') + ')' : ''}`, true]);
  }
  const recentes = new Set();
  for (const c of dados.chamadas) if (dados.agora - c.quando < 120) (c.recursos || '').split(',').filter(Boolean).forEach(r => recentes.add(r));
  for (const r of recentes) chips.push([`usado há pouco: ${r}`, false]);
  if (!uso || uso.erro) eu.append(el('p', uso?.erro || 'Sem relato recente do celular.', 'suave'));
  else if (!chips.length) eu.append(el('p', 'Nada em uso agora.', 'ok'));
  for (const [txt, vivo] of chips) eu.append(el('span', txt, `chip${vivo ? ' vivo' : ''}`));
  $('emUsoInfo').textContent = !cel0 ? '' : !cel0.em_uso_em ? 'aguardando o primeiro relato do celular (versão 1.0.29+)'
    : `relato do celular ${ha(cel0.em_uso_em)}${uso && uso.shizuku === false ? ' · câmera/microfone: Shizuku parado' : ''}`;
  // ---- atividade do Claude
  const ch = $('chamadas'); ch.replaceChildren();
  if (!dados.chamadas.length) ch.append(el('li', 'Nenhuma chamada ainda.', 'suave'));
  for (const c of dados.chamadas) {
    const li = el('li');
    const st = /^ok(?: ·|$)/.test(c.status) ? 'ok' : 'mal';
    li.append(el('strong', c.ferramenta), el('span', ` · ${hora(c.quando)}${c.ms ? ` · ${(c.ms / 1000).toFixed(1)} s` : ''} `, 'suave'),
      el('span', c.status === 'bloqueado' ? 'barrado na Central' : c.status, `chip ${st}`));
    for (const r of (c.recursos || '').split(',').filter(Boolean)) li.append(el('span', r, 'chip'));
    if (c.resumo) li.append(el('div', c.resumo, 'det'));
    if (c.motivo) li.append(el('div', `por quê: ${c.motivo}`, 'det'));
    ch.append(li);
  }
  $('enderecoConector').textContent = dados.conector || '';
  $('celularMcp').textContent = !cel0 ? '' : cel0.canal?.conectado ? 'Canal direto conectado.'
    : cel0.estado.tem_mcp ? `Endereço de reserva recebido ${ha(cel0.estado.mcp_url_em)}. Conexão sem confirmação.`
      : 'Aguardando conexão do celular.';
  $('soPainel').checked = !!(cel0 && cel0.estado.so_pelo_painel);
  $('soPainel').disabled = !cel0;
  const ac = $('acessos'); ac.replaceChildren();
  if (!dados.acessos.length) ac.append(el('li', 'Nenhum acesso autorizado ainda.', 'suave'));
  for (const g of dados.acessos) {
    const li = el('li', `${g.cliente} → ${g.destino || '?'} · autorizado ${ha(g.criado)}`);
    const b = el('button', 'Revogar acesso', 'sec');
    b.onclick = () => acao(() => api('acesso/revogar', { id: g.id }), 'Acesso revogado');
    li.append(b); ac.append(li);
  }
  const pk = $('passkeys'); pk.replaceChildren();
  for (const p of dados.passkeys.filter(p => !p.revogada)) {
    const li = el('li', `${p.nome}${p.sua ? ' (esta sessão)' : ''} · último uso ${ha(p.ultimo_uso)}`);
    if (!p.sua) { const b = el('button', 'Revogar', 'sec'); b.onclick = () => acao(() => comDigital(() => api('revogar', { tipo: 'passkey', id: p.id })), 'Passkey revogada'); li.append(b); }
    pk.append(li);
  }
  const ev = $('eventos'); ev.replaceChildren();
  for (const e of dados.eventos) {
    let d = ''; try { const o = JSON.parse(e.dados || '{}'); d = Object.entries(o).filter(([k]) => !['quando'].includes(k)).map(([k, v]) => `${k}: ${typeof v === 'object' ? JSON.stringify(v) : v}`).join(' · '); } catch { d = e.dados; }
    ev.append(el('li', `${hora(e.quando)} · ${e.origem} · ${e.tipo}${d ? ' — ' + d.slice(0, 220) : ''}`, 'suave'));
  }
}

let proxima, instavel = false;
function programar(ms) {
  clearTimeout(proxima);
  if (dados && !document.hidden) proxima = setTimeout(carregar, ms);
}
async function carregar() {
  const id = ++leitura;
  try {
    const estado = await api('painel');
    if (id !== leitura) return;
    dados = estado;
    if (instavel) aviso('Conexão restabelecida', 'ok');
    instavel = false;
  } catch (e) {
    if (id !== leitura) return;
    if (e.status === 401) { dados = null; digitalEm = 0; }
    else {
      instavel = true;
      aviso('Sem atualização. Os dados exibidos podem estar desatualizados. Tentando novamente…', 'alerta');
      if (dados) programar(4000);
      else proxima = setTimeout(carregar, 5000);
      return;
    }
  }
  render();
  const pendente = ativos().some(a => a.aplicado_seq < a.estado.seq);
  programar(pendente && Date.now() < aceleradoAte ? 1500 : 10000);
}
async function acao(fn, ok) {
  ++leitura;
  clearTimeout(proxima);
  try {
    aviso('…');
    const r = await fn();
    if (r?.estados || r?.sincronizando) aceleradoAte = Date.now() + 6000;
    aviso(typeof ok === 'function' ? ok(r) : ok, 'ok');
  } catch (e) { aviso(e.message, 'perigo-t'); }
  await carregar();
}
const meiaNoite = () => { const d = new Date(); d.setHours(24, 0, 0, 0); return Math.floor(d / 1000); };

function mostrarPrazo() {
  const h = $('horas').valueAsNumber, valido = $('horas').validity.valid;
  $('btArmarHoras').textContent = valido ? `Armar por ${h} h` : 'Armar';
  $('infoTempo').textContent = valido ? `Até ${hora(Date.now() / 1000 + h * 3600)} no seu horário.` : 'Informe de 1 a 168 horas inteiras.';
}
$('horas').oninput = mostrarPrazo;
async function armar(prazo) {
  const ap = selecionado();
  if (!ap || $('btArmar2').disabled) return;
  const versao = ++revisao;
  const botoes = ['btArmarDia', 'btArmar2', 'btArmarHoras', 'alvo'].map($);
  botoes.forEach(b => b.disabled = true);
  try {
    await acao(() => comDigital(() => {
      if (versao !== revisao) throw new Error('Armação cancelada.');
      return api('armar', { ...prazo, aparelho: ap.id, seq_esperada: ap.estado.seq });
    }), r => `Armado na Central até ${hora(r.estados[0].armado_ate)}. Confira a confirmação de ${ap.nome}.`);
  } finally { botoes.forEach(b => b.disabled = false); }
}

$('btEntrar').onclick = () => acao(digital, 'Entrou');
$('btPrimeiro').onclick = () => acao(async () => {
  const { desafio_id, opcoes } = await api('registro/opcoes', { codigo_inicial: $('codigoInicial').value });
  const resposta = await startRegistration({ optionsJSON: opcoes });
  await api('registro/verificar', { desafio_id, resposta, nome: $('nomePasskey').value || 'primeiro aparelho' });
}, 'Passkey cadastrada');
$('btNovaPasskey').onclick = () => acao(() => comDigital(async () => {
  const nome = prompt('Nome do aparelho desta passkey (ex.: iPad):') || 'aparelho';
  const { desafio_id, opcoes } = await api('registro/opcoes', {});
  const resposta = await startRegistration({ optionsJSON: opcoes });
  await api('registro/verificar', { desafio_id, resposta, nome });
}), 'Passkey cadastrada');
$('btConvite').onclick = () => acao(() => comDigital(async () => {
  const { convite, expira_em_min } = await api('convite');
  const link = `${location.origin}/#convite=${convite}`;
  $('convite').replaceChildren(el('span', `Abra no outro aparelho em até ${expira_em_min} min (uso único): `), el('code', link));
}), 'Convite criado');
const conviteNaUrl = new URLSearchParams(location.hash.slice(1)).get('convite');
let preConvite = null;
const prepararConvite = () => api('registro/opcoes', { convite: conviteNaUrl })
  .then(p => { preConvite = p; }).catch(e => aviso(e.message, 'perigo-t'));
if (conviteNaUrl) { $('aceitarConvite').classList.remove('escondido'); prepararConvite(); }
$('btAceitar').onclick = () => acao(async () => {
  const p = preConvite || await api('registro/opcoes', { convite: conviteNaUrl });
  preConvite = null;
  try {
    const resposta = await startRegistration({ optionsJSON: p.opcoes });
    await api('registro/verificar', { desafio_id: p.desafio_id, resposta, nome: $('nomeConvite').value || 'iPad' });
  } catch (e) { prepararConvite(); throw e; }  // o convite continua valendo: é só tocar de novo
  history.replaceState(null, '', '/'); $('aceitarConvite').classList.add('escondido');
}, 'Digital deste aparelho cadastrada');
$('btArmarDia').onclick = () => armar({ ate: meiaNoite() });
$('btArmar2').onclick = () => armar({ horas: 2 });
$('btArmarHoras').onclick = () => { if ($('horas').reportValidity()) armar({ horas: $('horas').valueAsNumber }); };
$('btDesarmar').onclick = () => {
  const ap = selecionado();
  if (!ap) return;
  ++revisao;
  acao(() => api('desarmar', { aparelho: ap.id }), `Acesso de ${ap.nome} reduzido na Central.`);
};
$('btEmergencia').onclick = () => {
  if (!confirm('Travar todos os aparelhos agora? Para liberar cada um, arme de novo com a digital.')) return;
  ++revisao;
  acao(() => api('emergencia'), 'Emergência ativada na Central. Confira a confirmação dos aparelhos.');
};
$('btSincronizar').onclick = () => acao(() => api('sincronizar'), 'Sincronização solicitada. A permissão continua igual.');
$('soPainel').onchange = e => {
  const aparelho = celular().id, valor = Number(e.target.checked);
  const mudar = () => api('so_pelo_painel', { aparelho, valor });
  acao(() => valor ? mudar() : comDigital(mudar), valor ? 'Somente pela Central' : 'Conector direto permitido');
};
$('permite').onchange = e => {
  const aparelho = celular().id, valor = e.target.value;
  const mudar = () => api('desarmado_permite', { aparelho, valor });
  acao(() => valor === 'ir' ? comDigital(mudar) : mudar(), 'Permissão atualizada');
};
$('btParear').onclick = () => acao(() => comDigital(async () => {
  const { codigo, expira_em_min } = await api('celular/codigo');
  $('pareamento').replaceChildren(el('span', `No Termux do celular, em até ${expira_em_min} min: `), el('code', `controle-ir painel parear ${location.origin} ${codigo}`));
}), 'Código criado');
$('btIntegridade').onclick = () => acao(async () => { const r = await api('integridade'); if (!r.ok) throw new Error(`histórico alterado no evento ${r.quebra_em}`); aviso(`Histórico íntegro (${r.eventos} eventos)`, 'ok'); }, 'Histórico íntegro');
$('btSair').onclick = () => acao(async () => {
  ++revisao;
  if (aoVivo) await pararTela();
  await api('sair');
}, 'Saiu');
// ---- tela ao vivo: o celular manda um quadro a cada ~2 s enquanto esta página pedir (começa em até 30 s)
let aoVivo = null, renovar = null;
async function pararTela() {
  clearInterval(aoVivo); clearInterval(renovar); aoVivo = renovar = null;
  $('telaCaixa').classList.add('escondido'); $('telaImg').removeAttribute('src');
  $('btTela').textContent = 'Ver a tela do celular ao vivo';
  await api('tela/ao_vivo', { ligar: false }).catch(() => {});
}
$('btTela').onclick = async () => {
  if (aoVivo) return pararTela();
  try { await api('tela/ao_vivo', { ligar: true, inicio: true }); } catch (e) { return aviso(e.message, 'perigo-t'); }
  $('telaCaixa').classList.remove('escondido'); $('btTela').textContent = 'Parar de ver a tela';
  $('telaInfo').textContent = 'pedindo ao celular… (começa em até 30 s)';
  renovar = setInterval(() => api('tela/ao_vivo', { ligar: true }).catch(() => {}), 60000);
  aoVivo = setInterval(async () => {
    try {
      const q = await api('tela/quadro');
      if (q.jpeg) { $('telaImg').src = `data:image/jpeg;base64,${q.jpeg}`; $('telaInfo').textContent = `quadro de ${ha(q.quando)}`; }
    } catch { /* tenta de novo no próximo */ }
  }, 2000);
};
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { clearTimeout(proxima); if (aoVivo) pararTela(); }
  else if (dados) carregar();
});
$('uso').ontoggle = () => { if (!$('uso').open && aoVivo) pararTela(); };

prepararLogin();
carregar();
