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
