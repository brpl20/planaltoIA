-- Relevância das normas e dispositivos pela citação nos tribunais.
-- Chave canônica: URN do LexML (a mesma do normas.leg.br) + id do dispositivo (art121_par2_inc4).

CREATE TABLE IF NOT EXISTS norma (
  id INTEGER PRIMARY KEY,
  chave_stj TEXT UNIQUE,          -- 'FED LEI 13105 2015' (vocabulário do espelho do STJ)
  esfera TEXT, tipo_stj TEXT, numero TEXT, ano TEXT, uf TEXT,
  sigla TEXT, nome TEXT,
  urn TEXT,                       -- urn:lex:br:federal:lei:2015-03-16;13105 (NULL se não resolvida)
  data_assinatura TEXT,
  resolucao TEXT                  -- senado | fixa | ambigua | nao_encontrada | fora_escopo
);
CREATE INDEX IF NOT EXISTS ix_norma_urn ON norma(urn);

CREATE TABLE IF NOT EXISTS documento (
  id INTEGER PRIMARY KEY,
  fonte TEXT NOT NULL,            -- stj_espelho | stj_integra | djen | falcao ...
  chave_fonte TEXT NOT NULL,      -- id do documento na fonte
  tribunal TEXT, tipo_decisao TEXT,   -- acordao | sentenca | monocratica
  processo TEXT,                  -- registro (STJ) ou CNJ: base para contar processos
  classe TEXT, orgao TEXT, data_julgamento TEXT, data_publicacao TEXT,
  UNIQUE (fonte, chave_fonte)
);
CREATE INDEX IF NOT EXISTS ix_doc_processo ON documento(processo);

CREATE TABLE IF NOT EXISTS citacao (
  documento_id INTEGER NOT NULL REFERENCES documento(id),
  norma_id INTEGER NOT NULL REFERENCES norma(id),
  dispositivo TEXT NOT NULL,      -- '' = norma citada sem dispositivo
  artigo TEXT NOT NULL,           -- primeiro segmento (art121), para somar no nível do artigo
  metodo TEXT NOT NULL,           -- estruturado | texto
  PRIMARY KEY (documento_id, norma_id, dispositivo, metodo)
);
CREATE INDEX IF NOT EXISTS ix_cit_norma ON citacao(norma_id, artigo);

-- Contagens por processo distinto: embargos e agravos do mesmo processo contam uma vez.
CREATE VIEW IF NOT EXISTS relevancia_norma AS
SELECT n.id norma_id, n.chave_stj, n.sigla, n.nome, n.urn,
       count(DISTINCT d.processo) processos, count(DISTINCT d.id) documentos,
       min(d.data_publicacao) primeira, max(d.data_publicacao) ultima
FROM citacao c JOIN norma n ON n.id = c.norma_id JOIN documento d ON d.id = c.documento_id
GROUP BY n.id;

CREATE VIEW IF NOT EXISTS relevancia_artigo AS
SELECT n.id norma_id, n.sigla, n.urn, c.artigo,
       count(DISTINCT d.processo) processos, count(DISTINCT d.id) documentos
FROM citacao c JOIN norma n ON n.id = c.norma_id JOIN documento d ON d.id = c.documento_id
WHERE c.artigo <> ''
GROUP BY n.id, c.artigo;

CREATE VIEW IF NOT EXISTS relevancia_dispositivo AS
SELECT n.id norma_id, n.sigla, n.urn, c.dispositivo,
       count(DISTINCT d.processo) processos, count(DISTINCT d.id) documentos
FROM citacao c JOIN norma n ON n.id = c.norma_id JOIN documento d ON d.id = c.documento_id
WHERE c.dispositivo <> ''
GROUP BY n.id, c.dispositivo;
