package main

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"strings"
	"time"

	"github.com/chromedp/chromedp"
	"golang.org/x/net/html"
)

const (
	baseURL   = "https://www.planalto.gov.br"
	outputDir = "downloads"
)

// Legislacao representa um item de legislação genérico
type Legislacao struct {
	Numero string `json:"numero"`
	Data   string `json:"data,omitempty"`
	URL    string `json:"url"`
	Titulo string `json:"titulo"`
	Ementa string `json:"ementa,omitempty"`
}

// Pagina representa uma subpágina (ano ou período)
type Pagina struct {
	Periodo string       `json:"periodo"`
	URL     string       `json:"url"`
	Itens   []Legislacao `json:"itens"`
}

// Categoria define uma categoria legislativa e como fazer scraping
type Categoria struct {
	Nome           string // nome para o arquivo de saída
	Label          string // label para exibição
	IndexURL       string // URL da página índice
	Tipo           string // "paginado" (com subpáginas de anos) ou "direto" (tudo numa página)
	SubpagKeyword  string // keyword para identificar subpáginas no href
	LinkFilter     func(href, text string) bool
	TextNormalizer func(text string) string
	ExtrairEmenta  bool // se deve extrair ementa (para tabelas como leis delegadas)
}

func main() {
	if err := os.MkdirAll(outputDir, 0755); err != nil {
		fmt.Fprintf(os.Stderr, "Erro ao criar diretório: %v\n", err)
		os.Exit(1)
	}

	categorias := definirCategorias()

	// Baixar códigos via HTTP direto (domínio principal)
	fmt.Println("=== Baixando Códigos (HTTP direto) ===")
	baixarCodigos()

	// Chrome headless para o restante
	fmt.Println("\n=== Iniciando Chrome headless ===")
	opts := append(chromedp.DefaultExecAllocatorOptions[:],
		chromedp.Flag("headless", true),
		chromedp.Flag("disable-gpu", true),
		chromedp.Flag("no-sandbox", true),
		chromedp.UserAgent("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"),
	)

	allocCtx, allocCancel := chromedp.NewExecAllocator(context.Background(), opts...)
	defer allocCancel()

	browserCtx, browserCancel := chromedp.NewContext(allocCtx)
	defer browserCancel()

	// Processar cada categoria
	resumoGeral := make(map[string]int)

	for _, cat := range categorias {
		total := processarCategoria(browserCtx, cat)
		resumoGeral[cat.Label] = total
	}

	// Resumo final
	fmt.Println("\n========================================")
	fmt.Println("RESUMO GERAL")
	fmt.Println("========================================")
	totalGeral := 0
	for _, cat := range categorias {
		n := resumoGeral[cat.Label]
		fmt.Printf("  %-30s %d itens\n", cat.Label, n)
		totalGeral += n
	}
	fmt.Printf("  %-30s %d itens\n", "TOTAL", totalGeral)
}

