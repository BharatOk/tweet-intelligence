//go:build !ti_mcp

package llm

import "testing"

func TestWave54_IsTransientVisionErr(t *testing.T) {
	cases := []struct {
		msg  string
		want bool
	}{
		{"gemini vision HTTP 503: This model is currently experiencing high demand", true},
		{"HTTP 502 Bad Gateway", true},
		{"Service Unavailable", true},
		{"model overloaded, retry later", true},
		{"gemini vision HTTP 400: invalid image", false},
		{"missing local file", false},
	}
	for _, tc := range cases {
		if got := isTransientVisionErr(tc.msg); got != tc.want {
			t.Errorf("isTransientVisionErr(%q) = %v, want %v", tc.msg, got, tc.want)
		}
	}
}
