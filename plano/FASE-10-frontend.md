# Fase 10 — Frontend

**Dias:** D61–D63
**Objetivo:** interface de busca para advogados.

> Vem **depois** do MCP de propósito. O MCP entrega mais valor por esforço e é o diferencial competitivo. O frontend é a vitrine.

---

## Escopo da v1

Deliberadamente enxuto. Três telas.

### `/busca`

- Campo de busca com debounce
- Resultados agrupados por tipo de norma
- Cada resultado: título da lei, número do artigo, trecho com destaque, badge de vigência
- Filtros: área, tipo, período, vigente
- Clique abre a página do artigo

### `/lei/{id}` e `/lei/{id}/art/{n}`

- Texto do artigo
- Badge de vigência com data
- **Linha do tempo de versões** — a funcionalidade que ninguém tem. Um seletor mostrando as redações ao longo do tempo, com a lei que alterou cada uma
- Referências em três blocos visualmente distintos:
  - **Oficiais** — citação e relação tipada, borda sólida
  - **Curadas** — microssistema, com a nota explicativa
  - **Sugestões semânticas** — bloco recolhido por padrão, rotulado como sugestão de IA

A separação visual não é estética. É o que preserva a confiança do advogado no produto.

### `/microssistema/{slug}`

Página do conjunto curado: núcleo, complementares e as notas explicativas. É a materialização da Fase 06 e o que diferencia de um buscador genérico.

---

## Fora do escopo da v1

- **Grafo D3.js.** Bonito em demo, pouco usado no trabalho real. As referências em lista resolvem. Fica para depois de o advogado pedir.
- Conta de usuário, histórico, favoritos
- Comparação lado a lado de versões
- Exportação

---

## Stack

SvelteKit, conforme a spec. Renderização no servidor para as páginas de lei — elas precisam ser indexáveis por crawler tanto quanto as versões `.md`.

As páginas de lei e artigo consomem os mesmos artefatos da Fase 05. Nada de lógica duplicada: o `.md` e o HTML saem da mesma fonte.

---

## Tarefas

- [ ] **D61** — Estrutura SvelteKit em `web/`; layout, header e footer ProcStudio
- [ ] **D61** — `/busca`: campo, resultados, filtros
- [ ] **D62** — `/lei/{id}` e `/lei/{id}/art/{n}` com SSR
- [ ] **D62** — Componente de linha do tempo de versões
- [ ] **D62** — Blocos de referência com distinção visual das três origens
- [ ] **D63** — `/microssistema/{slug}`
- [ ] **D63** — Responsivo; build; nginx

---

## Critério de conclusão

- [ ] Busca funciona ponta a ponta contra a API da Fase 09
- [ ] Linha do tempo de versões correta no Art. 3º do Código Civil (caso de teste canônico)
- [ ] Sugestões semânticas visualmente inconfundíveis com referências oficiais
- [ ] Páginas de lei renderizadas no servidor e indexáveis
- [ ] Funciona em celular
