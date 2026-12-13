'use strict';
// Garantia: tudo que o candidato remove é linha de teste aprovado (ou linha neutra "=== RUN" do Go). Nada mais some.
const fs=require('fs'),path=require('path');
const C=require('./reduce-candidato-v0.4.cjs');
const dir=process.env.ORQ_CORPUS||'/tmp/orq-bench/corpus';
let ok=0,viol=0,itens=0;
for(const f of fs.readdirSync(dir)){
  const it=JSON.parse(fs.readFileSync(path.join(dir,f),'utf8'));
  const r=C.reduce(it.output); if(!r)continue; itens++;
  const orig=it.output.split('\n'), kept=r.text.split('\n');
  // multiconjunto das linhas mantidas
  const m=new Map(); for(const l of kept)m.set(l,(m.get(l)||0)+1);
  for(const l of orig){
    if(m.get(l)>0){m.set(l,m.get(l)-1);continue}
    const s=l.trimEnd();
    const passa=/^# Subtest: |^  ---$|^  duration_ms: |^  type: 'test'$|^  \.\.\.$| \.\.\. ok$| PASSED(?: +\[\s*\d+%\])?$|^ok \d+ - |^\s*[✔✓√] |^\s*--- PASS: |^\s*=== (?:RUN|PAUSE|CONT|NAME)\s/u.test(s)||/^test\w* \([\w.]+\)$/.test(s);
    if(passa)ok++; else {viol++; if(viol<5)console.log('VIOLAÇÃO',f,JSON.stringify(l).slice(0,160))}
  }
}
console.log(JSON.stringify({itens_compactados:itens,linhas_removidas_ok:ok,violacoes:viol}));
