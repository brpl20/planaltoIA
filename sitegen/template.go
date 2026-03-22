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
