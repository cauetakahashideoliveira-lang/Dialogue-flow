'use strict';
// PROTÓTIPO (não é o plugin): compactador candidato para a v0.4, para medir no mesmo corpus.
// Mudanças em relação ao reduce.cjs 0.3.3:
//  1) formatos: pytest parametrizado, unittest com docstring (par de linhas), go -v (=== RUN/PAUSE/CONT + --- PASS,
//     inclusive subtestes indentados), TAP/spec com Unicode e aspas, jest/vitest/mocha (✓ ✔ √), doctests do cargo;
//  2) elegibilidade: aceita prefixos inofensivos (VAR=x, timeout N, cd DIR &&) e sufixo 2>&1; mais executores
//     (npx jest|vitest, yarn/pnpm/bun test, uv run pytest, tox, make test). Pipes e redirecionamentos continuam fora.
const FAIL=/\b(?:error|warning|fail(?:ed|ure)?|skip(?:ped)?|todo|panic|erro|falha|aviso|pendente|cancelado|ignorado|timeout|xfail|xpass)\b/iu;
const runners=/^(?:python(?:3(?:\.\d+)?)?\s+-m\s+(?:unittest|pytest)|pytest|uv\s+run\s+pytest|tox|node\s+--test|(?:npm|yarn|pnpm|bun)\s+(?:run\s+)?test|npx\s+(?:jest|vitest(?:\s+run)?)|go\s+test|cargo\s+test|make\s+test)(?:\s|$)/;
function normalize(cmd){
  if(typeof cmd!=='string'||/[\r\n]/.test(cmd))return null;
  let c=cmd.trim();
  c=c.replace(/^cd\s+[\w./-]+\s+&&\s+/,'');
  c=c.replace(/^(?:[A-Z_][A-Z0-9_]*=[\w./:-]*\s+)+/,'');
  c=c.replace(/^timeout\s+\d+[smh]?\s+/,'');
  c=c.replace(/\s+2>&1$/,'');
  c=c.replace(/;[ \t]*echo[ \t]+(?:"(?:EXIT|EXIT_CODE|STATUS)=\$\?"|(?:EXIT|EXIT_CODE|STATUS)=\$\?)[ \t]*$/,'');
  return c;
}
function eligible(cmd){const c=normalize(cmd);return !!c&&runners.test(c)&&!/[;&|<>$`()]/.test(c)&&!/\\$/.test(c)}
function pass(line){
  if(line.length>550)return false;
  const s=line.trimEnd();
  if(FAIL.test(s))return false;
  return /^(?:test\w* \([\w.]+\) \.\.\. ok|[\w./-]+\.py::[\w.:/-]+(?:\[[^\]\n]*\])? PASSED(?: +\[\s*\d+%\])?|ok \d+ - .+|\s*[✔✓√] .+|\s*--- PASS: \S+ \([\d.]+s\)|test \S+(?: - .+ \(line \d+\))? \.\.\. ok)$/u.test(s);
}
const neutral=s=>/^\s*=== (?:RUN|PAUSE|CONT|NAME)\s+\S+$/.test(s.trimEnd());
function reduce(output){
  if(typeof output!=='string'||output.length<4096||output.length>2000000||/[\u0000\u001b]|[^\n]\r(?!\n)/.test(output))return null;
  const lines=output.match(/[^\n]*\n|[^\n]+$/g)||[];
  let removed=0,run=[],result=[];
  function flush(){
    const passes=run.filter(r=>r.pass).length;
    if(passes>=6){
      result.push(...run[0].parts,'[Orquestra: '+(passes-2)+' testes OK omitidos neste bloco]\n',...run.at(-1).parts);
      removed+=passes-2;
    }else for(const r of run)result.push(...r.parts);
    run=[];
  }
  for(let i=0;i<lines.length;i++){
    const l=lines[i];
    // node --test (TAP): registro de 6 linhas, como na 0.3.3, mas aceitando qualquer nome sem palavra de falha
    if(l.startsWith('# Subtest: ')&&lines[i+5]&&pass(lines[i+1])&&
       lines[i+1].trimEnd().replace(/^ok \d+ - /,'')===l.trimEnd().slice(11)&&
       lines[i+2].trimEnd()==='  ---'&&/^  duration_ms: \d{1,6}(?:\.\d+)?$/.test(lines[i+3].trimEnd())&&
       lines[i+4].trimEnd()==="  type: 'test'"&&lines[i+5].trimEnd()==='  ...'){
      run.push({pass:true,parts:lines.slice(i,i+6)});i+=5;continue;
    }
    // unittest com docstring: "test_x (mod.Cls.test_x)\n<docstring> ... ok"
    if(/^test\w* \([\w.]+\)\n$/.test(l)&&lines[i+1]&&/ \.\.\. ok\n?$/.test(lines[i+1])&&!FAIL.test(lines[i+1])&&lines[i+1].length<550){
      run.push({pass:true,parts:[l,lines[i+1]]});i++;continue;
    }
    if(pass(l))run.push({pass:true,parts:[l]});
    else if(neutral(l)&&run.length)run.push({pass:false,parts:[l]});
    else if(neutral(l)&&lines[i+1]&&(pass(lines[i+1])||neutral(lines[i+1])))run.push({pass:false,parts:[l]});
    else{flush();result.push(l)}
  }
  flush();
  const text=result.join(''),before=Buffer.byteLength(output),after=Buffer.byteLength(text);
  if(!removed||after>before*0.8)return null;
  return {text,removed,before,after};
}
module.exports={eligible,reduce,normalize};
if(require.main===module){
  let raw='';process.stdin.setEncoding('utf8');process.stdin.on('data',c=>raw+=c);
  process.stdin.on('end',()=>{
    const d=JSON.parse(raw);
    const out={comandos:(d.comandos||[]).map(eligible),eventos:(d.eventos||[]).map(ev=>{
      const r=ev.tool_response||{};
      if(!eligible(ev.tool_input&&ev.tool_input.command)||r.persistedOutputPath)return {compacta:false};
      const x=reduce(r.stdout||'');
      if(!x||Buffer.byteLength(x.text)+170>x.before*0.8)return {compacta:false};
      return {compacta:true,antes:x.before,depois:Buffer.byteLength(x.text)+100,omitidos:x.removed,texto:x.text};
    })};
    process.stdout.write(JSON.stringify(out));
  });
}
