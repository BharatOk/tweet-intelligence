// Package curlx shells out to curl.exe for outbound HTTPS.
//
// The Go engine must stay free of net/http + crypto/tls (Wave 9C removed the
// 32 MiB fips140 BSS block). curl.exe provides TLS without linking any crypto
// code into our binaries. Bodies go through temp files so no request payload
// ever appears in a process command line.
package curlx

import (
	"fmt"
	"os"
	"os/exec"
	"strconv"
	"strings"
)

// Do runs curl with method, headers ("K: V") and optional body bytes.
// Returns HTTP status code and response body. Transport failures are errors.
func Do(method, url string, headers []string, body []byte, timeoutSeconds int) (int, []byte, error) {
	return DoWithProxy(method, url, headers, body, timeoutSeconds, "")
}

// DoWithProxy runs curl with an optional proxyURL (HTTP/HTTPS/SOCKS5).
// When proxyURL is non-empty, "--proxy <proxyURL>" is appended to curl.exe args.
func DoWithProxy(method, url string, headers []string, body []byte, timeoutSeconds int, proxyURL string) (int, []byte, error) {
	outFile, err := os.CreateTemp("", "ti-curl-out-*")
	if err != nil {
		return 0, nil, err
	}
	outPath := outFile.Name()
	outFile.Close()
	defer os.Remove(outPath)

	// --ssl-no-revoke: Windows schannel otherwise fails some hosts with
	// CRYPT_E_REVOCATION_OFFLINE (curl 35) when the revocation server is
	// unreachable; chain validation still applies (requests/openssl parity).
	// --compressed: watch pages are ~1.4 MB uncompressed; gzip cuts fetch time.
	args := []string{"-sS", "--ssl-no-revoke", "--compressed", "--max-time", strconv.Itoa(timeoutSeconds), "-o", outPath, "-w", "%{http_code}", "-X", method}
	if p := strings.TrimSpace(proxyURL); p != "" {
		args = append(args, "--proxy", p)
	}
	for _, h := range headers {
		args = append(args, "-H", h)
	}
	if body != nil {
		inFile, err := os.CreateTemp("", "ti-curl-in-*")
		if err != nil {
			return 0, nil, err
		}
		inPath := inFile.Name()
		if _, err := inFile.Write(body); err != nil {
			inFile.Close()
			os.Remove(inPath)
			return 0, nil, err
		}
		inFile.Close()
		defer os.Remove(inPath)
		args = append(args, "--data-binary", "@"+inPath)
	}
	args = append(args, url)

	cmd := exec.Command("curl.exe", args...)
	var stderr strings.Builder
	cmd.Stderr = &stderr
	out, err := cmd.Output()
	if err != nil {
		return 0, nil, fmt.Errorf("curl %s %s: %w (%s)", method, url, err, strings.TrimSpace(stderr.String()))
	}
	codeStr := strings.TrimSpace(string(out))
	code, _ := strconv.Atoi(codeStr)
	data, err := os.ReadFile(outPath)
	if err != nil {
		return code, nil, err
	}
	return code, data, nil
}

// Get fetches url with a browser-like User-Agent.
func Get(url string, timeoutSeconds int) (int, []byte, error) {
	return GetWithProxy(url, timeoutSeconds, "")
}

// GetWithProxy fetches url with a browser-like User-Agent and optional proxyURL.
func GetWithProxy(url string, timeoutSeconds int, proxyURL string) (int, []byte, error) {
	return DoWithProxy("GET", url, []string{"User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}, nil, timeoutSeconds, proxyURL)
}
