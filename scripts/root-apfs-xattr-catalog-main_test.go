// Native command-boundary controls, never an APFS image or device operation.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

func TestCatalogCommandRequiresHashBoundValidRequestsBeforeImageAccess(t *testing.T) {
	for _, control := range []struct {
		request catalogRequest
		error   string
	}{
		{catalogRequest{Stat: statRequest{"OS", 19, 8, 0, 1}}, "catalog_request_record_refused"},
		{catalogRequest{Stat: statRequest{"foreign", 19, 8, 0, 1}, Attributes: 1}, "catalog_request_record_refused"},
		{catalogRequest{Stat: statRequest{"OS", 19, 8, 0, 1}, Attributes: 1}, "catalog_image_refused"},
	} {
		directory := t.TempDir()
		request, output := filepath.Join(directory, "requests"), filepath.Join(directory, "output")
		data, err := json.Marshal(control.request)
		if err != nil {
			t.Fatal(err)
		}
		data = append(data, '\n')
		if os.WriteFile(request, data, 0600) != nil {
			t.Fatal("cannot create original request fixture")
		}
		digest := sha256.Sum256(data)
		args := []string{"missing-OS", "missing-SystemOS", "missing-AppOS",
			request, hex.EncodeToString(digest[:]), output}
		if _, err := runXattrCatalog(args); err == nil || err.Error() != control.error {
			t.Fatal("wrong catalog request/image boundary", err)
		}
		if _, err := os.Lstat(output); !os.IsNotExist(err) {
			t.Fatal("catalog refusal created output")
		}
		if control.error == "catalog_image_refused" {
			args[4] = "0000000000000000000000000000000000000000000000000000000000000000"
			if _, err := runXattrCatalog(args); err == nil || err.Error() != "catalog_request_changed_or_digest_mismatch" {
				t.Fatal("catalog ignored its exact request reference", err)
			}
		}
	}
}

func TestCatalogCommandNeverOverwritesAnExistingOutput(t *testing.T) {
	directory := t.TempDir()
	output := filepath.Join(directory, "output")
	if os.WriteFile(output, []byte("keep"), 0600) != nil {
		t.Fatal("cannot create output fixture")
	}
	args := []string{"OS", "SystemOS", "AppOS", "requests",
		"0000000000000000000000000000000000000000000000000000000000000000", output}
	if _, err := runXattrCatalog(args); err == nil || err.Error() != "catalog_output_exists_or_unavailable" {
		t.Fatal("existing output accepted", err)
	}
	if data, err := os.ReadFile(output); err != nil || string(data) != "keep" {
		t.Fatal("existing output changed", err)
	}
}
