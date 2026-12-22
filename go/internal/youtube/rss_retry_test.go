package youtube

import (
	"errors"
	"strings"
	"testing"
	"time"
)

func TestClassifyRSSErrorTransient503(t *testing.T) {
	msg, retryable, action := classifyRSSError("UCtest503", 503, nil)
	if strings.Contains(msg, "<nil>") {
		t.Fatalf("expected clean message without <nil>, got %q", msg)
	}
	if !strings.Contains(msg, "HTTP 503") {
		t.Fatalf("expected HTTP 503 in message, got %q", msg)
	}
	if retryable != 1 {
		t.Fatalf("expected retryable=1 for HTTP 503, got %d", retryable)
	}
	if strings.TrimSpace(action) == "" {
		t.Fatalf("expected non-empty action for HTTP 503")
	}
}

func TestClassifyRSSErrorTransient429AndNetwork(t *testing.T) {
	msg429, r429, a429 := classifyRSSError("UCtest429", 429, nil)
	if strings.Contains(msg429, "<nil>") || r429 != 1 || strings.TrimSpace(a429) == "" {
		t.Fatalf("unexpected 429 classification: msg=%q retryable=%d action=%q", msg429, r429, a429)
	}
	msgNet, rNet, aNet := classifyRSSError("UCtestNet", 0, errors.New("connection reset"))
	if strings.Contains(msgNet, "<nil>") || !strings.Contains(msgNet, "connection reset") || rNet != 1 || strings.TrimSpace(aNet) == "" {
		t.Fatalf("unexpected network classification: msg=%q retryable=%d action=%q", msgNet, rNet, aNet)
	}
}

func TestClassifyRSSErrorTerminal404(t *testing.T) {
	msg, retryable, action := classifyRSSError("UCtest404", 404, nil)
	if strings.Contains(msg, "<nil>") || !strings.Contains(msg, "HTTP 404") {
		t.Fatalf("unexpected 404 message: %q", msg)
	}
	if retryable != 0 {
		t.Fatalf("expected retryable=0 for HTTP 404, got %d", retryable)
	}
	if strings.TrimSpace(action) == "" {
		t.Fatalf("expected non-empty operator action for HTTP 404")
	}
}

func TestFetchRSSWithBackoffRecoversOnThirdRetry(t *testing.T) {
	attempts := 0
	var sleeps []time.Duration
	st, bd, err := fetchRSSWithBackoff(func() (int, []byte, error) {
		attempts++
		if attempts < 4 {
			return 503, nil, nil
		}
		return 200, []byte("<feed/>"), nil
	}, func(d time.Duration) {
		sleeps = append(sleeps, d)
	})
	if err != nil || st != 200 || string(bd) != "<feed/>" {
		t.Fatalf("expected recovery to HTTP 200, got st=%d err=%v body=%q", st, err, string(bd))
	}
	if attempts != 4 || len(sleeps) != 3 {
		t.Fatalf("expected 4 attempts and 3 backoff sleeps, got attempts=%d sleeps=%v", attempts, sleeps)
	}
}

func TestFetchRSSWithBackoffDoesNotRetryTerminal404(t *testing.T) {
	attempts := 0
	var sleeps []time.Duration
	st, _, err := fetchRSSWithBackoff(func() (int, []byte, error) {
		attempts++
		return 404, nil, nil
	}, func(d time.Duration) {
		sleeps = append(sleeps, d)
	})
	if err != nil || st != 404 {
		t.Fatalf("expected HTTP 404, got st=%d err=%v", st, err)
	}
	if attempts != 1 || len(sleeps) != 0 {
		t.Fatalf("expected 1 attempt and 0 sleeps on 404, got attempts=%d sleeps=%v", attempts, sleeps)
	}
}
