package main

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

const (
	baseDir     = "downloads"
	workers     = 5
	delayPerReq = 200 * time.Millisecond
)

type Legislacao struct {
	Numero string `json:"numero"`
	Data   string `json:"data,omitempty"`
	URL    string `json:"url"`
	Titulo string `json:"titulo"`
	Ementa string `json:"ementa,omitempty"`
}

type Pagina struct {
	Periodo string       `json:"periodo"`
	URL     string       `json:"url"`
	Itens   []Legislacao `json:"itens"`
}

type categoria struct {
	jsonFile  string
	outputDir string
	label     string
}

type downloadJob struct {
	url      string
	filepath string
}

func main() {
	cats := []categoria{
		{"leis_complementares.json", "leis_complementares_html", "Leis Complementares"},
		{"leis_delegadas.json", "leis_delegadas_html", "Leis Delegadas"},
		{"estatutos.json", "estatutos_html", "Estatutos"},
		{"decretos.json", "decretos_html", "Decretos"},
		{"decretos_leis.json", "decretos_leis_html", "Decretos-Leis"},
		{"decretos_nao_numerados.json", "decretos_nao_numerados_html", "Decretos não numerados"},
		{"pecs.json", "pecs_html", "PECs"},
		{"medidas_provisorias.json", "medidas_provisorias_html", "Medidas Provisórias"},
	}

	totalGeral := 0
	totalBytesGeral := int64(0)
	startGeral := time.Now()

	for _, cat := range cats {
		n, bytes := processarCategoria(cat)
		totalGeral += n
		totalBytesGeral += bytes
	}

	fmt.Printf("\n========================================\n")
	fmt.Printf("TOTAL GERAL: %d arquivos | %s | %s\n",
		totalGeral, humanBytes(totalBytesGeral), time.Since(startGeral).Truncate(time.Second))
}

func processarCategoria(cat categoria) (int, int64) {
	fmt.Printf("\n=== %s ===\n", cat.label)

	jsonPath := filepath.Join(baseDir, cat.jsonFile)
	data, err := os.ReadFile(jsonPath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Erro ao ler %s: %v\n", jsonPath, err)
		return 0, 0
	}

	var paginas []Pagina
	if err := json.Unmarshal(data, &paginas); err != nil {
		fmt.Fprintf(os.Stderr, "Erro JSON: %v\n", err)
		return 0, 0
	}

	outBase := filepath.Join(baseDir, cat.outputDir)

	// Preparar jobs
	var jobs []downloadJob
	seen := make(map[string]bool)

	for _, p := range paginas {
		dir := filepath.Join(outBase, sanitize(p.Periodo))
		os.MkdirAll(dir, 0755)

		for _, item := range p.Itens {
			url := item.URL
			if url == "" || seen[url] {
				continue
			}
			// Pular URLs que não são do planalto ou são relativas sem resolver
			if !strings.Contains(strings.ToLower(url), "planalto.gov.br") {
				continue
			}
			seen[url] = true

			filename := urlToFilename(url)
			fp := filepath.Join(dir, filename)
			jobs = append(jobs, downloadJob{url: url, filepath: fp})
		}
	}

	// Verificar já baixados
	var pending []downloadJob
	for _, j := range jobs {
		if info, err := os.Stat(j.filepath); err == nil && info.Size() > 0 {
			continue
		}
		pending = append(pending, j)
	}

	done := len(jobs) - len(pending)
	fmt.Printf("Total: %d | Já baixados: %d | Pendentes: %d\n", len(jobs), done, len(pending))

	if len(pending) == 0 {
		fmt.Println("Tudo já baixado!")
		return len(jobs), 0
	}

	// Download paralelo
	var (
		downloaded atomic.Int64
		failed     atomic.Int64
		totalBytes atomic.Int64
	)

	jobCh := make(chan downloadJob, workers*2)
	var wg sync.WaitGroup
	start := time.Now()

	for i := 0; i < workers; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			client := &http.Client{Timeout: 30 * time.Second}
			for job := range jobCh {
				n, err := downloadFile(client, job.url, job.filepath)
				if err != nil {
					failed.Add(1)
				} else {
					downloaded.Add(1)
					totalBytes.Add(int64(n))
				}

				d := downloaded.Load() + failed.Load()
				if d%200 == 0 || d == int64(len(pending)) {
					elapsed := time.Since(start)
					rate := float64(d) / elapsed.Seconds()
					remaining := float64(int64(len(pending))-d) / rate
					fmt.Printf("\r  [%d/%d] %.0f/s | %s | ~%s restante | %d erros   ",
						d, len(pending), rate,
						humanBytes(totalBytes.Load()),
						time.Duration(remaining*float64(time.Second)).Truncate(time.Second),
						failed.Load())
				}

				time.Sleep(delayPerReq)
			}
		}()
	}

	for _, j := range pending {
		jobCh <- j
	}
	close(jobCh)
	wg.Wait()

	fmt.Printf("\r  Concluído: %d baixados | %d erros | %s | %s\n",
		downloaded.Load(), failed.Load(),
		humanBytes(totalBytes.Load()),
		time.Since(start).Truncate(time.Second))

	return len(jobs), totalBytes.Load()
}

func downloadFile(client *http.Client, url, filepath string) (int, error) {
	req, err := http.NewRequest("GET", url, nil)
	if err != nil {
		return 0, err
	}
	req.Header.Set("User-Agent", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
	req.Header.Set("Accept", "text/html,application/xhtml+xml")
	req.Header.Set("Accept-Language", "pt-BR,pt;q=0.9")

	resp, err := client.Do(req)
	if err != nil {
		return 0, err
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return 0, fmt.Errorf("status %d", resp.StatusCode)
	}

	body, err := io.ReadAll(resp.Body)
	if err != nil {
		return 0, err
	}

	return len(body), os.WriteFile(filepath, body, 0644)
}

func sanitize(s string) string {
	s = strings.ReplaceAll(s, " ", "_")
	s = strings.ReplaceAll(s, "/", "_")
	var b strings.Builder
	for _, r := range s {
		if (r >= 'a' && r <= 'z') || (r >= 'A' && r <= 'Z') || (r >= '0' && r <= '9') || r == '_' || r == '-' {
			b.WriteRune(r)
		}
	}
	result := b.String()
	if result == "" {
		return "outros"
	}
	return result
}

func urlToFilename(url string) string {
	parts := strings.Split(url, "/")
	name := parts[len(parts)-1]
	if name == "" && len(parts) > 1 {
		name = parts[len(parts)-2]
	}
	if !strings.HasSuffix(name, ".htm") && !strings.HasSuffix(name, ".html") {
		name += ".html"
	}
	return name
}

func humanBytes(b int64) string {
	switch {
	case b >= 1<<30:
		return fmt.Sprintf("%.1f GB", float64(b)/(1<<30))
	case b >= 1<<20:
		return fmt.Sprintf("%.0f MB", float64(b)/(1<<20))
	case b >= 1<<10:
		return fmt.Sprintf("%.0f KB", float64(b)/(1<<10))
	default:
		return fmt.Sprintf("%d B", b)
	}
}
