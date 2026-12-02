// Original fixed-archive transport policy for the header-only research helper.
package main

import (
	"fmt"
	"net/http"
	"strconv"
	"strings"
	"sync"
)

const (
	archiveURL     = "https://updates.cdn-apple.com/2026FallFCS/22a2de9b-5ef9-44b7-9ace-62f861167fd8/iPhone12,1_27.2_24B119_Restore.ipsw"
	archiveSize    = int64(10977446442)
	maxRange       = int64(4 << 20)
	maxTransferred = int64(256 << 20)
	maxRequests    = 1024
)

func checkedRange(value string) (int64, int64, error) {
	raw, found := strings.CutPrefix(value, "bytes=")
	left, right, separator := strings.Cut(raw, "-")
	start, e1 := strconv.ParseInt(left, 10, 64)
	end, e2 := strconv.ParseInt(right, 10, 64)
	if !found || !separator || e1 != nil || e2 != nil || start < 0 || end < start || end >= archiveSize ||
		end-start+1 > maxRange || value != fmt.Sprintf("bytes=%d-%d", start, end) {
		return 0, 0, fmt.Errorf("archive_range_refused")
	}
	return start, end, nil
}

func contentRange(start, end int64) string {
	return fmt.Sprintf("bytes %d-%d/%d", start, end, archiveSize)
}

type boundedTransport struct {
	mu       sync.Mutex
	base     http.RoundTripper
	requests int
	reserved int64
}

func (b *boundedTransport) RoundTrip(request *http.Request) (*http.Response, error) {
	if request == nil || request.URL == nil || request.URL.String() != archiveURL || b.base == nil ||
		(request.Method != "GET" && request.Method != "HEAD") {
		return nil, fmt.Errorf("archive_request_refused")
	}
	var start, end, length int64
	if request.Method == "GET" {
		var err error
		start, end, err = checkedRange(request.Header.Get("Range"))
		if err != nil {
			return nil, err
		}
		length = end - start + 1
	} else if request.Header.Get("Range") != "" {
		return nil, fmt.Errorf("archive_request_refused")
	}
	b.mu.Lock()
	if b.requests >= maxRequests || b.reserved > maxTransferred-length {
		b.mu.Unlock()
		return nil, fmt.Errorf("archive_read_budget_exceeded")
	}
	b.requests++
	b.reserved += length
	b.mu.Unlock()
	response, err := b.base.RoundTrip(request)
	if err != nil {
		return nil, err
	}
	valid := response != nil && response.Body != nil &&
		(response.Header.Get("Content-Encoding") == "" || response.Header.Get("Content-Encoding") == "identity")
	if valid && request.Method == "HEAD" {
		valid = response.StatusCode == 200 && response.ContentLength == archiveSize
	} else if valid {
		valid = response.StatusCode == 206 && response.Header.Get("Content-Range") == contentRange(start, end) &&
			(response.ContentLength == -1 || response.ContentLength == length)
	}
	if !valid {
		if response != nil && response.Body != nil {
			response.Body.Close()
		}
		return nil, fmt.Errorf("archive_response_refused")
	}
	return response, nil
}
