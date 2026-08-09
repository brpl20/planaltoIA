# Fontes Externas

Código comentado, LexML e jurisprudência: o que acelera o plano, o que não pode ser usado, e como usar o que pode.

---

## 1. Código comentado — boa ideia, com um limite jurídico

A ideia é boa: um Código Civil ou Penal comentado traz, artigo por artigo, exatamente as remissões legislativas que a [Fase 04](FASE-04-grafo-referencias.md) tenta extrair automaticamente. É o resultado de décadas de trabalho doutrinário.

### O limite

Uma obra comentada (Nery, Tartuce, Gonçalves, Greco, Capez) é **obra protegida por direito autoral**. Isso não é formalidade — a Lei 9.610/1998 protege inclusive a *compilação*, quando a seleção e organização do conteúdo constituem criação intelectual. Um índice remissivo curado é exatamente esse caso.

**Não podemos:**
- Ingerir o texto dos comentários no corpus
- Publicar as anotações doutrinárias
- Copiar a tabela de remissões em massa e republicá-la

Isso vale tanto para o produto quanto para o repositório — não é questão de "não aparecer no site".

### O que podemos, e é bastante

Fato não é protegido; expressão é. Que o Art. 927 do CC se relaciona com o Art. 14 do CDC é um **fato jurídico**, não criação de ninguém. O que é protegido é o texto do comentário que explica a relação.

Três usos legítimos e valiosos:

| Uso | Como |
|---|---|
| **Validação** | O advogado usa o livro ao conferir a amostra da Validação #4 (D33): nossa extração achou as mesmas ligações que a doutrina reconhece? Isso dá uma medida de recall que nenhum outro método dá |
| **Seed de apelidos** | O índice de abreviaturas de qualquer código comentado acelera a Validação #3 (D27) |
| **Microssistemas** | A organização temática do livro orienta a Validação #5 (D42) — o advogado escreve os agrupamentos com as próprias palavras |

Em todos os três, o livro é **ferramenta de trabalho do especialista**, não fonte de dados do sistema. É a diferença entre um advogado consultar sua biblioteca para fazer um trabalho e alguém digitalizar a biblioteca para revender.

### Recomendação prática

Anotar em `DECISOES.md` quais obras foram consultadas na curadoria. Não porque haja obrigação, mas porque documenta a proveniência da qualidade — e deixa claro, se alguém perguntar, que a saída é trabalho autoral do especialista.

---

## 2. LexML — a fonte oficial que vale investigar

O **LexML Brasil** (lexml.gov.br), mantido no âmbito do Senado, é a iniciativa governamental de padronização de identificadores e metadados de normas jurídicas brasileiras. Trabalha com identificadores no padrão URN LEX e modela relacionamentos entre normas.

Por que interessa:

- É **fonte oficial e pública**, sem o problema de direito autoral
- Identificadores padronizados resolveriam a desambiguação da Fase 04 de forma canônica
- Cobre também normas estaduais e jurisprudência, o que abre caminho além do federal

Ressalva honesta: **não verifiquei a cobertura atual, a qualidade dos dados nem a disponibilidade de API.** Iniciativas de metadados governamentais variam muito nesses três pontos, e não vou afirmar o que não medi.

**Tarefa de investigação (2 h, encaixa no D26):**

- [ ] Verificar se há API ou dump disponível
- [ ] Amostrar 50 normas do nosso corpus e conferir se existem no LexML
- [ ] Avaliar se os relacionamentos são mais completos que nossa extração
- [ ] Se a cobertura for boa: adotar URN LEX como identificador secundário em `lei.urn_lex`

Se compensar, economiza boa parte da Fase 04. Se não, perdemos duas horas. Assimetria favorável.

---

## 3. Jurisprudência

**Fora do escopo da v1.** É outro projeto: fontes diferentes (STF, STJ, TRFs, TJs), volume na casa dos milhões de decisões, e status jurídico heterogêneo — súmula vinculante obriga, acórdão isolado persuade.

Três coisas práticas, em ordem de custo:

### 3.1 Já temos uma camada fina, de graça

O HTML do Planalto contém marcações como `(Vide ADIN 1.234)` e `(Vide ADPF 54)` — decisões do STF que afetaram a norma. O parser da [Fase 02](FASE-02-parser.md) extrai isso sem custo adicional, e é justamente o que mais importa: quais dispositivos foram declarados inconstitucionais.

Já está previsto nas tarefas do D13.

### 3.2 Súmulas — melhor custo-benefício da v2

STF e STJ somam alguns milhares de súmulas. Texto curto, autoridade alta, e a maioria referencia artigos específicos. Corpus pequeno, fácil de raspar, e conecta direto aos artigos já indexados.

Candidato natural à versão seguinte. Estimativa: 1 semana.

### 3.3 Jurisprudência completa — projeto próprio

Escopo comparável ao que este plano inteiro cobre. Só faz sentido depois que a legislação estiver consolidada e em uso.

### O que garantimos agora

A tabela `referencia` da [Fase 03](FASE-03-banco-ingestao.md) já é genérica:

```sql
referencia(origem_tipo, origem_id, destino_tipo, destino_id, relacao, ...)
```

`origem_tipo` e `destino_tipo` são texto livre, não enum. Quando súmulas e acórdãos entrarem, conectam **sem migração de esquema**. Custa zero agora e evita reescrever tudo depois.

---

## 4. Outras fontes públicas a considerar

| Fonte | Conteúdo | Situação |
|---|---|---|
| Portal da Câmara — Legislação Informatizada | normas com metadados estruturados | pública, vale amostrar |
| Diário Oficial da União | publicação diária | útil para o pipeline da Fase 11 |
| Portal de Dados Abertos do Governo | conjuntos variados | verificar o que há de legislação |

Nenhuma é bloqueante. Ficam registradas para quando a Fase 04 mostrar onde a extração automática é fraca.
