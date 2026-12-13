'use strict';
// Lê JSON {comandos:[...], eventos:[payloads PostToolUse]} no stdin e aplica as funções REAIS do plugin.
const P=(process.env.ORQ_PLUGIN||'/caminho/do/plugin/orquestra')+'/scripts/reduce.cjs';
const {eligible,transform}=require(P);
let raw='';process.stdin.setEncoding('utf8');
process.stdin.on('data',c=>raw+=c);
process.stdin.on('end',()=>{
  const d=JSON.parse(raw);
  const out={comandos:(d.comandos||[]).map(c=>eligible(c)),eventos:[]};
  for(const ev of d.eventos||[]){
    const r=transform(ev);
    const stdout=ev.tool_response&&typeof ev.tool_response.stdout==='string'?ev.tool_response.stdout:'';
    if(!r){out.eventos.push({compacta:false,antes:Buffer.byteLength(stdout)});continue}
    // Mesma regra do hook.cjs: só aplica se economizar mais de ~20% já contando o recibo (~170 bytes)
    const depois=Buffer.byteLength(r.response.stdout)+100;
    const aplica=!(Buffer.byteLength(r.response.stdout)+170>r.summary.before*0.8);
    out.eventos.push({compacta:aplica,antes:r.summary.before,depois:aplica?depois:r.summary.before,omitidos:r.summary.removed,texto:aplica?r.response.stdout:null});
  }
  process.stdout.write(JSON.stringify(out));
});