func definirCategorias() []Categoria {
	// Filtro genérico para links de lei
	filtroLei := func(href, text string) bool {
		lower := strings.ToLower(href)
		if !strings.Contains(lower, "planalto.gov.br") {
			return false
		}
		return strings.Contains(lower, "/lei/l") || strings.Contains(lower, "/leis/")
	}

	filtroLeiTexto := func(href, text string) bool {
		if !filtroLei(href, text) {
			return false
		}
		return strings.HasPrefix(text, "Lei n") || isNumericStart(text)
	}

	// Filtro para leis complementares (padrão Lcp)
	filtroLCP := func(href, text string) bool {
		lower := strings.ToLower(href)
		if !strings.Contains(lower, "planalto.gov.br") {
			return false
		}
		return strings.Contains(lower, "/lcp/") || strings.Contains(lower, "/lcp") ||
			(strings.Contains(lower, "/leis/") && strings.Contains(lower, "lcp"))
	}

	// Filtro para leis delegadas
	filtroLDL := func(href, text string) bool {
		lower := strings.ToLower(href)
		return strings.Contains(lower, "planalto.gov.br") && strings.Contains(lower, "/ldl/")
	}

	// Filtro para decretos
	filtroDecreto := func(href, text string) bool {
		lower := strings.ToLower(href)
		if !strings.Contains(lower, "planalto.gov.br") {
			return false
		}
		return strings.Contains(lower, "/decreto/d") || strings.Contains(lower, "/decreto/") ||
			(strings.Contains(lower, "_ato") && strings.Contains(lower, "/decreto/"))
	}

	filtroDecretoTexto := func(href, text string) bool {
		if !filtroDecreto(href, text) {
			return false
		}
		return strings.HasPrefix(text, "Decreto n") || strings.HasPrefix(text, "Decreto ") || isNumericStart(text)
	}

	// Filtro para decretos-leis
	filtroDL := func(href, text string) bool {
		lower := strings.ToLower(href)
		if !strings.Contains(lower, "planalto.gov.br") {
			return false
		}
		return strings.Contains(lower, "/del") || strings.Contains(lower, "/decreto-lei/")
	}

	// Filtro para decretos não numerados
	filtroDNN := func(href, text string) bool {
		lower := strings.ToLower(href)
		if !strings.Contains(lower, "planalto.gov.br") {
			return false
		}
		return strings.Contains(lower, "/dsn/") || strings.Contains(lower, "/dnn/") ||
			(strings.Contains(lower, "_ato") && strings.Contains(lower, "/decreto/"))
	}

	filtroDNNTexto := func(href, text string) bool {
		if !filtroDNN(href, text) {
			return false
		}
		return strings.HasPrefix(text, "Decreto de") || strings.HasPrefix(text, "Decreto,") ||
			strings.HasPrefix(text, "DECRETO") || isNumericStart(text)
	}

	// Filtro para medidas provisórias
	filtroMP := func(href, text string) bool {
		lower := strings.ToLower(href)
		if !strings.Contains(lower, "planalto.gov.br") {
			return false
		}
		return strings.Contains(lower, "/mpv/") || strings.Contains(lower, "/mpv")
	}

	normalLei := func(text string) string {
		if isNumericStart(text) {
			return "Lei nº " + text
		}
		return text
	}

	normalDecreto := func(text string) string {
		if isNumericStart(text) {
			return "Decreto nº " + text
		}
		return text
	}

	return []Categoria{
		{
			Nome:           "leis_ordinarias",
			Label:          "Leis Ordinárias",
			IndexURL:       "https://www4.planalto.gov.br/legislacao/portal-legis/legislacao-1/leis-ordinarias",
			Tipo:           "paginado",
			SubpagKeyword:  "leis-ordinarias",
			LinkFilter:     filtroLeiTexto,
			TextNormalizer: normalLei,
		},
		{
			Nome:          "leis_complementares",
			Label:         "Leis Complementares",
			IndexURL:      "https://www4.planalto.gov.br/legislacao/portal-legis/legislacao-1/leis-complementares-1/todas-as-leis-complementares-1",
			Tipo:          "direto",
			LinkFilter:    filtroLCP,
			ExtrairEmenta: true,
		},
		{
			Nome:          "leis_delegadas",
			Label:         "Leis Delegadas",
			IndexURL:      "https://www4.planalto.gov.br/legislacao/portal-legis/legislacao-1/leis-delegadas-1",
			Tipo:          "direto",
			LinkFilter:    filtroLDL,
			ExtrairEmenta: true,
		},
		{
			Nome:      "estatutos",
			Label:     "Estatutos",
			IndexURL:  "https://www4.planalto.gov.br/legislacao/portal-legis/legislacao-1/estatutos",
			Tipo:      "direto_titulos",
			LinkFilter: func(href, text string) bool {
				lower := strings.ToLower(href)
				return strings.Contains(lower, "planalto.gov.br") &&
					(strings.Contains(lower, "/leis/") || strings.Contains(lower, "/lei/") ||
						strings.Contains(lower, "/decreto/") || strings.Contains(lower, "/decreto-lei/") ||
						strings.Contains(lower, "/_ato"))
			},
		},
		{
			Nome:           "decretos",
			Label:          "Decretos",
			IndexURL:       "https://www4.planalto.gov.br/legislacao/portal-legis/legislacao-1/decretos1/decretos-1",
			Tipo:           "paginado",
			SubpagKeyword:  "decretos",
			LinkFilter:     filtroDecretoTexto,
			TextNormalizer: normalDecreto,
		},
		{
			Nome:          "decretos_leis",
			Label:         "Decretos-Leis",
			IndexURL:      "https://www4.planalto.gov.br/legislacao/portal-legis/legislacao-1/decretos-leis/decretos-leis-1",
			Tipo:          "paginado",
			SubpagKeyword: "decretos-leis",
			LinkFilter:    filtroDL,
		},
		{
			Nome:           "decretos_nao_numerados",
			Label:          "Decretos não numerados",
			IndexURL:       "https://www4.planalto.gov.br/legislacao/portal-legis/legislacao-1/decretos-nao-numerados1/decretos-nao-numerados-1",
			Tipo:           "paginado",
			SubpagKeyword:  "decretos-nao-numerados",
			LinkFilter:     filtroDNNTexto,
			TextNormalizer: normalDecreto,
		},
		{
			Nome:     "pecs",
			Label:    "PECs / Emendas Constitucionais",
			IndexURL: "https://www4.planalto.gov.br/legislacao/portal-legis/legislacao-1/propostas-de-emenda-a-constituicao-m/apresentacao",
			Tipo:     "pec_especial",
			LinkFilter: func(href, text string) bool {
				lower := strings.ToLower(href)
				return strings.Contains(lower, "planalto.gov.br") &&
					(strings.Contains(lower, "/pec/") || strings.Contains(lower, "emenda_constitucional"))
			},
		},
		{
			Nome:          "medidas_provisorias",
			Label:         "Medidas Provisórias",
			IndexURL:      "https://www4.planalto.gov.br/legislacao/portal-legis/legislacao-1/medidas-provisorias",
			Tipo:          "paginado",
			SubpagKeyword: "medidas-provisorias",
			LinkFilter:    filtroMP,
		},
	}
}

