# Fase 1: Site Estático — Plano de Implementação

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate a static site at `planalto.ia.com.br` serving all 68k+ legislation HTMLs with URL paths matching the original Planalto site, optimized for AI crawlers, branded by ProcStudio.

**Architecture:** A Go CLI (`sitegen`) reads the downloaded HTMLs and JSON mappings, wraps each in a template with ProcStudio branding/meta tags, and outputs a `site/` directory ready for Cloudflare Pages. Auxiliary files (robots.txt, llms.txt, sitemap.xml, index pages) are generated alongside.

**Tech Stack:** Go (site generator), HTML/CSS (template), Cloudflare Pages (hosting)

---

## File Structure

```
sitegen/
  main.go              — CLI entry point, orchestrates generation
  template.go          — HTML template logic (wraps law content)
  urlmap.go            — Maps original URLs to local file paths
  sitemap.go           — Generates sitemap.xml
  index.go             — Generates homepage
  catalog.go           — Generates category and year listing pages
  robots.go            — Generates robots.txt and llms.txt

site/                  — Generated output (gitignored, built by CI)
  ccivil_03/...        — Legislation HTMLs in original URL structure
  leis-ordinarias/     — Category index + year subpages
    index.html         — List of years
    2026/index.html    — List of leis from 2026
    2025/index.html
    ...
  decretos/            — Same pattern
  codigos/             — List of 14 codes
  estatutos/           — List of 15 statutes
  ...                  — One folder per category
  index.html           — Homepage
  robots.txt
  llms.txt
  sitemap.xml

static/
  style.css            — Minimal CSS for template
  procstudio-logo.svg  — ProcStudio logo (placeholder)
```

---

## Chunk 1: Core Generator

### Task 1: Project scaffolding

**Files:**
- Create: `sitegen/main.go`
- Create: `static/style.css`

- [ ] **Step 1: Create sitegen directory and main.go skeleton**

```go
// sitegen/main.go
package main

import (
	"fmt"
	"os"
)

func main() {
	if err := run(); err != nil {
		fmt.Fprintf(os.Stderr, "erro: %v\n", err)
		os.Exit(1)
	}
}

func run() error {
	fmt.Println("sitegen: gerando site estático...")
	return nil
}
```

- [ ] **Step 2: Create minimal CSS**

```css
/* static/style.css */
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: 'Georgia', serif; color: #1a1a1a; background: #fafafa; }
.site-header { background: #1b3a5c; color: #fff; padding: 12px 24px; display: flex; justify-content: space-between; align-items: center; }
.site-header a { color: #fff; text-decoration: none; font-size: 14px; }
.site-header .brand { font-size: 18px; font-weight: bold; }
.site-header .sponsor { font-size: 12px; opacity: 0.8; }
.lei-content { max-width: 960px; margin: 24px auto; padding: 0 24px; }
.site-footer { background: #f0f0f0; color: #666; text-align: center; padding: 16px; font-size: 12px; margin-top: 48px; border-top: 1px solid #ddd; }
.site-footer a { color: #1b3a5c; }
```

- [ ] **Step 3: Verify build**

Run: `cd sitegen && go build -o ../sitegen-bin . && echo "OK"`
Expected: OK

- [ ] **Step 4: Commit**

```bash
git add sitegen/main.go static/style.css
git commit -m "feat: scaffold sitegen CLI and base CSS"
```

---

### Task 2: URL mapping module

**Files:**
- Create: `sitegen/urlmap.go`

The core mapping: given an original URL like `http://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/L15356.htm`, extract the path `/ccivil_03/_ato2023-2026/2026/lei/L15356.htm` and map it to the local downloaded HTML file. The URL path becomes the output path in `site/`.

- [ ] **Step 1: Create urlmap.go with mapping logic**

