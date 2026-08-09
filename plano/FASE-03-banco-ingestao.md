# Fase 03 — Banco e Ingestão

**Dias:** D21–D25
**Objetivo:** rodar o parser nos 68k documentos e materializar tudo em PostgreSQL.

---

## Papel do banco

O PostgreSQL é a **fonte canônica**, mas **não fica no caminho crítico de leitura**. Tudo que é previsível vira artefato estático na [Fase 05](FASE-05-entrega-estatica.md).

Isso é deliberado: legislação muda semanalmente, então pré-computar é praticamente de graça e elimina o banco do serving. O banco existe para o pipeline, para consultas ad-hoc e para regenerar artefatos.

---

## Esquema

```sql
CREATE TABLE lei (
  id             TEXT PRIMARY KEY,        -- "lei-8245-1991"
  tipo           TEXT NOT NULL,           -- lei_ordinaria | decreto | mp | ...
  numero         TEXT,
  ano            INT,
  data           DATE,
  ementa         TEXT,
  situacao       TEXT,                    -- vigente | revogada | sem_eficacia
  nivel_triagem  CHAR(1) NOT NULL,        -- A | B | C | D  (Fase 00)
  url_origem     TEXT,
  url_site       TEXT,
  arquivo_origem TEXT,
  apelidos       TEXT[],                  -- preenchido na Fase 04
  areas          TEXT[],                  -- preenchido na Fase 06
  criado_em      TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE artigo (
  id       BIGSERIAL PRIMARY KEY,
  lei_id   TEXT NOT NULL REFERENCES lei(id),
  numero   TEXT NOT NULL,                 -- "3", "5-A", "927"
  ordem    INT NOT NULL,
  UNIQUE (lei_id, numero)
);

CREATE TABLE artigo_versao (
  id                BIGSERIAL PRIMARY KEY,
  artigo_id         BIGINT NOT NULL REFERENCES artigo(id),
  texto             TEXT NOT NULL,
  vigente           BOOLEAN NOT NULL,
  data_inicio       DATE,
  data_fim          DATE,
  lei_alteradora_id TEXT REFERENCES lei(id),
  tipo_alteracao    TEXT                  -- redacao | revogacao | inclusao | original
);

CREATE TABLE dispositivo (
  id               BIGSERIAL PRIMARY KEY,
  artigo_versao_id BIGINT NOT NULL REFERENCES artigo_versao(id),
  tipo             TEXT NOT NULL,         -- paragrafo | inciso | alinea | item
  rotulo           TEXT,                  -- "§ 1º", "I", "a"
  texto            TEXT NOT NULL,
  ordem            INT NOT NULL,
  pai_id           BIGINT REFERENCES dispositivo(id)
);
```

### Tabela de referências — genérica desde já

```sql
CREATE TABLE referencia (
  id           BIGSERIAL PRIMARY KEY,
  origem_tipo  TEXT NOT NULL,   -- lei | artigo | sumula | acordao
  origem_id    TEXT NOT NULL,
  destino_tipo TEXT NOT NULL,
  destino_id   TEXT NOT NULL,
  relacao      TEXT NOT NULL,   -- altera | revoga | regulamenta | cita | correlato
  mecanismo    TEXT NOT NULL,   -- tipada | citacao | semantica | curada
  confianca    REAL NOT NULL,
  texto_origem TEXT,            -- trecho literal que gerou a referência
  validado_por TEXT             -- NULL | 'humano'
);
```

`origem_tipo` e `destino_tipo` são texto livre, não enum, **de propósito**: quando súmulas e acórdãos entrarem (ver [FONTES-EXTERNAS.md](FONTES-EXTERNAS.md)), eles conectam sem migração de esquema. Custa nada agora.

`mecanismo` e `confianca` existem porque os três mecanismos de ligação têm confiabilidades muito diferentes, e a interface precisa distinguir referência oficial de sugestão de IA. Detalhes na [Fase 04](FASE-04-grafo-referencias.md).

---

## Tarefas

- [ ] **D21** — `deploy/setup-db.sh`: PostgreSQL 16 + pgvector. Rodar local primeiro, VPS na [Fase 07](FASE-07-deploy.md)
- [ ] **D21** — `pipeline/models.py` (SQLAlchemy) e `pipeline/db.py`
- [ ] **D22** — `pipeline/ingest.py`: percorre `downloads/`, aplica triagem, parseia, insere. Idempotente, retomável, com barra de progresso
- [ ] **D22** — Documentos nível D são registrados como pulados, não inseridos
- [ ] **D23** — Rodada completa. Estimativa: 3–6 h de processamento
- [ ] **D24** — Índices, `VACUUM ANALYZE`, e o conjunto de consultas de sanidade abaixo
- [ ] **D25** — Relatório de ingestão e fila de exceções

### Consultas de sanidade

```sql
-- distribuição por tipo e nível
SELECT tipo, nivel_triagem, count(*) FROM lei GROUP BY 1,2 ORDER BY 1,2;

-- os códigos precisam ter contagem plausível de artigos
SELECT l.id, l.ementa, count(a.id) AS artigos
FROM lei l JOIN artigo a ON a.lei_id = l.id
WHERE l.id IN ('lei-10406-2002','decreto-lei-2848-1940','lei-5869-1973')
GROUP BY 1,2;

-- todo artigo precisa de exatamente uma versão vigente ou zero (se revogado)
SELECT count(*) FROM (
  SELECT artigo_id FROM artigo_versao WHERE vigente GROUP BY 1 HAVING count(*) > 1
) t;

-- leis sem nenhum artigo: esperado só em nível C
SELECT nivel_triagem, count(*) FROM lei l
WHERE NOT EXISTS (SELECT 1 FROM artigo WHERE lei_id = l.id)
GROUP BY 1;
```

A terceira consulta precisa retornar zero. Se não retornar, o pareamento de versões do parser está errado e a [Fase 02](FASE-02-parser.md) não terminou.

---

## Critério de conclusão

- [ ] 68.132 documentos processados; cada um inserido ou registrado como exceção com motivo
- [ ] Consultas de sanidade passam
- [ ] Contagem de artigos dos códigos principais confere com a realidade
- [ ] Ingestão é retomável — pode ser interrompida e continuada

---

## Riscos

| Risco | Mitigação |
|---|---|
| Ingestão de 6 h falha no meio | Idempotente e retomável desde o início |
| ID de lei ambíguo entre categorias | Chave composta `tipo-numero-ano` |
| Referência a lei ainda não ingerida | Resolução de referências é a Fase 04, em passe separado |