func processarCategoria(browserCtx context.Context, cat Categoria) int {
	fmt.Printf("\n\n========================================\n")
	fmt.Printf("=== %s ===\n", cat.Label)
	fmt.Printf("========================================\n")

	switch cat.Tipo {
	case "direto", "direto_titulos":
		return processarDireto(browserCtx, cat)
	case "paginado":
		return processarPaginado(browserCtx, cat)
	case "pec_especial":
		return processarPECs(browserCtx, cat)
	default:
		fmt.Printf("Tipo desconhecido: %s\n", cat.Tipo)
		return 0
	}
}

func processarDireto(browserCtx context.Context, cat Categoria) int {
	fmt.Printf("Buscando página: %s\n", cat.IndexURL)

	pageHTML, err := fetchPageChrome(browserCtx, cat.IndexURL)
	if err != nil {
		fmt.Fprintf(os.Stderr, "ERRO: %v\n", err)
		return 0
	}

	doc, err := html.Parse(strings.NewReader(pageHTML))
	if err != nil {
		fmt.Fprintf(os.Stderr, "ERRO parse: %v\n", err)
		return 0
	}

	var itens []Legislacao

	if cat.Tipo == "direto_titulos" {
		// Para estatutos/códigos: usar o atributo title do link
		itens = extrairPorTitulo(doc, cat)
	} else if cat.ExtrairEmenta {
		// Para leis delegadas e complementares: extrair da tabela ou do contexto
		itens = extrairComEmenta(doc, cat)
	} else {
		itens = extrairGenerica(doc, cat)
	}

	fmt.Printf("Encontrados: %d itens\n", len(itens))

	resultado := []Pagina{{
		Periodo: "todos",
		URL:     cat.IndexURL,
		Itens:   itens,
	}}

	salvarJSON(cat.Nome, resultado)
	return len(itens)
}