```go
// sitegen/urlmap.go
package main

import (
	"encoding/json"
	"fmt"
	"net/url"
	"os"
	"path/filepath"
	"strings"
)

type LegItem struct {
	Numero string `json:"numero"`
	Data   string `json:"data"`
	URL    string `json:"url"`
	Titulo string `json:"titulo"`
	Ementa string `json:"ementa"`
}

type LegPage struct {
	Periodo string    `json:"periodo"`
	URL     string    `json:"url"`
	Itens   []LegItem `json:"itens"`
}

type CodigoItem struct {
	Nome string `json:"nome"`
	URL  string `json:"url"`
}

type SiteEntry struct {
	OriginalURL string
	SitePath    string // path in output site (e.g. /ccivil_03/.../L15356.htm)
	LocalHTML   string // path to downloaded HTML file
	Titulo      string
	Tipo        string // leis_ordinarias, decretos, etc.
	Periodo     string
}

// URLToSitePath extracts the path portion from an original planalto URL.
// http://www.planalto.gov.br/ccivil_03/_ato.../L15356.htm → /ccivil_03/_ato.../L15356.htm
func URLToSitePath(originalURL string) (string, error) {
	u, err := url.Parse(originalURL)
	if err != nil {
		return "", err
	}
	p := u.Path
	if p == "" || p == "/" {
		return "", fmt.Errorf("empty path for URL: %s", originalURL)
	}
	// Normalize: ensure starts with /
	if !strings.HasPrefix(p, "/") {
		p = "/" + p
	}
	return p, nil
}

// FindLocalHTML locates the downloaded HTML for a given URL within a category's HTML directory.
// It matches by filename since the directory structure in downloads is by period, not by URL path.
func FindLocalHTML(originalURL, htmlDir string) string {
	u, err := url.Parse(originalURL)
	if err != nil {
		return ""
	}
	filename := filepath.Base(u.Path)
	if filename == "" || filename == "." || filename == "/" {
		return ""
	}

	// Walk the htmlDir looking for this filename
	var found string
	filepath.Walk(htmlDir, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return nil
		}
		if !info.IsDir() && info.Name() == filename {
			found = path
			return filepath.SkipAll
		}
		return nil
	})
	return found
}

// LoadPaginatedJSON loads a JSON file with []LegPage structure
func LoadPaginatedJSON(path string) ([]LegPage, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var pages []LegPage
	if err := json.Unmarshal(data, &pages); err != nil {
		return nil, err
	}
	return pages, nil
}

// LoadCodigosJSON loads the codigos.json with []CodigoItem structure
func LoadCodigosJSON(path string) ([]CodigoItem, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var codigos []CodigoItem
	if err := json.Unmarshal(data, &codigos); err != nil {
		return nil, err
	}
	return codigos, nil
}

// BuildSiteEntries scans all JSON mappings and locates local HTMLs.
func BuildSiteEntries(downloadsDir string) ([]SiteEntry, error) {
	var entries []SiteEntry
	seen := make(map[string]bool)

	// Paginated categories
	categories := []struct {
		jsonFile string
		htmlDir  string
		tipo     string
	}{
		{"leis_ordinarias.json", "leis_ordinarias_html", "leis_ordinarias"},
		{"leis_complementares.json", "leis_complementares_html", "leis_complementares"},
		{"leis_delegadas.json", "leis_delegadas_html", "leis_delegadas"},
		{"estatutos.json", "estatutos_html", "estatutos"},
		{"decretos.json", "decretos_html", "decretos"},
		{"decretos_leis.json", "decretos_leis_html", "decretos_leis"},
		{"decretos_nao_numerados.json", "decretos_nao_numerados_html", "decretos_nao_numerados"},
		{"pecs.json", "pecs_html", "pecs"},
		{"medidas_provisorias.json", "medidas_provisorias_html", "medidas_provisorias"},
	}

	for _, cat := range categories {
		jsonPath := filepath.Join(downloadsDir, cat.jsonFile)
		htmlDir := filepath.Join(downloadsDir, cat.htmlDir)

		pages, err := LoadPaginatedJSON(jsonPath)
		if err != nil {
			fmt.Fprintf(os.Stderr, "aviso: erro ao ler %s: %v\n", jsonPath, err)
			continue
		}

		for _, page := range pages {
			for _, item := range page.Itens {
				if item.URL == "" || seen[item.URL] {
					continue
				}
				if !strings.Contains(strings.ToLower(item.URL), "planalto.gov.br") {
					continue
				}
				seen[item.URL] = true

				sitePath, err := URLToSitePath(item.URL)
				if err != nil {
					continue
				}

				localHTML := FindLocalHTML(item.URL, htmlDir)

				entries = append(entries, SiteEntry{
					OriginalURL: item.URL,
					SitePath:    sitePath,
					LocalHTML:   localHTML,
					Titulo:      item.Titulo,
					Tipo:        cat.tipo,
					Periodo:     page.Periodo,
				})
			}
		}
	}

	// Codigos
	codigosJSON := filepath.Join(downloadsDir, "codigos.json")
	codigos, err := LoadCodigosJSON(codigosJSON)
	if err == nil {
		htmlDir := filepath.Join(downloadsDir, "codigos")
		for _, c := range codigos {
			if c.URL == "" || seen[c.URL] {
				continue
			}
			seen[c.URL] = true

			sitePath, err := URLToSitePath(c.URL)
			if err != nil {
				continue
			}

			localHTML := FindLocalHTML(c.URL, htmlDir)

			entries = append(entries, SiteEntry{
				OriginalURL: c.URL,
				SitePath:    sitePath,
				LocalHTML:   localHTML,
				Titulo:      c.Nome,
				Tipo:        "codigos",
			})
		}
	}

	return entries, nil
}
```

