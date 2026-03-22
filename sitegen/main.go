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