func processarPaginado(browserCtx context.Context, cat Categoria) int {
	// 1. Buscar índice e extrair URLs de subpáginas
	fmt.Printf("Buscando índice: %s\n", cat.IndexURL)

	pageHTML, err := fetchPageChrome(browserCtx, cat.IndexURL)
	if err != nil {
		fmt.Fprintf(os.Stderr, "ERRO: %v\n", err)
		return 0
	}

	doc, err := html.Parse(strings.NewReader(pageHTML))
	if err != nil {
		fmt.Fprintf(os.Stderr, "ERRO parse: %v\n", err)
		return 0
	}

	subpaginas := extrairSubpaginas(doc, cat)
	fmt.Printf("Encontradas %d subpáginas\n", len(subpaginas))

	// Se não encontrou subpáginas, tentar extrair diretamente da página índice
	if len(subpaginas) == 0 {
		fmt.Println("Sem subpáginas, extraindo diretamente...")
		itens := extrairGenerica(doc, cat)
		fmt.Printf("Encontrados: %d itens diretamente\n", len(itens))

		resultado := []Pagina{{
			Periodo: "todos",
			URL:     cat.IndexURL,
			Itens:   itens,
		}}
		salvarJSON(cat.Nome, resultado)
		return len(itens)
	}

	// 2. Iterar por cada subpágina
	var todasPaginas []Pagina
	totalItens := 0

	for i, sub := range subpaginas {
		fmt.Printf("[%d/%d] %s\n", i+1, len(subpaginas), sub.Periodo)

		subHTML, err := fetchPageChrome(browserCtx, sub.URL)
		if err != nil {
			fmt.Fprintf(os.Stderr, "  ERRO: %v\n", err)
			todasPaginas = append(todasPaginas, sub)
			continue
		}

		subDoc, err := html.Parse(strings.NewReader(subHTML))
		if err != nil {
			fmt.Fprintf(os.Stderr, "  ERRO parse: %v\n", err)
			todasPaginas = append(todasPaginas, sub)
			continue
		}

		itens := extrairGenerica(subDoc, cat)
		sub.Itens = itens
		fmt.Printf("  -> %d itens\n", len(itens))

		totalItens += len(itens)
		todasPaginas = append(todasPaginas, sub)

		if i < len(subpaginas)-1 {
			time.Sleep(2 * time.Second)
		}
	}

	fmt.Printf("TOTAL %s: %d itens em %d páginas\n", cat.Label, totalItens, len(todasPaginas))
	salvarJSON(cat.Nome, todasPaginas)
	return totalItens
}

func extrairSubpaginas(doc *html.Node, cat Categoria) []Pagina {
	var paginas []Pagina

	var walk func(*html.Node)
	walk = func(n *html.Node) {
		if n.Type == html.ElementNode && n.Data == "a" {
			href := getAttr(n, "href")
			class := getAttr(n, "class")

			if strings.Contains(class, "internal-link") &&
				strings.Contains(href, cat.SubpagKeyword) &&
				href != cat.IndexURL &&
				!strings.HasSuffix(href, "/"+cat.SubpagKeyword) {

				text := cleanText(getTextContent(n))
				if text != "" {
					isDup := false
					for _, p := range paginas {
						if p.URL == href {
							isDup = true
							break
						}
					}
					if !isDup {
						paginas = append(paginas, Pagina{
							Periodo: text,
							URL:     href,
						})
					}
				}
			}
		}
		for c := n.FirstChild; c != nil; c = c.NextSibling {
			walk(c)
		}
	}
	walk(doc)

	return paginas
}

// extrairGenerica extrai links usando o filtro da categoria
func extrairGenerica(doc *html.Node, cat Categoria) []Legislacao {
	var itens []Legislacao

	var walk func(*html.Node)
	walk = func(n *html.Node) {
		if n.Type == html.ElementNode && n.Data == "a" {
			href := getAttr(n, "href")
			if href == "" {
				goto children
			}

			{
				text := cleanText(getTextContent(n))
				if text == "" {
					goto children
				}

				if cat.LinkFilter(href, text) {
					titulo := text
					if cat.TextNormalizer != nil {
						titulo = cat.TextNormalizer(text)
					}

					lei := Legislacao{
						Titulo: titulo,
						URL:    normalizeURL(href),
					}

					parts := strings.SplitN(titulo, ",", 2)
					if len(parts) >= 1 {
						lei.Numero = strings.TrimSpace(parts[0])
					}
					if len(parts) >= 2 {
						lei.Data = strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(parts[1]), "de "))
					}

					itens = append(itens, lei)
				}
			}
		}
	children:
		for c := n.FirstChild; c != nil; c = c.NextSibling {
			walk(c)
		}
	}
	walk(doc)

	return itens
}

// extrairPorTitulo extrai itens usando o atributo title dos links (para Códigos e Estatutos)
func extrairPorTitulo(doc *html.Node, cat Categoria) []Legislacao {
	var itens []Legislacao
	seen := make(map[string]bool)

	var walk func(*html.Node)
	walk = func(n *html.Node) {
		if n.Type == html.ElementNode && n.Data == "a" {
			href := getAttr(n, "href")
			title := getAttr(n, "title")

			if href != "" && title != "" && cat.LinkFilter(href, title) {
				url := normalizeURL(href)
				if !seen[url] {
					seen[url] = true
					itens = append(itens, Legislacao{
						Titulo: title,
						URL:    url,
					})
				}
			}
		}
		for c := n.FirstChild; c != nil; c = c.NextSibling {
			walk(c)
		}
	}
	walk(doc)

	return itens
}

