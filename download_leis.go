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
	outputBase  = "downloads/leis_ordinarias_html"
	jsonFile    = "downloads/leis_ordinarias.json"
	workers     = 5
	delayPerReq = 200 * time.Millisecond
)

type Legislacao struct {
	Numero string `json:"numero"`
	Data   string `json:"data,omitempty"`
	URL    string `json:"url"`
	Titulo string `json:"titulo"`
}

type Pagina struct {
	Periodo string       `json:"periodo"`
	URL     string       `json:"url"`
	Itens   []Legislacao `json:"itens"`
}

type downloadJob struct {
	url      string
	filepath string
	titulo   string
}

func main() {
	// Ler JSON de mapeamento
	data, err := os.ReadFile(jsonFile)
	if err != nil {
		fmt.Fprintf(os.Stderr, "Erro ao ler %s: %v\n", jsonFile, err)
		os.Exit(1)
	}

	var paginas []Pagina
	if err := json.Unmarshal(data, &paginas); err != nil {
		fmt.Fprintf(os.Stderr, "Erro ao parsear JSON: %v\n", err)
		os.Exit(1)
	}

	// Preparar jobs
	var jobs []downloadJob
	seen := make(map[string]bool)

	for _, p := range paginas {
		dir := filepath.Join(outputBase, sanitize(p.Periodo))
		os.MkdirAll(dir, 0755)

		for _, lei := range p.Itens {
			if lei.URL == "" || seen[lei.URL] {
				continue
			}
			seen[lei.URL] = true

			filename := urlToFilename(lei.URL)
			fp := filepath.Join(dir, filename)

			jobs = append(jobs, downloadJob{
				url:      lei.URL,
				filepath: fp,
				titulo:   lei.Titulo,
			})
		}
	}

	fmt.Printf("Total: %d leis para baixar\n", len(jobs))

	// Verificar quais já foram baixadas
	var pending []downloadJob
	for _, j := range jobs {
		if info, err := os.Stat(j.filepath); err == nil && info.Size() > 0 {
			continue // já existe
		}
		pending = append(pending, j)
	}

	alreadyDone := len(jobs) - len(pending)
	fmt.Printf("Já baixadas: %d | Pendentes: %d\n\n", alreadyDone, len(pending))

	if len(pending) == 0 {
		fmt.Println("Tudo já foi baixado!")
		return
	}

	// Download com workers paralelos
	var (
		downloaded atomic.Int64
		failed     atomic.Int64
		totalBytes atomic.Int64
		mu         sync.Mutex
		erros      []string
	)

	jobCh := make(chan downloadJob, workers*2)
	var wg sync.WaitGroup

	start := time.Now()

	// Workers
	for i := 0; i < workers; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			client := &http.Client{Timeout: 30 * time.Second}

			for job := range jobCh {
				n, err := downloadFile(client, job.url, job.filepath)
				if err != nil {
					failed.Add(1)
					mu.Lock()
					erros = append(erros, fmt.Sprintf("%s: %v", job.titulo, err))
					mu.Unlock()
				} else {
					downloaded.Add(1)
					totalBytes.Add(int64(n))
				}

				// Progresso a cada 100
				done := downloaded.Load() + failed.Load()
				if done%100 == 0 {
					elapsed := time.Since(start)
					rate := float64(done) / elapsed.Seconds()
					remaining := float64(len(pending)-int(done)) / rate
					fmt.Printf("\r[%d/%d] %.0f/s | %s baixados | ~%s restante | %d erros     ",
						done, len(pending), rate,
						humanBytes(totalBytes.Load()),
						time.Duration(remaining*float64(time.Second)).Truncate(time.Second),
						failed.Load())
				}

				time.Sleep(delayPerReq)
			}
		}()
	}

	// Enviar jobs
	for _, j := range pending {
		jobCh <- j
	}
	close(jobCh)
	wg.Wait()

	elapsed := time.Since(start)

	fmt.Printf("\r\n\n=== CONCLUÍDO ===\n")
	fmt.Printf("Baixadas: %d | Erros: %d | Tempo: %s\n",
		downloaded.Load(), failed.Load(), elapsed.Truncate(time.Second))
	fmt.Printf("Total: %s\n", humanBytes(totalBytes.Load()))

	if len(erros) > 0 {
		fmt.Printf("\nPrimeiros erros:\n")
		limit := 20
		if len(erros) < limit {
			limit = len(erros)
		}
		for _, e := range erros[:limit] {
			fmt.Printf("  - %s\n", e)
		}
		if len(erros) > 20 {
			fmt.Printf("  ... e mais %d erros\n", len(erros)-20)
		}

		// Salvar log de erros
		errLog, _ := json.MarshalIndent(erros, "", "  ")
		os.WriteFile("downloads/erros_download.json", errLog, 0644)
	}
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

	if err := os.WriteFile(filepath, body, 0644); err != nil {
		return 0, err
	}

	return len(body), nil
}

func sanitize(s string) string {
	s = strings.ReplaceAll(s, " ", "_")
	s = strings.ReplaceAll(s, "/", "_")
	// Manter apenas alfanuméricos, underscores e hífens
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
	// Extrair última parte da URL como nome do arquivo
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
