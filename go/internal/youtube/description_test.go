package youtube

import "testing"

func TestParseDescriptionJSONSimpleTextFallback(t *testing.T) {
	cases := []struct {
		name string
		body string
		want string
	}{
		{
			name: "videoDetails_precedence",
			body: `{"videoDetails":{"shortDescription":"  from short  "},"microformat":{"playerMicroformatRenderer":{"description":{"simpleText":"from mf"}}}}`,
			want: "from short",
		},
		{
			name: "microformat_string",
			body: `{"videoDetails":{},"microformat":{"playerMicroformatRenderer":{"description":"plain mf desc"}}}`,
			want: "plain mf desc",
		},
		{
			name: "microformat_simpleText",
			body: `{"videoDetails":{"shortDescription":""},"microformat":{"playerMicroformatRenderer":{"description":{"simpleText":"  simpleText fallback  "}}}}`,
			want: "simpleText fallback",
		},
		{
			name: "empty",
			body: `{"videoDetails":{},"microformat":{"playerMicroformatRenderer":{}}}`,
			want: "",
		},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			if got := parseDescriptionJSON([]byte(tc.body)); got != tc.want {
				t.Fatalf("got %q, want %q", got, tc.want)
			}
		})
	}
}
