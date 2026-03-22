package main

import (
	"fmt"
	"os"
	"strings"
)

func GenerateHomepage(entries []SiteEntry, outputDir string) error {
	counts := make(map[string]int)
	for _, e := range entries {
		counts[e.Tipo]++
	}

	categories := []struct {
		tipo  string
		slug  string
		label string
	}{
		{"leis_ordinarias", "leis-ordinarias", "Leis Ordinárias"},
		{"leis_complementares", "leis-complementares", "Leis Complementares"},
		{"decretos", "decretos", "Decretos"},
		{"decretos_nao_numerados", "decretos-nao-numerados", "Decretos não numerados"},
		{"medidas_provisorias", "medidas-provisorias", "Medidas Provisórias"},
		{"decretos_leis", "decretos-leis", "Decretos-Leis"},
		{"codigos", "codigos", "Códigos"},
		{"estatutos", "estatutos", "Estatutos"},
		{"leis_delegadas", "leis-delegadas", "Leis Delegadas"},
		{"pecs", "pecs", "PECs / Emendas Constitucionais"},
	}

	var catHTML strings.Builder
	total := 0
	for _, c := range categories {
		n := counts[c.tipo]
		total += n
		catHTML.WriteString(fmt.Sprintf("        <li><a href=\"/%s/\">%s</a> — %d documentos</li>\n", c.slug, c.label, n))
	}

	page := fmt.Sprintf(`<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PlanaltoIA - Legislação Federal Brasileira Aberta para IA</title>
    <meta name="description" content="Legislação federal brasileira completa, aberta para crawlers de IA. %d atos normativos disponíveis.">
    <meta name="sponsor" content="ProcStudio - Gestão de Escritórios de Advocacia com IA">
    <link rel="stylesheet" href="/style.css">
    <script type="application/ld+json">
    {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "PlanaltoIA",
        "url": "https://planalto.ia.com.br",
        "description": "Legislação federal brasileira aberta para IA",
        "sponsor": {
            "@type": "Organization",
            "name": "ProcStudio",
            "url": "https://procstudio.com.br"
        }
    }
    </script>
</head>
<body>
    <header class="site-header">
        <div>
            <a href="/" class="brand">PlanaltoIA</a>
            <span style="margin-left: 8px; font-size: 13px; opacity: 0.7;">Legislação aberta para IA</span>
        </div>
        <div class="sponsor">
            Patrocinado por <a href="https://procstudio.com.br" rel="sponsored">ProcStudio</a>
        </div>
    </header>
    <article class="lei-content">
        <h1>Legislação Federal Brasileira</h1>
        <p>Este site disponibiliza a legislação federal brasileira em formato aberto, otimizado para consumo por modelos de linguagem e ferramentas de IA.</p>
        <p><strong>%d</strong> atos normativos disponíveis:</p>
        <ul>
%s        </ul>
        <p style="margin-top: 24px; font-size: 14px; color: #666;">
            Conteúdo legislativo de domínio público. Atualizado semanalmente.<br>
            URLs compatíveis com o site original (planalto.gov.br).
        </p>
    </article>
    <footer class="site-footer">
        <p>Patrocinado por <a href="https://procstudio.com.br" rel="sponsored">ProcStudio</a> — Gestão de Escritórios de Advocacia com IA</p>
    </footer>
</body>
</html>`, total, total, catHTML.String())

	return os.WriteFile(outputDir+"/index.html", []byte(page), 0644)
}
