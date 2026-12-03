// Explicit-profile and exclusive-output controls, with no image/device fixture.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

func TestResourceForkCommandRequiresExactExplicitProfileAndFreshOutputs(t *testing.T) {
	if _, err := runResourceForks(nil); err == nil || err.Error() != "resource_fork_profile_arguments_refused" {
		t.Fatal("large profile enabled without opt-in", err)
	}
	directory := t.TempDir()
	args := []string{"--profile", "resource-forks-512m", "OS", "SystemOS", "AppOS", "requests",
		"0000000000000000000000000000000000000000000000000000000000000000",
		filepath.Join(directory, "blob"), filepath.Join(directory, "index")}
	for _, path := range args[7:] {
		if os.WriteFile(path, []byte("keep"), 0600) != nil {
			t.Fatal("cannot create output fixture")
		}
	}
	if _, err := runResourceForks(args); err == nil || err.Error() != "resource_fork_output_exists_or_unavailable" {
		t.Fatal("existing output accepted", err)
	}
	for _, path := range args[7:] {
		if data, err := os.ReadFile(path); err != nil || string(data) != "keep" {
			t.Fatal("existing output changed", err)
		}
	}
}

func TestResourceForkCommandBindsCatalogRequestsBeforeImageAccess(t *testing.T) {
	directory := t.TempDir()
	query := filepath.Join(directory, "requests")
	request := resourceForkRequest{"OS", 19, "com.apple.ResourceFork", 77, 8, 0}
	data, err := json.Marshal(request)
	if err != nil {
		t.Fatal(err)
	}
	data = append(data, '\n')
	if os.WriteFile(query, data, 0600) != nil {
		t.Fatal("cannot create request fixture")
	}
	digest := sha256.Sum256(data)
	args := []string{"--profile", "resource-forks-512m", "missing-OS", "missing-SystemOS", "missing-AppOS",
		query, hex.EncodeToString(digest[:]), filepath.Join(directory, "blob"), filepath.Join(directory, "index")}
	if _, err := runResourceForks(args); err == nil || err.Error() != "resource_fork_image_refused" {
		t.Fatal("valid request did not reach guarded image boundary", err)
	}
	args[6] = "0000000000000000000000000000000000000000000000000000000000000000"
	if _, err := runResourceForks(args); err == nil || err.Error() != "resource_fork_request_changed_or_digest_mismatch" {
		t.Fatal("request digest was ignored", err)
	}
	for _, path := range args[7:] {
		if _, err := os.Lstat(path); !os.IsNotExist(err) {
			t.Fatal("image refusal created output")
		}
	}
}