// extrairComEmenta extrai de tabelas (leis delegadas) ou de listas com ementa
func extrairComEmenta(doc *html.Node, cat Categoria) []Legislacao {
	var itens []Legislacao

	var walk func(*html.Node)
	walk = func(n *html.Node) {
		if n.Type == html.ElementNode && n.Data == "a" {
			href := getAttr(n, "href")
			if href == "" {
				goto children
			}

			{
				text := cleanText(getTextContent(n))
				if text == "" {
					goto children
				}

				if cat.LinkFilter(href, text) {
					lei := Legislacao{
						Titulo: text,
						URL:    normalizeURL(href),
					}

					parts := strings.SplitN(text, ",", 2)
					if len(parts) >= 1 {
						lei.Numero = strings.TrimSpace(parts[0])
					}
					if len(parts) >= 2 {
						lei.Data = strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(parts[1]), "de "))
					}

					// Tentar pegar ementa do próximo <td> (se em tabela)
					if n.Parent != nil && n.Parent.Data == "td" {
						nextTD := nextSiblingElement(n.Parent, "td")
						if nextTD != nil {
							lei.Ementa = cleanText(getTextContent(nextTD))
						}
					}

					itens = append(itens, lei)
				}
			}
		}
	children:
		for c := n.FirstChild; c != nil; c = c.NextSibling {
			walk(c)
		}
	}
	walk(doc)

	return itens
}

// processarPECs extrai links das páginas de PECs/Emendas Constitucionais
// A página índice tem links de anos que apontam para www.planalto.gov.br (HTTP direto)
// e alguns para www4 (chrome). Cada página de ano lista as emendas.
func processarPECs(browserCtx context.Context, cat Categoria) int {
	fmt.Printf("Buscando índice PECs: %s\n", cat.IndexURL)

	pageHTML, err := fetchPageChrome(browserCtx, cat.IndexURL)
	if err != nil {
		fmt.Fprintf(os.Stderr, "ERRO: %v\n", err)
		return 0
	}

	doc, err := html.Parse(strings.NewReader(pageHTML))
	if err != nil {
		fmt.Fprintf(os.Stderr, "ERRO parse: %v\n", err)
		return 0
	}

	// Extrair links de anos (tanto external-link quanto internal-link)
	type anoLink struct {
		ano string
		url string
	}
	var anos []anoLink
	seen := make(map[string]bool)

	var walk func(*html.Node)
	walk = func(n *html.Node) {
		if n.Type == html.ElementNode && n.Data == "a" {
			href := getAttr(n, "href")
			text := cleanText(getTextContent(n))
			lower := strings.ToLower(href)

			if text != "" && href != "" &&
				(strings.Contains(lower, "/pec/") || strings.Contains(lower, "emenda_constitucional") || strings.Contains(lower, "pec-20")) &&
				!seen[href] {
				seen[href] = true
				anos = append(anos, anoLink{ano: text, url: href})
			}
		}
		for c := n.FirstChild; c != nil; c = c.NextSibling {
			walk(c)
		}
	}
	walk(doc)

	fmt.Printf("Encontradas %d páginas de anos PEC\n", len(anos))

	client := &http.Client{Timeout: 30 * time.Second}
	var todasPaginas []Pagina
	totalItens := 0

	for i, a := range anos {
		fmt.Printf("[%d/%d] PEC %s\n", i+1, len(anos), a.ano)

		var anoHTML string
		if strings.Contains(a.url, "www4.planalto") {
			// Precisa chrome
			anoHTML, err = fetchPageChrome(browserCtx, a.url)
		} else {
			// HTTP direto (domínio principal)
			anoHTML, err = fetchPageHTTP(client, a.url)
		}

		if err != nil {
			fmt.Fprintf(os.Stderr, "  ERRO: %v\n", err)
			todasPaginas = append(todasPaginas, Pagina{Periodo: a.ano, URL: a.url})
			continue
		}

		anoDoc, err := html.Parse(strings.NewReader(anoHTML))
		if err != nil {
			fmt.Fprintf(os.Stderr, "  ERRO parse: %v\n", err)
			continue
		}

		// Extrair PECs e Emendas da página de ano
		// Base URL para resolver links relativos
		pecBaseURL := a.url
		if idx := strings.LastIndex(pecBaseURL, "/"); idx > 0 {
			pecBaseURL = pecBaseURL[:idx+1]
		}

		var itens []Legislacao
		var walkEmendas func(*html.Node)
		walkEmendas = func(n *html.Node) {
			if n.Type == html.ElementNode && n.Data == "a" {
				href := getAttr(n, "href")
				text := cleanText(getTextContent(n))

				if href == "" || text == "" {
					goto pecChildren
				}

				// Capturar PECs (links relativos como PEC-140.htm ou absolutos)
				if strings.HasPrefix(text, "PEC ") || strings.HasPrefix(text, "Emenda Constitucional") ||
					strings.Contains(strings.ToLower(href), "/emc/") {

					// Resolver URL relativa
					fullURL := href
					if !strings.HasPrefix(href, "http") {
						fullURL = pecBaseURL + href
					}

					// Extrair ementa do próximo <td>
					ementa := ""
					if n.Parent != nil {
						td := n.Parent
						for td != nil && td.Data != "td" {
							td = td.Parent
						}
						if td != nil {
							nextTD := nextSiblingElement(td, "td")
							if nextTD != nil {
								ementa = cleanText(getTextContent(nextTD))
							}
						}
					}

					lei := Legislacao{
						Titulo: text,
						URL:    fullURL,
						Numero: text,
						Ementa: ementa,
					}
					itens = append(itens, lei)
				}
			}
		pecChildren:
			for c := n.FirstChild; c != nil; c = c.NextSibling {
				walkEmendas(c)
			}
		}
		walkEmendas(anoDoc)

		fmt.Printf("  -> %d emendas\n", len(itens))
		totalItens += len(itens)
		todasPaginas = append(todasPaginas, Pagina{Periodo: a.ano, URL: a.url, Itens: itens})

		if i < len(anos)-1 {
			time.Sleep(1 * time.Second)
		}
	}

	fmt.Printf("TOTAL PECs: %d emendas em %d páginas\n", totalItens, len(todasPaginas))
	salvarJSON(cat.Nome, todasPaginas)
	return totalItens
}

