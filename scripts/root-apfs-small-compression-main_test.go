// Command guards for small decmpfs batch output; no image fixtures.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

func TestSmallCompressionCommandBindsRequestsBeforeOpeningImages(t *testing.T) {
	for _, name := range []string{"com.apple.decmpfs", "com.apple.ResourceFork"} {
		directory := t.TempDir()
		query := filepath.Join(directory, "requests")
		request := smallCompressionRequest{"OS", 19, name, 77, 17, 1234, 0}
		data, err := json.Marshal(request)
		if err != nil {
			t.Fatal(err)
		}
		data = append(data, '\n')
		if os.WriteFile(query, data, 0600) != nil {
			t.Fatal("cannot create request fixture")
		}
		digest := sha256.Sum256(data)
		blob, index := filepath.Join(directory, "blob"), filepath.Join(directory, "index")
		args := []string{"missing-OS", "missing-SystemOS", "missing-AppOS",
			query, hex.EncodeToString(digest[:]), blob, index}
		expected := "small_compression_request_refused"
		if name == "com.apple.decmpfs" {
			expected = "small_compression_image_refused"
		}
		if _, err := runSmallCompressionValues(args); err == nil || err.Error() != expected {
			t.Fatal("wrong request/image boundary", err)
		}
		for _, path := range []string{blob, index} {
			if _, err := os.Lstat(path); !os.IsNotExist(err) {
				t.Fatal("refusal created an output")
			}
		}
		args[4] = "0000000000000000000000000000000000000000000000000000000000000000"
		if _, err := runSmallCompressionValues(args); err == nil ||
			err.Error() != "small_compression_request_changed_or_digest_mismatch" {
			t.Fatal("request digest was not enforced before image access", err)
		}
	}
}

func TestSmallCompressionCommandNeverOverwritesEitherOutput(t *testing.T) {
	for _, existing := range []int{5, 6} {
		directory := t.TempDir()
		args := []string{"OS", "SystemOS", "AppOS", "requests",
			"0000000000000000000000000000000000000000000000000000000000000000",
			filepath.Join(directory, "blob"), filepath.Join(directory, "index")}
		if os.WriteFile(args[existing], []byte("keep"), 0600) != nil {
			t.Fatal("cannot create output fixture")
		}
		if _, err := runSmallCompressionValues(args); err == nil ||
			err.Error() != "small_compression_output_exists_or_unavailable" {
			t.Fatal("existing output accepted", err)
		}
		if data, err := os.ReadFile(args[existing]); err != nil || string(data) != "keep" {
			t.Fatal("existing output changed", err)
		}
	}
}
