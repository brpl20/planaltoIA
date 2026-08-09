# Fase 01 — Site Estático

**Status:** ✅ Concluída em 2026-03-22
**Documento histórico** — registrado aqui para que o plano fique completo do início ao fim.

---

## O que foi feito

Gerador estático em Go (`sitegen/`) que converte os HTMLs baixados em site publicável, mantendo URLs compatíveis com o Planalto original.

| Item | Resultado |
|---|---|
| Páginas geradas | 68.187 |
| Tamanho do site | 3,2 GB |
| Sitemap | 9,1 MB, ~68k URLs |
| `robots.txt` | permissivo para GPTBot, ClaudeBot, Google-Extended |
| `llms.txt` | descrição do site para LLMs |
| Branding | header/footer ProcStudio, fora do `<article>` |
| Schema.org | `LegislationObject` por página |
| Catálogos | página índice por categoria |

Artefatos: `sitegen/` (fonte), `sitegen-bin` (binário), `site/` (saída), `static/` (CSS).

---

## Estrutura de URLs

```
/                              homepage
/ccivil_03/...                 HTMLs das leis (espelha o Planalto)
/leis-ordinarias/              catálogo por categoria
/decretos/
/codigos/
/robots.txt
/llms.txt
/sitemap.xml
```

---

## O que esta fase resolve

Descobribilidade por crawler. Uma IA que rastreia a web encontra e lê a legislação — coisa que o site oficial bloqueia.

## O que esta fase NÃO resolve

**Eficiência de consumo.** As páginas espelham o HTML do Planalto, que é exportação de Word: ~85% de markup, texto revogado misturado ao vigente dentro de `<strike>`, e nenhum endereçamento abaixo do nível da lei.

Um agente que precisa do Art. 927 do Código Civil hoje baixa 1,9 MB (~500k tokens) para extrair 400 tokens.

Isso é o que a [Fase 05](FASE-05-entrega-estatica.md) corrige.

---

## Dívidas conhecidas

- [ ] Regenerar aplicando a triagem da [Fase 00](FASE-00-triagem-corpus.md) — documentos nível D não devem gerar página
- [ ] `llms.txt` precisa documentar o esquema de URLs da Fase 05 quando existir
- [ ] Sitemap deve ganhar `<lastmod>` real quando o parser extrair datas confiáveis
- [ ] Site nunca foi publicado — depende da [Fase 07](FASE-07-deploy.md)
