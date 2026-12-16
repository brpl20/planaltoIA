// Roda DENTRO do container jur-jur-1 no h2. Só leitura. Saída: JSONL gzip no stdout.
// Espelhos de acórdãos do STJ publicados desde 2022 (campos usados na relevância).
const { DatabaseSync } = require('node:sqlite');
const zlib = require('node:zlib');
const db = new DatabaseSync('/dados/stj/stj-dados-abertos.sqlite', { readOnly: true });
const gz = zlib.createGzip(); gz.pipe(process.stdout);
const q = db.prepare(`select id, registro, classe, numero, orgao, relator, data_julgamento,
  data_publicacao, referencias, tema from espelhos where data_publicacao >= '2022-01-01'`);
for (const r of q.iterate()) gz.write(JSON.stringify(r) + '\n');
gz.end();
