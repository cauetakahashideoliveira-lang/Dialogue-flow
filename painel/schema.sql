-- Central de Controle (D1). Valores secretos nunca ficam em claro: tokens e códigos são guardados como SHA-256.
CREATE TABLE IF NOT EXISTS config (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS credenciais (
  id TEXT PRIMARY KEY, chave TEXT NOT NULL, contador INTEGER NOT NULL DEFAULT 0, transportes TEXT,
  nome TEXT NOT NULL, criada INTEGER NOT NULL, ultimo_uso INTEGER, revogada INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS desafios (id TEXT PRIMARY KEY, desafio TEXT NOT NULL, tipo TEXT NOT NULL,
  sessao TEXT, expira INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sessoes (hash TEXT PRIMARY KEY, credencial TEXT NOT NULL, criada INTEGER NOT NULL,
  ultimo INTEGER NOT NULL, passkey_em INTEGER NOT NULL, expira INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS pareamentos (hash TEXT PRIMARY KEY, expira INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS aparelhos (id TEXT PRIMARY KEY, nome TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE,
  criado INTEGER NOT NULL, ultimo_contato INTEGER, versao TEXT, aplicado_seq INTEGER NOT NULL DEFAULT 0,
  aplicado_em INTEGER, revogado INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS estado (aparelho TEXT PRIMARY KEY, seq INTEGER NOT NULL, seq_armar INTEGER NOT NULL DEFAULT 0, armado_ate INTEGER NOT NULL,
  travado INTEGER NOT NULL, desarmado_permite TEXT NOT NULL, motivo TEXT, alterado_por TEXT, alterado_em INTEGER);
CREATE TABLE IF NOT EXISTS eventos (id INTEGER PRIMARY KEY AUTOINCREMENT, quando INTEGER NOT NULL,
  origem TEXT NOT NULL, tipo TEXT NOT NULL, dados TEXT, hash TEXT NOT NULL, hash_anterior TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tentativas (chave TEXT PRIMARY KEY, n INTEGER NOT NULL, janela INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS convites (hash TEXT PRIMARY KEY, expira INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS recebimentos (aparelho TEXT PRIMARY KEY, arquivo TEXT NOT NULL, ate INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS extras (aparelho TEXT PRIMARY KEY, so_pelo_painel INTEGER NOT NULL DEFAULT 0,
  mcp_url TEXT, mcp_url_em INTEGER);
CREATE TABLE IF NOT EXISTS chamadas (id INTEGER PRIMARY KEY AUTOINCREMENT, quando INTEGER NOT NULL,
  ferramenta TEXT NOT NULL, resumo TEXT, motivo TEXT, recursos TEXT, status TEXT, ms INTEGER);
CREATE TABLE IF NOT EXISTS observacao (aparelho TEXT PRIMARY KEY, observar_ate INTEGER NOT NULL DEFAULT 0,
  ao_vivo_ate INTEGER NOT NULL DEFAULT 0, em_uso TEXT, em_uso_em INTEGER);
CREATE TABLE IF NOT EXISTS quadros (aparelho TEXT PRIMARY KEY, jpeg TEXT NOT NULL, quando INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS ferramentas_pc (aparelho TEXT PRIMARY KEY, lista TEXT NOT NULL, quando INTEGER NOT NULL);
-- última lista boa de tools/list e último initialize do celular: usados quando ele não responde (conversa nova numa queda)
CREATE TABLE IF NOT EXISTS ferramentas_celular (aparelho TEXT PRIMARY KEY, ferramentas TEXT, inicio TEXT, em INTEGER);
-- estado REAL relatado pelo aparelho no ack ({armado, travado, trava_local, vetado}) e a hora do ack
CREATE TABLE IF NOT EXISTS efetivo (aparelho TEXT PRIMARY KEY, dados TEXT NOT NULL, quando INTEGER NOT NULL);
