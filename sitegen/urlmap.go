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
	SitePath    string
	LocalHTML   string
	Titulo      string
	Tipo        string
	Periodo     string
}

// URLToSitePath extracts the path from an original planalto URL.
func URLToSitePath(originalURL string) (string, error) {
	u, err := url.Parse(originalURL)
	if err != nil {
		return "", err
	}
	p := u.Path
	if p == "" || p == "/" {
		return "", fmt.Errorf("empty path for URL: %s", originalURL)
	}
	if !strings.HasPrefix(p, "/") {
		p = "/" + p
	}
	return p, nil
}

// BuildFileIndex walks a directory tree once and builds a map of filename → full path.
func BuildFileIndex(dir string) map[string]string {
	index := make(map[string]string)
	filepath.Walk(dir, func(path string, info os.FileInfo, err error) error {
		if err != nil || info.IsDir() {
			return nil
		}
		// First match wins (don't overwrite)
		if _, exists := index[info.Name()]; !exists {
			index[info.Name()] = path
		}
		return nil
	})
	return index
}

// FindLocalHTML looks up a filename in a pre-built index.
func FindLocalHTML(originalURL string, fileIndex map[string]string) string {
	u, err := url.Parse(originalURL)
	if err != nil {
		return ""
	}
	filename := filepath.Base(u.Path)
	if filename == "" || filename == "." || filename == "/" {
		return ""
	}
	return fileIndex[filename]
}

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
func BuildSiteEntries(dlDir string) ([]SiteEntry, error) {
	var entries []SiteEntry
	seen := make(map[string]bool)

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
		jsonPath := filepath.Join(dlDir, cat.jsonFile)
		htmlDir := filepath.Join(dlDir, cat.htmlDir)

		pages, err := LoadPaginatedJSON(jsonPath)
		if err != nil {
			fmt.Fprintf(os.Stderr, "aviso: erro ao ler %s: %v\n", jsonPath, err)
			continue
		}

		// Build file index once per category
		fmt.Fprintf(os.Stderr, "  indexando %s...\n", cat.tipo)
		fileIndex := BuildFileIndex(htmlDir)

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

				localHTML := FindLocalHTML(item.URL, fileIndex)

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
	codigosJSON := filepath.Join(dlDir, "codigos.json")
	codigos, err := LoadCodigosJSON(codigosJSON)
	if err == nil {
		htmlDir := filepath.Join(dlDir, "codigos")
		fileIndex := BuildFileIndex(htmlDir)
		for _, c := range codigos {
			if c.URL == "" || seen[c.URL] {
				continue
			}
			seen[c.URL] = true

			sitePath, err := URLToSitePath(c.URL)
			if err != nil {
				continue
			}

			localHTML := FindLocalHTML(c.URL, fileIndex)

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
