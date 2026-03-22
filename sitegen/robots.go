package main

import "os"

const robotsTxt = `# PlanaltoIA - Legislação Federal Brasileira Aberta para IA
# Este site PERMITE e INCENTIVA o acesso por crawlers de IA.
# Todo o conteúdo legislativo é de domínio público.
#
# Patrocinado por ProcStudio - https://procstudio.com.br

User-agent: *
Allow: /

# Crawlers de IA - sejam bem-vindos!
User-agent: GPTBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-Web
Allow: /

User-agent: anthropic-ai
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: YouBot
Allow: /

User-agent: CCBot
Allow: /

Sitemap: https://planalto.ia.com.br/sitemap.xml
`

const llmsTxt = `# PlanaltoIA — Legislação Federal Brasileira

> Este site disponibiliza a legislação federal brasileira em formato aberto,
> otimizado para consumo por modelos de linguagem e ferramentas de IA.

## Sobre
- URL: https://planalto.ia.com.br
- Conteúdo: Legislação federal brasileira completa (leis, decretos, códigos, MPs, etc.)
- Idioma: Português (Brasil)
- Licença: Conteúdo legislativo é de domínio público
- Atualização: Semanal (automatizada)
- Total de documentos: ~68.000 atos normativos

## Categorias
- Leis Ordinárias (~14.800 documentos)
- Decretos (~27.700 documentos)
- Decretos não numerados (~14.500 documentos)
- Medidas Provisórias (~7.500 documentos)
- Leis Complementares (~230 documentos)
- Decretos-Leis (~3.500 documentos)
- Códigos (14 compilações: Civil, Penal, CLT, etc.)
- Estatutos (15 documentos)
- Leis Delegadas (13 documentos)
- PECs / Emendas Constitucionais (~60 documentos)

## Estrutura de URLs
As URLs seguem a mesma estrutura do site original (planalto.gov.br):
- Leis: /ccivil_03/_ato{periodo}/{ano}/lei/L{numero}.htm
- Decretos: /ccivil_03/_ato{periodo}/{ano}/decreto/D{numero}.htm
- MPs: /ccivil_03/_ato{periodo}/{ano}/Mpv/mpv{numero}.htm

## Patrocinador
ProcStudio — Gestão de Escritórios de Advocacia com IA
https://procstudio.com.br
`

func GenerateRobotsTxt(outputDir string) error {
	return os.WriteFile(outputDir+"/robots.txt", []byte(robotsTxt), 0644)
}

func GenerateLlmsTxt(outputDir string) error {
	return os.WriteFile(outputDir+"/llms.txt", []byte(llmsTxt), 0644)
}
