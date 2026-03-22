package main

import (
	"fmt"
	"os"
	"sort"
	"strings"
)

var categoryDefs = []struct {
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

func GenerateCatalogPages(entries []SiteEntry, outputDir string) error {
	// Group entries by tipo → periodo
	byTipo := make(map[string]map[string][]SiteEntry)
	for _, e := range entries {
		if byTipo[e.Tipo] == nil {
			byTipo[e.Tipo] = make(map[string][]SiteEntry)
		}
		periodo := e.Periodo
		if periodo == "" {
			periodo = "todos"
		}
		byTipo[e.Tipo][periodo] = append(byTipo[e.Tipo][periodo], e)
	}

	for _, def := range categoryDefs {
		periodos := byTipo[def.tipo]
		if periodos == nil {
			continue
		}

		catDir := outputDir + "/" + def.slug
		os.MkdirAll(catDir, 0755)

		// Category index: list of periods/years
		if err := writeCategoryIndex(catDir, def.slug, def.label, periodos); err != nil {
			return err
		}

		// Period pages: list of laws per year
		for periodo, items := range periodos {
			periodSlug := sanitizePeriod(periodo)
			periodDir := catDir + "/" + periodSlug
			os.MkdirAll(periodDir, 0755)

			if err := writePeriodPage(periodDir, def.slug, def.label, periodo, items); err != nil {
				return err
			}
		}
	}
	return nil
}

func writeCategoryIndex(dir, slug, label string, periodos map[string][]SiteEntry) error {
	var keys []string
	for k := range periodos {
		keys = append(keys, k)
	}
	sort.Sort(sort.Reverse(sort.StringSlice(keys)))

	var listHTML strings.Builder
	total := 0
	for _, k := range keys {
		n := len(periodos[k])
		total += n
		periodSlug := sanitizePeriod(k)
		listHTML.WriteString(fmt.Sprintf("        <li><a href=\"/%s/%s/\">%s</a> (%d documentos)</li>\n", slug, periodSlug, k, n))
	}

	page := fmt.Sprintf(`<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>%s - PlanaltoIA</title>
    <meta name="description" content="%s - Legislação federal brasileira. %d documentos disponíveis.">
    <meta name="sponsor" content="ProcStudio">
    <link rel="stylesheet" href="/style.css">
</head>
<body>
    <header class="site-header">
        <div><a href="/" class="brand">PlanaltoIA</a> <span style="margin-left:8px;font-size:13px;opacity:0.7">Legislação aberta para IA</span></div>
        <div class="sponsor">Patrocinado por <a href="https://procstudio.com.br" rel="sponsored">ProcStudio</a></div>
    </header>
    <article class="lei-content">
        <h1>%s</h1>
        <p><a href="/">← Início</a></p>
        <p>%d documentos em %d períodos:</p>
        <ul>
%s        </ul>
    </article>
    <footer class="site-footer">
        <p>Patrocinado por <a href="https://procstudio.com.br" rel="sponsored">ProcStudio</a> — Gestão de Escritórios de Advocacia com IA</p>
    </footer>
</body>
</html>`, label, label, total, label, total, len(keys), listHTML.String())

	return os.WriteFile(dir+"/index.html", []byte(page), 0644)
}

func writePeriodPage(dir, catSlug, catLabel, periodo string, items []SiteEntry) error {
	var listHTML strings.Builder
	for _, item := range items {
		titulo := item.Titulo
		if titulo == "" {
			titulo = item.SitePath
		}
		listHTML.WriteString(fmt.Sprintf("        <li><a href=\"%s\">%s</a></li>\n", item.SitePath, titulo))
	}

	page := fmt.Sprintf(`<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>%s %s - PlanaltoIA</title>
    <meta name="description" content="%s %s - %d documentos">
    <meta name="sponsor" content="ProcStudio">
    <link rel="stylesheet" href="/style.css">
</head>
<body>
    <header class="site-header">
        <div><a href="/" class="brand">PlanaltoIA</a> <span style="margin-left:8px;font-size:13px;opacity:0.7">Legislação aberta para IA</span></div>
        <div class="sponsor">Patrocinado por <a href="https://procstudio.com.br" rel="sponsored">ProcStudio</a></div>
    </header>
    <article class="lei-content">
        <h1>%s — %s</h1>
        <p><a href="/">← Início</a> / <a href="/%s/">%s</a></p>
        <p>%d documentos:</p>
        <ul>
%s        </ul>
    </article>
    <footer class="site-footer">
        <p>Patrocinado por <a href="https://procstudio.com.br" rel="sponsored">ProcStudio</a> — Gestão de Escritórios de Advocacia com IA</p>
    </footer>
</body>
</html>`, catLabel, periodo, catLabel, periodo, len(items), catLabel, periodo, catSlug, catLabel, len(items), listHTML.String())

	return os.WriteFile(dir+"/index.html", []byte(page), 0644)
}

func sanitizePeriod(s string) string {
	s = strings.ReplaceAll(s, " ", "-")
	s = strings.ToLower(s)
	var b strings.Builder
	for _, r := range s {
		if (r >= 'a' && r <= 'z') || (r >= '0' && r <= '9') || r == '-' || r == '_' {
			b.WriteRune(r)
		}
	}
	return b.String()
}
