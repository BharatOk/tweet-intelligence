package httpapi

import "testing"

func TestWave113CloudApifyAccountMatch(t *testing.T) {
	cases := []struct {
		expected, detected, xState string
		wantOK                     bool
		wantMode                   string
	}{
		{"@OverTimeBharat", "", "idle", true, "cloud_apify"},
		{"@OverTimeBharat", "@OverTimeBharat", "idle", true, "local_extension"},
		{"@OverTimeBharat", "@OtherAccount", "idle", false, "local_extension"},
		{"@OverTimeBharat", "", "degraded_partial", false, "unknown"},
		{"", "", "idle", true, "unconfigured"},
	}
	for _, c := range cases {
		ok, mode := accountsMatchState(c.expected, c.detected, c.xState)
		if ok != c.wantOK || mode != c.wantMode {
			t.Fatalf("accountsMatchState(%q,%q,%q) = %v,%q; want %v,%q", c.expected, c.detected, c.xState, ok, mode, c.wantOK, c.wantMode)
		}
	}
}
