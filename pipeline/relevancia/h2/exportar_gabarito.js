// Roda DENTRO do container jur-jur-1 no h2. Só leitura. Saída: JSONL gzip no stdout.
// Amostra de acórdãos com espelho (referências marcadas pelo STJ) + íntegra do mesmo acórdão,
// casados por registro e data de publicação. Serve de gabarito para o extrator de texto.
const { DatabaseSync } = require('node:sqlite');
const zlib = require('node:zlib');
const N = Number(process.env.N || 2000);
const db = new DatabaseSync('/dados/stj/stj-dados-abertos.sqlite', { readOnly: true });
const gz = zlib.createGzip(); gz.pipe(process.stdout);
const esp = db.prepare(`select id, registro, classe, numero, data_publicacao, referencias from espelhos
  where data_publicacao >= '2022-01-01' and length(referencias) > 2 order by random() limit ?`);
const doc = db.prepare(`select seq, data_publicacao, ementa, texto from documentos
  where registro = ? and tipo = 'ACÓRDÃO' and tem_texto = 1 and texto is not null
  order by abs(julianday(data_publicacao) - julianday(?)) limit 1`);
let n = 0;
for (const e of esp.all(N * 2)) {
  const d = doc.get(e.registro, e.data_publicacao);
  if (!d || Math.abs(Date.parse(d.data_publicacao) - Date.parse(e.data_publicacao)) > 3 * 864e5) continue;
  gz.write(JSON.stringify({ ...e, seq: d.seq, doc_publicacao: d.data_publicacao, ementa: d.ementa, texto: d.texto }) + '\n');
  if (++n >= N) break;
}
gz.end();
