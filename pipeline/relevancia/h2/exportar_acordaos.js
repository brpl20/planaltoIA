// Roda DENTRO do container jur-jur-1 no h2. Só leitura. Saída: JSONL gzip no stdout.
// Íntegras de ACÓRDÃOS (monocráticas ficam de fora) publicadas entre DE e ATE (AAAA-MM-DD).
const { DatabaseSync } = require('node:sqlite');
const zlib = require('node:zlib');
const DE = process.env.DE || '2022-01-01', ATE = process.env.ATE || '2099-12-31';
const db = new DatabaseSync('/dados/stj/stj-dados-abertos.sqlite', { readOnly: true });
const gz = zlib.createGzip(); gz.pipe(process.stdout);
const q = db.prepare(`select seq, registro, classe, orgao, data_publicacao, ementa, texto from documentos
  where data_publicacao >= ? and data_publicacao < ? and tipo = 'ACÓRDÃO' and tem_texto = 1`);
(async () => {
  for (const r of q.iterate(DE, ATE)) {
    if (!gz.write(JSON.stringify(r) + '\n')) await new Promise(ok => gz.once('drain', ok));
  }
  gz.end();
})();
