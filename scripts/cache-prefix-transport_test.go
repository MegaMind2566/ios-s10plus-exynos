// Original HTTP metadata fixtures; no Apple data or external requests.
package main

import (
	"io"
	"net/http"
	"strings"
	"testing"
)

type fakeTransport func(*http.Request) (*http.Response, error)

func (f fakeTransport) RoundTrip(r *http.Request) (*http.Response, error) { return f(r) }

func responseFor(r *http.Request) *http.Response {
	response := &http.Response{StatusCode: 200, ContentLength: archiveSize, Header: make(http.Header), Body: io.NopCloser(strings.NewReader(""))}
	if r.Method == "GET" {
		start, end, _ := checkedRange(r.Header.Get("Range"))
		response.StatusCode, response.ContentLength = 206, end-start+1
		response.Header.Set("Content-Range", contentRange(start, end))
	}
	return response
}

func request(method, url, span string) *http.Request {
	r, _ := http.NewRequest(method, url, nil)
	if span != "" {
		r.Header.Set("Range", span)
	}
	return r
}

func TestExactArchiveHeadAndRange(t *testing.T) {
	b := &boundedTransport{base: fakeTransport(func(r *http.Request) (*http.Response, error) {
		return responseFor(r), nil
	})}
	for _, r := range []*http.Request{request("HEAD", archiveURL, ""), request("GET", archiveURL, "bytes=71-2218")} {
		response, err := b.RoundTrip(r)
		if err != nil {
			t.Fatal(err)
		}
		response.Body.Close()
	}
	if b.requests != 2 || b.reserved != 2148 {
		t.Fatal("request accounting changed")
	}
}

func TestRequestsRefuseBeforeTransport(t *testing.T) {
	called := 0
	for _, r := range []*http.Request{
		request("GET", archiveURL, ""), request("POST", archiveURL, "bytes=0-1"),
		request("GET", strings.Replace(archiveURL, "https:", "http:", 1), "bytes=0-1"),
		request("GET", archiveURL+"?extra=1", "bytes=0-1"),
		request("HEAD", archiveURL, "bytes=0-1"),
		request("GET", archiveURL, "bytes=0-4194304"),
		request("GET", archiveURL, "bytes=00-1"),
		request("GET", archiveURL, "bytes=-1-1"),
		request("GET", archiveURL, "bytes=10977446442-10977446443"),
	} {
		b := &boundedTransport{base: fakeTransport(func(r *http.Request) (*http.Response, error) {
			called++
			return responseFor(r), nil
		})}
		if _, err := b.RoundTrip(r); err == nil {
			t.Fatal("unapproved request accepted")
		}
	}
	if called != 0 {
		t.Fatal("refusal contacted transport")
	}
}

func TestContradictoryOrRedirectResponsesRefuse(t *testing.T) {
	for _, change := range []func(*http.Response){
		func(r *http.Response) { r.StatusCode = 200 },
		func(r *http.Response) { r.StatusCode = 301 },
		func(r *http.Response) { r.ContentLength = 3 },
		func(r *http.Response) { r.Header.Set("Content-Range", "bytes 0-1/999") },
		func(r *http.Response) { r.Header.Set("Content-Encoding", "gzip") },
	} {
		b := &boundedTransport{base: fakeTransport(func(r *http.Request) (*http.Response, error) {
			response := responseFor(r)
			change(response)
			return response, nil
		})}
		if _, err := b.RoundTrip(request("GET", archiveURL, "bytes=0-1")); err == nil {
			t.Fatal("contradictory response accepted")
		}
	}
}

func TestAggregateBudgetsRefuseBeforeMoreRequests(t *testing.T) {
	for _, state := range []*boundedTransport{
		{requests: maxRequests}, {reserved: maxTransferred},
	} {
		state.base = fakeTransport(func(r *http.Request) (*http.Response, error) {
			t.Fatal("exhausted budget reached transport")
			return nil, nil
		})
		if _, err := state.RoundTrip(request("GET", archiveURL, "bytes=0-1")); err == nil {
			t.Fatal("exhausted budget accepted")
		}
	}
}
