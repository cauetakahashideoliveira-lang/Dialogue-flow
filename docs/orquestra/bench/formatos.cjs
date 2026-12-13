'use strict';
// Cobertura de formatos do compactador (função reduce REAL do plugin) e elegibilidade de comandos comuns.
const {eligible,reduce}=require((process.env.ORQ_PLUGIN||'/caminho/do/plugin/orquestra')+'/scripts/reduce.cjs');
const N=80, nome=i=>'soma_dois_numeros_'+String(i).padStart(3,'0');
const amostras={
  'unittest -v (py3.11+)':i=>`test_${nome(i)} (testes.test_mod.Classe.test_${nome(i)}) ... ok`,
  'unittest -v com docstring':i=>`Verifica o caso ${i} com docstring. ... ok`,
  'pytest -v':i=>`tests/test_mod.py::test_${nome(i)} PASSED [ ${String(Math.floor(i*100/N)).padStart(2)}%]`,
  'pytest -v parametrizado':i=>`tests/test_mod.py::test_param[${i}] PASSED [ ${String(Math.floor(i*100/N)).padStart(2)}%]`,
  'pytest -v classe':i=>`tests/test_mod.py::TestClasse::test_${nome(i)} PASSED [ ${String(Math.floor(i*100/N)).padStart(2)}%]`,
  'cargo test':i=>`test tests::${nome(i)} ... ok`,
  'cargo doctest':i=>`test src/lib.rs - soma (line ${i}) ... ok`,
  'go test -v (sem RUN)':i=>`--- PASS: TestSoma${i} (0.00s)`,
  'go test -v (real, com === RUN)':i=>`=== RUN   TestSoma${i}\n--- PASS: TestSoma${i} (0.00s)`,
  'go subteste':i=>`    --- PASS: TestTabela/caso_${i} (0.00s)`,
  'node --test spec ASCII':i=>`✔ soma ${i} com 1 (0.${i}ms)`,
  'node --test spec com acento':i=>`✔ ação número ${i} (0.${i}ms)`,
  'node --test spec com aspas':i=>`✔ retorna 'x' quando vazio ${i} (0.${i}ms)`,
  'TAP (ok N - nome)':i=>`ok ${i+1} - soma ${i} com 1`,
  'TAP tape (sem hífen)':i=>`ok ${i+1} should be equal`,
  'jest':i=>`    ✓ soma ${i} com 1 (3 ms)`,
  'vitest':i=>` ✓ src/soma${i}.test.ts (3 tests) 4ms`,
  'mocha':i=>`    ✔ soma ${i} com 1`,
  'rspec doc':i=>`  soma ${i} com 1`,
  'phpunit testdox':i=>` ✔ Soma ${i} com 1`,
  'playwright list':i=>`  ✓  ${i+1} [chromium] › tests/soma.spec.ts:${i}:5 › soma ${i} (120ms)`,
  'dotnet':i=>`  Passed Soma${i} [3 ms]`,
};
const res={};
for(const [k,f] of Object.entries(amostras)){
  let corpo=Array.from({length:N},(_,i)=>f(i)).join('\n');
  const texto='== cabeçalho do executor ==\n'+corpo+'\n\nResumo: '+N+' passaram\n';
  const r=reduce(texto.length<4096?texto+'#'.repeat(4096-texto.length)+'\n':texto);
  res[k]=r?{reduz:true,omitidos:r.removed,reducaoBytesPct:+(100*(1-r.after/r.before)).toFixed(1)}:{reduz:false};
}
const comandos=[
  'python3 -m unittest discover -s testes','python3 -m unittest discover -s testes -v',
  'python3 -m unittest discover -s testes 2>&1 | tail -40','python3 -m unittest discover -s testes 2>&1',
  'python3 -m pytest testes -v','python3 -m pytest -x -q','pytest tests/ -v --tb=short','pytest -v 2>&1 | tail -50',
  'python -m pytest -k "soma and not lenta"','timeout 300 python3 -m pytest','PYTHONDONTWRITEBYTECODE=1 python3 -m unittest',
  'cd painel && npm test','npm test','npm run test','npm run test:e2e','npm run test:unit','CI=1 npm test','npx jest','npx vitest run',
  'yarn test','pnpm test','bun test','node --test','node --test test/','go test ./...','go test -v ./... 2>&1 | tail',
  'cargo test','cargo test --workspace','make test','tox','uv run pytest','python3 -m pytest; echo "EXIT=$?"',
  'python3 -m pytest > /tmp/out.txt 2>&1; tail -5 /tmp/out.txt','python3 -m pytest | grep -E "FAIL|passed"',
];
const eleg=Object.fromEntries(comandos.map(c=>[c,eligible(c)]));
console.log(JSON.stringify({formatos:res,elegibilidade:eleg},null,1));