func fetchPageHTTP(client *http.Client, url string) (string, error) {
	req, err := http.NewRequest("GET", url, nil)
	if err != nil {
		return "", err
	}
	req.Header.Set("User-Agent", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
	req.Header.Set("Accept", "text/html,application/xhtml+xml")
	req.Header.Set("Accept-Language", "pt-BR,pt;q=0.9")

	resp, err := client.Do(req)
	if err != nil {
		return "", err
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return "", fmt.Errorf("status %d", resp.StatusCode)
	}

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		return "", err
	}
	return string(body), nil
}

func nextSiblingElement(n *html.Node, tag string) *html.Node {
	for s := n.NextSibling; s != nil; s = s.NextSibling {
		if s.Type == html.ElementNode && s.Data == tag {
			return s
		}
	}
	return nil
}

// -------- Códigos (HTTP direto) --------

type Codigo struct {
	Nome string `json:"nome"`
	URL  string `json:"url"`
}

func baixarCodigos() {
	codigos := []Codigo{
		{"Código Civil", "http://www.planalto.gov.br/ccivil_03/Leis/2002/L10406.htm"},
		{"Código de Processo Civil (antigo)", "http://www.planalto.gov.br/ccivil_03/Leis/L5869.htm"},
		{"Novo Código de Processo Civil", "http://www.planalto.gov.br/ccivil_03/_ato2015-2018/2015/lei/L13105.htm"},
		{"Código Penal", "http://www.planalto.gov.br/CCIVIL_03/Decreto-Lei/Del2848.htm"},
		{"Código de Processo Penal", "http://www.planalto.gov.br/ccivil_03/Decreto-Lei/Del3689.htm"},
		{"Código Tributário Nacional", "http://www.planalto.gov.br/ccivil_03/Leis/L5172.htm"},
		{"CLT", "http://www.planalto.gov.br/ccivil_03/Decreto-Lei/Del5452.htm"},
		{"Código de Defesa do Consumidor", "http://www.planalto.gov.br/ccivil_03/Leis/L8078.htm"},
		{"Código de Trânsito Brasileiro", "http://www.planalto.gov.br/ccivil_03/Leis/L9503.htm"},
		{"Código Eleitoral", "http://www.planalto.gov.br/ccivil_03/Leis/L4737.htm"},
		{"Código Florestal", "http://www.planalto.gov.br/ccivil_03/_Ato2011-2014/2012/Lei/L12651.htm"},
		{"Código de Águas", "http://www.planalto.gov.br/ccivil_03/decreto/D24643.htm"},
		{"Código de Minas", "http://www.planalto.gov.br/ccivil_03/Decreto-Lei/Del0227.htm"},
		{"Código Penal Militar", "http://www.planalto.gov.br/ccivil_03/Decreto-Lei/Del1001.htm"},
	}

	os.MkdirAll(outputDir+"/codigos", 0755)
	client := &http.Client{Timeout: 30 * time.Second}

	for _, c := range codigos {
		safeName := strings.ReplaceAll(strings.ToLower(c.Nome), " ", "_")
		safeName = strings.ReplaceAll(safeName, "(", "")
		safeName = strings.ReplaceAll(safeName, ")", "")
		filepath := fmt.Sprintf("%s/codigos/%s.html", outputDir, safeName)

		if err := downloadPage(client, c.URL, filepath); err != nil {
			fmt.Fprintf(os.Stderr, "  ERRO %s: %v\n", c.Nome, err)
		} else {
			info, _ := os.Stat(filepath)
			fmt.Printf("  %s -> %d KB\n", c.Nome, info.Size()/1024)
		}
	}

	// Salvar índice dos códigos
	jsonData, _ := json.MarshalIndent(codigos, "", "  ")
	os.WriteFile(outputDir+"/codigos.json", jsonData, 0644)
	fmt.Printf("Índice salvo: %s/codigos.json (%d códigos)\n", outputDir, len(codigos))
}

