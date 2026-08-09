# Fase 11 — Pipeline de Atualização

**Dias:** D64–D65
**Objetivo:** manter o corpus vivo sem intervenção manual.

---

## Lógica

O scraper original varre o site inteiro (~15 min). Desnecessário para manutenção.

O incremental acessa **apenas as páginas do ano corrente** de cada categoria, compara com o JSON existente e baixa só o que é novo. Estimativa: ~30 s por ciclo.

```
cron semanal
   ↓
scraper incremental (só ano corrente)
   ↓
diff contra downloads/*.json
   ↓
nada novo? → fim
   ↓
baixar HTMLs novos
   ↓
triagem (Fase 00) → parser (Fase 02) → banco (Fase 03)
   ↓
extrair referências (Fase 04)  ← também atualiza normas ALTERADAS pela nova lei
   ↓
regenerar artefatos afetados (Fase 05)
   ↓
embeddings incrementais (Fase 08)
   ↓
rsync → VPS
   ↓
notificar
```

**O passo crítico é o de referências.** Uma lei nova quase sempre altera leis antigas. Quando a Lei X/2026 dá nova redação ao Art. 5º da Lei Y/1990, o pipeline precisa:

1. Criar nova `artigo_versao` do Art. 5º da Lei Y
2. Marcar a versão anterior como `vigente = false`, com `data_fim`
3. Regenerar `/lei/lei-Y-1990/art/5.md` e `historico.md`
4. Reindexar aquele chunk

Se isso falhar, o site mostra direito revogado como vigente — o pior defeito possível. **Este é o item que merece teste automatizado.**

---

## Tarefas

- [ ] **D64** — `scraper/update.go`: varredura só do ano corrente, diff contra JSON, download seletivo
- [ ] **D64** — Teste: rodar sem mudanças e confirmar "0 novas"
- [ ] **D65** — `pipeline/incremental.py`: orquestra triagem → parser → banco → refs → artefatos → embeddings, só para o que mudou
- [ ] **D65** — Propagação de alteração: identificar normas afetadas por lei nova e reprocessá-las
- [ ] **D65** — `.github/workflows/atualizar.yml`: cron segunda 06:00 UTC
- [ ] **D65** — Notificação com a lista de novas normas detectadas
- [ ] **D65** — Teste de regressão: injetar uma lei fictícia que altera artigo conhecido; verificar propagação completa

---

## Onde o build roda

Os HTMLs (3,2 GB) não estão no git. Três opções:

| Opção | Prós | Contras |
|---|---|---|
| **Build na VPS** ✅ | dados já estão lá | consome CPU do serving |
| Runner self-hosted | isolado | mais infra |
| Artefato de release no GitHub | build em CI | 3,2 GB de upload |

Escolha: **build na VPS**, agendado em horário de baixo tráfego. O CX42 tem 8 vCPU; o incremental usa pouco.

---

## Critério de conclusão

- [ ] Ciclo incremental completo em < 5 min quando não há novidade
- [ ] Lei nova é detectada, processada e publicada sem intervenção
- [ ] Propagação de alteração verificada por teste automatizado
- [ ] Notificação chega
- [ ] Falha em qualquer etapa não deixa o site em estado inconsistente

---

## Riscos

| Risco | Mitigação |
|---|---|
| Planalto muda o HTML e o scraper quebra em silêncio | Alerta quando o ciclo retorna 0 novas por 3 semanas seguidas |
| Alteração não propaga e o site mostra texto revogado | Teste de regressão dedicado a isso |
| Reindexação parcial deixa índice inconsistente | Transacional: só publica depois de tudo pronto |
