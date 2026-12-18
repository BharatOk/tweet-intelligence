//go:build !ti_mcp

package httpapi

import (
	"os"
	"path/filepath"
	"strings"
)

func resolveStaticUIDir() string {
	cands := []string{}
	if env := strings.TrimSpace(os.Getenv("TI_UI_DIR")); env != "" {
		cands = append(cands, env)
	}
	if exe, err := os.Executable(); err == nil {
		dir := filepath.Dir(exe)
		cands = append(cands,
			filepath.Join(dir, "..", "dist"),
			filepath.Join(dir, "dist"),
		)
	}
	cands = append(cands, "dist", filepath.Join("..", "dist"))
	for _, c := range cands {
		if c == "" {
			continue
		}
		if _, err := os.Stat(filepath.Join(c, "app.html")); err == nil {
			return c
		}
		if _, err := os.Stat(filepath.Join(c, "index.html")); err == nil {
			return c
		}
	}
	return ""
}

func staticContentType(ext string) string {
	switch strings.ToLower(ext) {
	case ".html", ".htm":
		return "text/html; charset=utf-8"
	case ".js", ".mjs":
		return "application/javascript; charset=utf-8"
	case ".css":
		return "text/css; charset=utf-8"
	case ".json":
		return "application/json; charset=utf-8"
	case ".svg":
		return "image/svg+xml"
	case ".png":
		return "image/png"
	case ".jpg", ".jpeg":
		return "image/jpeg"
	case ".ico":
		return "image/x-icon"
	case ".woff2":
		return "font/woff2"
	default:
		return "application/octet-stream"
	}
}

// tryServeStaticUI serves the D-130 standalone localhost Dashboard UI from dist/
// on GET/HEAD /, /index.html, /app.html, /favicon.ico, and /assets/*.
func (s *Server) tryServeStaticUI(w *Response, r *Request) bool {
	if r.Method != httpMethodGet && r.Method != "HEAD" {
		return false
	}
	p := r.Path
	var rel string
	cacheControl := "no-cache"
	switch {
	case p == "/" || p == "/index.html" || p == "/app.html":
		rel = "app.html"
	case p == "/favicon.ico":
		rel = "favicon.ico"
	case strings.HasPrefix(p, "/assets/"):
		rel = strings.TrimPrefix(p, "/")
		cacheControl = "public, max-age=31536000, immutable"
	default:
		return false
	}
	uiDir := resolveStaticUIDir()
	if uiDir == "" {
		return false
	}
	absBase, err := filepath.Abs(uiDir)
	if err != nil {
		return false
	}
	cleaned := filepath.Clean(rel)
	if strings.HasPrefix(cleaned, "..") || filepath.IsAbs(cleaned) {
		writeError(w, 403, "FORBIDDEN_PATH", "Invalid static asset path.", nil)
		return true
	}
	full := filepath.Join(absBase, cleaned)
	if full != absBase && !strings.HasPrefix(full, absBase+string(filepath.Separator)) {
		writeError(w, 403, "FORBIDDEN_PATH", "Path escapes UI root.", nil)
		return true
	}
	data, err := os.ReadFile(full)
	if err != nil && rel == "app.html" {
		full = filepath.Join(absBase, "index.html")
		data, err = os.ReadFile(full)
	}
	if err != nil {
		writeError(w, 404, "NOT_FOUND", "Static UI asset not found: "+p, nil)
		return true
	}
	w.SetHeader("Content-Type", staticContentType(filepath.Ext(full)))
	w.SetHeader("Cache-Control", cacheControl)
	w.SetHeader("X-Content-Type-Options", "nosniff")
	w.WriteStatus(200)
	if r.Method != "HEAD" {
		_, _ = w.Write(data)
	}
	return true
}
