//go:build !ti_mcp

package httpapi

// Minimal pure-TCP HTTP/1.1 + SSE server avoiding Go's net/http -> crypto/tls import
// (which adds 32 MiB static drbg.memory BSS on Windows).

import (
	"bufio"
	"bytes"
	"context"
	"fmt"
	"io"
	"net"
	"net/url"
	"strconv"
	"strings"
	"sync"
	"time"
)

type Request struct {
	Method     string
	Path       string
	RawQuery   string
	Query      url.Values
	Header     map[string]string
	Body       []byte
	Ctx        context.Context
	RemoteAddr string
}

type Response struct {
	mu     sync.Mutex
	conn   net.Conn
	Status int
	Header map[string]string
	Body   bytes.Buffer
	stream bool
	wroteH bool
}

func newBufferedResponse(conn net.Conn) *Response {
	return &Response{
		conn:   conn,
		Status: 200,
		Header: make(map[string]string),
	}
}

func (w *Response) SetHeader(k, v string) {
	w.Header[k] = v
}

func (w *Response) WriteStatus(code int) {
	w.Status = code
}

func (w *Response) Write(b []byte) (int, error) {
	return w.Body.Write(b)
}

// StartStream writes HTTP response headers immediately so SSE frames stream unbuffered.
func (w *Response) StartStream(status int, contentType string) error {
	w.mu.Lock()
	defer w.mu.Unlock()
	w.stream = true
	w.wroteH = true
	w.Status = status
	var buf bytes.Buffer
	fmt.Fprintf(&buf, "HTTP/1.1 %d %s\r\n", status, statusText(status))
	fmt.Fprintf(&buf, "Content-Type: %s\r\n", contentType)
	fmt.Fprintf(&buf, "Cache-Control: no-cache\r\n")
	fmt.Fprintf(&buf, "Connection: close\r\n")
	fmt.Fprintf(&buf, "X-Accel-Buffering: no\r\n")
	for k, v := range w.Header {
		lk := strings.ToLower(k)
		if lk == "content-type" || lk == "content-length" || lk == "connection" || lk == "cache-control" {
			continue
		}
		fmt.Fprintf(&buf, "%s: %s\r\n", k, v)
	}
	buf.WriteString("\r\n")
	if w.conn == nil {
		_, err := w.Body.Write(buf.Bytes())
		return err
	}
	_, err := w.conn.Write(buf.Bytes())
	return err
}

func (w *Response) WriteStreamChunk(b []byte) error {
	w.mu.Lock()
	defer w.mu.Unlock()
	if w.conn == nil {
		_, err := w.Body.Write(b)
		return err
	}
	_, err := w.conn.Write(b)
	return err
}

func (w *Response) finish() {
	if w.stream || w.conn == nil {
		return
	}
	var hdr bytes.Buffer
	fmt.Fprintf(&hdr, "HTTP/1.1 %d %s\r\n", w.Status, statusText(w.Status))
	if w.Header["Content-Type"] == "" {
		w.Header["Content-Type"] = "application/json"
	}
	fmt.Fprintf(&hdr, "Content-Length: %d\r\n", w.Body.Len())
	fmt.Fprintf(&hdr, "Connection: close\r\n")
	for k, v := range w.Header {
		lk := strings.ToLower(k)
		if lk == "content-length" || lk == "connection" {
			continue
		}
		fmt.Fprintf(&hdr, "%s: %s\r\n", k, v)
	}
	hdr.WriteString("\r\n")
	_, _ = w.conn.Write(hdr.Bytes())
	if w.Body.Len() > 0 {
		_, _ = w.conn.Write(w.Body.Bytes())
	}
}

func statusText(code int) string {
	switch code {
	case 200:
		return "OK"
	case 201:
		return "Created"
	case 202:
		return "Accepted"
	case 204:
		return "No Content"
	case 400:
		return "Bad Request"
	case 401:
		return "Unauthorized"
	case 404:
		return "Not Found"
	case 405:
		return "Method Not Allowed"
	case 409:
		return "Conflict"
	case 500:
		return "Internal Server Error"
	case 503:
		return "Service Unavailable"
	default:
		return "OK"
	}
}

func readHTTPRequest(ctx context.Context, conn net.Conn) (*Request, error) {
	_ = conn.SetReadDeadline(time.Now().Add(30 * time.Second))
	rd := bufio.NewReaderSize(conn, 8192)
	line, err := rd.ReadString('\n')
	if err != nil {
		return nil, err
	}
	line = strings.TrimRight(line, "\r\n")
	parts := strings.SplitN(line, " ", 3)
	if len(parts) < 2 {
		return nil, fmt.Errorf("malformed request line")
	}
	method := strings.ToUpper(strings.TrimSpace(parts[0]))
	target := parts[1]
	pathPart, rawQ, _ := strings.Cut(target, "?")
	qvals, _ := url.ParseQuery(rawQ)
	hdrs := make(map[string]string)
	contentLen := 0
	chunked := false

	for {
		hl, err := rd.ReadString('\n')
		if err != nil {
			return nil, err
		}
		hl = strings.TrimRight(hl, "\r\n")
		if hl == "" {
			break
		}
		k, v, ok := strings.Cut(hl, ":")
		if !ok {
			continue
		}
		lk := strings.ToLower(strings.TrimSpace(k))
		hv := strings.TrimSpace(v)
		hdrs[lk] = hv
		if lk == "content-length" {
			if n, err := strconv.Atoi(hv); err == nil && n > 0 {
				contentLen = n
			}
		} else if lk == "transfer-encoding" && strings.Contains(strings.ToLower(hv), "chunked") {
			chunked = true
		}
	}
	var body []byte
	const maxBody = 16 * 1024 * 1024
	if chunked {
		var buf bytes.Buffer
		for {
			szLine, err := rd.ReadString('\n')
			if err != nil {
				return nil, err
			}
			szHex, _, _ := strings.Cut(strings.TrimRight(szLine, "\r\n"), ";")
			n, err := strconv.ParseInt(strings.TrimSpace(szHex), 16, 64)
			if err != nil || n < 0 {
				return nil, fmt.Errorf("bad chunk size")
			}
			if n == 0 {
				_, _ = rd.ReadString('\n')
				break
			}
			if int64(buf.Len())+n > maxBody {
				return nil, fmt.Errorf("body too large")
			}
			if _, err := io.CopyN(&buf, rd, n); err != nil {
				return nil, err
			}
			_, _ = rd.ReadString('\n')
		}
		body = buf.Bytes()
	} else if contentLen > 0 {
		if contentLen > maxBody {
			return nil, fmt.Errorf("body too large")
		}
		body = make([]byte, contentLen)
		if _, err := io.ReadFull(rd, body); err != nil {
			return nil, err
		}
	}
	// Clear read deadline only after headers + body finish so stalled clients
	// cannot hold a goroutine forever, while SSE streams remain unbounded.
	_ = conn.SetReadDeadline(time.Time{})

	remote := ""
	if conn.RemoteAddr() != nil {
		remote = conn.RemoteAddr().String()
	}
	return &Request{
		Method:     method,
		Path:       pathPart,
		RawQuery:   rawQ,
		Query:      qvals,
		Header:     hdrs,
		Body:       body,
		Ctx:        ctx,
		RemoteAddr: remote,
	}, nil
}