// -------- Utilitários --------

func downloadPage(client *http.Client, url, filepath string) error {
	req, err := http.NewRequest("GET", url, nil)
	if err != nil {
		return err
	}
	req.Header.Set("User-Agent", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
	req.Header.Set("Accept", "text/html,application/xhtml+xml")
	req.Header.Set("Accept-Language", "pt-BR,pt;q=0.9")

	resp, err := client.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("status %d", resp.StatusCode)
	}

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		return err
	}
	return os.WriteFile(filepath, body, 0644)
}

func fetchPageChrome(ctx context.Context, url string) (string, error) {
	tabCtx, tabCancel := chromedp.NewContext(ctx)
	defer tabCancel()

	tabCtx, timeoutCancel := context.WithTimeout(tabCtx, 45*time.Second)
	defer timeoutCancel()

	var pageHTML string
	err := chromedp.Run(tabCtx,
		chromedp.Navigate(url),
		chromedp.Sleep(5*time.Second),
		chromedp.OuterHTML("html", &pageHTML),
	)
	if err != nil {
		return "", err
	}
	return pageHTML, nil
}

func salvarJSON(nome string, data any) {
	jsonData, err := json.MarshalIndent(data, "", "  ")
	if err != nil {
		fmt.Fprintf(os.Stderr, "Erro JSON %s: %v\n", nome, err)
		return
	}

	path := fmt.Sprintf("%s/%s.json", outputDir, nome)
	if err := os.WriteFile(path, jsonData, 0644); err != nil {
		fmt.Fprintf(os.Stderr, "Erro ao salvar %s: %v\n", path, err)
		return
	}
	fmt.Printf("Salvo: %s (%d KB)\n", path, len(jsonData)/1024)
}

func normalizeURL(href string) string {
	if strings.HasPrefix(href, "http") {
		return href
	}
	if strings.HasPrefix(href, "/") {
		return baseURL + href
	}
	return href
}

func getAttr(n *html.Node, key string) string {
	for _, attr := range n.Attr {
		if attr.Key == key {
			return attr.Val
		}
	}
	return ""
}

func getTextContent(n *html.Node) string {
	if n.Type == html.TextNode {
		return n.Data
	}
	var sb strings.Builder
	for c := n.FirstChild; c != nil; c = c.NextSibling {
		sb.WriteString(getTextContent(c))
	}
	return sb.String()
}

func cleanText(s string) string {
	return strings.Join(strings.Fields(s), " ")
}

func isNumericStart(s string) bool {
	return len(s) > 0 && s[0] >= '0' && s[0] <= '9'
}