- [ ] **Step 2: Verify build**

Run: `cd sitegen && go build -o ../sitegen-bin . && echo "OK"`
Expected: OK

- [ ] **Step 3: Commit**

```bash
git add sitegen/urlmap.go
git commit -m "feat: URL mapping module for original planalto URLs to site paths"
```

---

### Task 3: HTML template module

**Files:**
- Create: `sitegen/template.go`

Wraps the original law HTML body inside a clean template with ProcStudio branding, meta tags, and schema.org markup.

- [ ] **Step 1: Create template.go**

```go
// sitegen/template.go
package main

import (
	"fmt"
	"html/template"
	"os"
	"strings"

	"golang.org/x/net/html"
)

const pageTemplate = `<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{.Titulo}} - PlanaltoIA</title>
    <meta name="description" content="{{.Titulo}} - Legislação federal brasileira">
    <meta name="sponsor" content="ProcStudio - Gestão de Escritórios de Advocacia com IA">
    <meta name="robots" content="index, follow">
    <link rel="canonical" href="https://planalto.ia.com.br{{.SitePath}}">
    <link rel="stylesheet" href="/style.css">
    <script type="application/ld+json">
    {
        "@context": "https://schema.org",
        "@type": "Legislation",
        "name": "{{.Titulo}}",
        "url": "https://planalto.ia.com.br{{.SitePath}}",
        "legislationType": "{{.Tipo}}",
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
        {{.Body}}
    </article>
    <footer class="site-footer">
        <p>Conteúdo legislativo reproduzido do <a href="{{.OriginalURL}}" rel="nofollow">Portal da Legislação</a>.</p>
        <p>Patrocinado por <a href="https://procstudio.com.br" rel="sponsored">ProcStudio</a> — Gestão de Escritórios de Advocacia com IA</p>
    </footer>
</body>
</html>`

type PageData struct {
	Titulo      string
	SitePath    string
	Tipo        string
	OriginalURL string
	Body        template.HTML
}

var tmpl *template.Template

func init() {
	tmpl = template.Must(template.New("page").Parse(pageTemplate))
}

// ExtractBody reads an HTML file and extracts the content inside <body>.
func ExtractBody(filepath string) (string, error) {
	f, err := os.Open(filepath)
	if err != nil {
		return "", err
	}
	defer f.Close()

	doc, err := html.Parse(f)
	if err != nil {
		return "", err
	}

	var body *html.Node
	var findBody func(*html.Node)
	findBody = func(n *html.Node) {
		if n.Type == html.ElementNode && n.Data == "body" {
			body = n
			return
		}
		for c := n.FirstChild; c != nil; c = c.NextSibling {
			findBody(c)
			if body != nil {
				return
			}
		}
	}
	findBody(doc)

	if body == nil {
		// No <body> tag, return entire content
		data, err := os.ReadFile(filepath)
		if err != nil {
			return "", err
		}
		return string(data), nil
	}

	var sb strings.Builder
	for c := body.FirstChild; c != nil; c = c.NextSibling {
		html.Render(&sb, c)
	}
	return sb.String(), nil
}

// RenderPage generates the final HTML for a legislation page.
func RenderPage(entry SiteEntry, outputPath string) error {
	bodyHTML := ""
	if entry.LocalHTML != "" {
		var err error
		bodyHTML, err = ExtractBody(entry.LocalHTML)
		if err != nil {
			return fmt.Errorf("erro ao extrair body de %s: %w", entry.LocalHTML, err)
		}
	} else {
		bodyHTML = fmt.Sprintf("<p>Conteúdo não disponível. Consulte o <a href=\"%s\">site original</a>.</p>", entry.OriginalURL)
	}

	tipoLabel := strings.ReplaceAll(entry.Tipo, "_", " ")

	data := PageData{
		Titulo:      entry.Titulo,
		SitePath:    entry.SitePath,
		Tipo:        tipoLabel,
		OriginalURL: entry.OriginalURL,
		Body:        template.HTML(bodyHTML),
	}

	dir := outputPath[:strings.LastIndex(outputPath, "/")]
	os.MkdirAll(dir, 0755)

	f, err := os.Create(outputPath)
	if err != nil {
		return err
	}
	defer f.Close()

	return tmpl.Execute(f, data)
}
```

- [ ] **Step 2: Verify build**

Run: `cd sitegen && go build -o ../sitegen-bin . && echo "OK"`
Expected: OK

- [ ] **Step 3: Commit**

```bash
git add sitegen/template.go
git commit -m "feat: HTML template with ProcStudio branding and schema.org markup"
```

---

### Task 4: Sitemap, robots.txt, llms.txt generators

**Files:**
- Create: `sitegen/robots.go`
- Create: `sitegen/sitemap.go`

- [ ] **Step 1: Create robots.go**

```go
// sitegen/robots.go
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
```

- [ ] **Step 2: Create sitemap.go**

```go
// sitegen/sitemap.go
package main

import (
	"fmt"
	"os"
	"strings"
	"time"
)

const sitemapHeader = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">`

const sitemapFooter = `</urlset>`

func GenerateSitemap(entries []SiteEntry, outputDir string) error {
	var sb strings.Builder
	sb.WriteString(sitemapHeader)
	sb.WriteString("\n")

	today := time.Now().Format("2006-01-02")

	// Homepage
	sb.WriteString(fmt.Sprintf("  <url>\n    <loc>https://planalto.ia.com.br/</loc>\n    <lastmod>%s</lastmod>\n    <priority>1.0</priority>\n  </url>\n", today))

	for _, e := range entries {
		sb.WriteString(fmt.Sprintf("  <url>\n    <loc>https://planalto.ia.com.br%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n", e.SitePath, today))
	}

	sb.WriteString(sitemapFooter)

	return os.WriteFile(outputDir+"/sitemap.xml", []byte(sb.String()), 0644)
}
```

- [ ] **Step 3: Verify build**

Run: `cd sitegen && go build -o ../sitegen-bin . && echo "OK"`
Expected: OK

- [ ] **Step 4: Commit**

```bash
git add sitegen/robots.go sitegen/sitemap.go
git commit -m "feat: robots.txt, llms.txt, and sitemap.xml generators"
```

---

### Task 5: Index/homepage generator

**Files:**
- Create: `sitegen/index.go`

- [ ] **Step 1: Create index.go**

```go
// sitegen/index.go
package main

import (
	"fmt"
	"os"
	"strings"
)

func GenerateHomepage(entries []SiteEntry, outputDir string) error {
	// Count by tipo
	counts := make(map[string]int)
	for _, e := range entries {
		counts[e.Tipo]++
	}

	categories := []struct {
		tipo  string
		label string
	}{
		{"leis_ordinarias", "Leis Ordinárias"},
		{"leis_complementares", "Leis Complementares"},
		{"decretos", "Decretos"},
		{"decretos_nao_numerados", "Decretos não numerados"},
		{"medidas_provisorias", "Medidas Provisórias"},
		{"decretos_leis", "Decretos-Leis"},
		{"codigos", "Códigos"},
		{"estatutos", "Estatutos"},
		{"leis_delegadas", "Leis Delegadas"},
		{"pecs", "PECs / Emendas Constitucionais"},
	}

	var catHTML strings.Builder
	total := 0
	for _, c := range categories {
		n := counts[c.tipo]
		total += n
		catHTML.WriteString(fmt.Sprintf("        <li><strong>%s</strong>: %d documentos</li>\n", c.label, n))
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
```

- [ ] **Step 2: Verify build**

Run: `cd sitegen && go build -o ../sitegen-bin . && echo "OK"`
Expected: OK

- [ ] **Step 3: Commit**

```bash
git add sitegen/index.go
git commit -m "feat: homepage generator with category counts"
```

---

### Task 5b: Category and year listing pages

**Files:**
- Create: `sitegen/catalog.go`

Generates navigation pages that mirror the Planalto structure:
- `/leis-ordinarias/` → list of years (2026, 2025, ..., Anteriores a 1960)
- `/leis-ordinarias/2026/` → list of all leis from 2026 with links to the actual law pages
- `/codigos/` → list of the 14 codes
- Same pattern for all categories

- [ ] **Step 1: Create catalog.go**

```go
// sitegen/catalog.go
package main

import (
	"fmt"
	"os"
	"sort"
	"strings"
)

type CatalogCategory struct {
	Slug     string // leis-ordinarias, decretos, etc.
	Label    string // Leis Ordinárias, Decretos, etc.
	Tipo     string // matches SiteEntry.Tipo
	Periodos map[string][]SiteEntry
}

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
	// Sort periods descending (newest first)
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
```

- [ ] **Step 2: Verify build**

Run: `cd sitegen && go build -o ../sitegen-bin . && echo "OK"`
Expected: OK

- [ ] **Step 3: Commit**

```bash
git add sitegen/catalog.go
git commit -m "feat: category and year listing pages (catalog navigation)"
```

---

### Task 6: Wire up main.go to orchestrate everything

**Files:**
- Modify: `sitegen/main.go`

- [ ] **Step 1: Update main.go to orchestrate full site generation**

Replace the skeleton `run()` with:

```go
// sitegen/main.go
package main

import (
	"fmt"
	"os"
	"path/filepath"
	"sync"
	"sync/atomic"
	"time"
)

const (
	downloadsDir = "downloads"
	outputDir    = "site"
	staticDir    = "static"
	workers      = 8
)

func main() {
	if err := run(); err != nil {
		fmt.Fprintf(os.Stderr, "erro: %v\n", err)
		os.Exit(1)
	}
}

func run() error {
	start := time.Now()

	// 1. Build site entries from JSON mappings
	fmt.Println("Mapeando legislação...")
	entries, err := BuildSiteEntries(downloadsDir)
	if err != nil {
		return fmt.Errorf("erro ao mapear: %w", err)
	}
	fmt.Printf("Total: %d entradas mapeadas\n", len(entries))

	// Count entries with local HTML
	withHTML := 0
	for _, e := range entries {
		if e.LocalHTML != "" {
			withHTML++
		}
	}
	fmt.Printf("Com HTML local: %d | Sem HTML: %d\n", withHTML, len(entries)-withHTML)

	// 2. Create output directory
	os.MkdirAll(outputDir, 0755)

	// 3. Copy static assets
	fmt.Println("Copiando assets estáticos...")
	if err := copyFile(filepath.Join(staticDir, "style.css"), filepath.Join(outputDir, "style.css")); err != nil {
		fmt.Fprintf(os.Stderr, "aviso: CSS não encontrado: %v\n", err)
	}

	// 4. Generate legislation pages (parallel)
	fmt.Println("Gerando páginas de legislação...")
	var generated atomic.Int64
	var failed atomic.Int64

	jobCh := make(chan SiteEntry, workers*2)
	var wg sync.WaitGroup

	for i := 0; i < workers; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for entry := range jobCh {
				outPath := filepath.Join(outputDir, entry.SitePath)
				if err := RenderPage(entry, outPath); err != nil {
					failed.Add(1)
				} else {
					generated.Add(1)
				}

				done := generated.Load() + failed.Load()
				if done%1000 == 0 {
					fmt.Printf("\r  [%d/%d] geradas...", done, len(entries))
				}
			}
		}()
	}

	for _, e := range entries {
		jobCh <- e
	}
	close(jobCh)
	wg.Wait()

	fmt.Printf("\r  Páginas: %d geradas | %d erros\n", generated.Load(), failed.Load())

	// 5. Generate auxiliary files
	fmt.Println("Gerando robots.txt...")
	GenerateRobotsTxt(outputDir)

	fmt.Println("Gerando llms.txt...")
	GenerateLlmsTxt(outputDir)

	fmt.Println("Gerando sitemap.xml...")
	GenerateSitemap(entries, outputDir)

	fmt.Println("Gerando index.html...")
	GenerateHomepage(entries, outputDir)

	fmt.Println("Gerando páginas de catálogo (categorias/anos)...")
	GenerateCatalogPages(entries, outputDir)

	fmt.Printf("\nSite gerado em %s/ (%s)\n", outputDir, time.Since(start).Truncate(time.Millisecond))
	return nil
}

func copyFile(src, dst string) error {
	data, err := os.ReadFile(src)
	if err != nil {
		return err
	}
	return os.WriteFile(dst, data, 0644)
}
```

- [ ] **Step 2: Build and run**

Run: `cd sitegen && go build -o ../sitegen-bin . && cd .. && ./sitegen-bin`
Expected: Full site generation output, `site/` directory created with ~68k HTML files + robots.txt + llms.txt + sitemap.xml + index.html

- [ ] **Step 3: Verify output**

Run: `ls site/robots.txt site/llms.txt site/sitemap.xml site/index.html && find site/ccivil_03 -name "*.htm" | wc -l`
Expected: All files exist, ~68k .htm files

- [ ] **Step 4: Commit**

```bash
git add sitegen/main.go
git commit -m "feat: wire up site generator — full static site build"
```

---

## Chunk 2: Deployment Setup

### Task 7: .gitignore and Cloudflare Pages config

**Files:**
- Modify: `.gitignore`

- [ ] **Step 1: Update .gitignore to exclude site/ output**

Add to `.gitignore`:
```
# Generated site (built by CI)
site/

# Binaries
sitegen-bin
```

- [ ] **Step 2: Commit**

```bash
git add .gitignore
git commit -m "chore: gitignore site output and sitegen binary"
```

---

### Task 8: GitHub Actions workflow for build

**Files:**
- Create: `.github/workflows/build-site.yml`

Note: This workflow builds the site from the downloaded HTMLs. The actual Cloudflare Pages deployment will be configured manually in the Cloudflare dashboard (connect to GitHub repo, set build command). This workflow ensures the build works in CI.

- [ ] **Step 1: Create build workflow**

```yaml
# .github/workflows/build-site.yml
name: Build Static Site

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          lfs: true

      - uses: actions/setup-go@v5
        with:
          go-version: '1.22'

      - name: Build sitegen
        run: cd sitegen && go build -o ../sitegen-bin .

      - name: Generate site
        run: ./sitegen-bin

      - name: Verify output
        run: |
          test -f site/index.html
          test -f site/robots.txt
          test -f site/llms.txt
          test -f site/sitemap.xml
          echo "Site files: $(find site -name '*.htm' -o -name '*.html' | wc -l)"

      - name: Upload artifact
        uses: actions/upload-pages-artifact@v3
        with:
          path: site/
```

- [ ] **Step 2: Commit**

```bash
mkdir -p .github/workflows
git add .github/workflows/build-site.yml
git commit -m "ci: GitHub Actions workflow to build static site"
```

---

### Task 9: Final integration test

- [ ] **Step 1: Full build from scratch**

Run: `rm -rf site/ && cd sitegen && go build -o ../sitegen-bin . && cd .. && ./sitegen-bin`

- [ ] **Step 2: Verify key files**

Run:
```bash
echo "=== Homepage ===" && head -5 site/index.html
echo "=== Robots ===" && head -10 site/robots.txt
echo "=== LLMs ===" && head -5 site/llms.txt
echo "=== Sitemap entries ===" && grep -c "<url>" site/sitemap.xml
echo "=== Sample lei ===" && head -20 site/ccivil_03/_ato2023-2026/2026/lei/L15356.htm 2>/dev/null || echo "path may vary"
echo "=== Total pages ===" && find site/ -name "*.htm" -o -name "*.html" | wc -l
```

Expected: All files present, sitemap has ~68k entries, sample lei has ProcStudio branding in header/footer.

- [ ] **Step 3: Final commit and push**

```bash
git add -A
git commit -m "feat: Fase 1 complete — static site generator for planalto.ia.com.br"
git push
```
