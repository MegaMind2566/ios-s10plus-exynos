// Original command-boundary refusals; never open a real APFS image.
package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestContentCommandRefusesArgumentsWithoutOutputs(t *testing.T) {
	if _, err := runContentPack(nil); err == nil {
		t.Fatal("missing explicit local inputs accepted")
	}
}

func TestContentCommandExistingOutputStopsBeforeMissingInputs(t *testing.T) {
	root := t.TempDir()
	index := filepath.Join(root, "owned-existing-index")
	if err := os.WriteFile(index, []byte("original-owner-marker"), 0600); err != nil {
		t.Fatal(err)
	}
	blob := filepath.Join(root, "not-created")
	_, err := runContentPack([]string{"missing-OS", "missing-SystemOS", "missing-AppOS",
		"missing-plan", "0000000000000000000000000000000000000000000000000000000000000000", blob, index})
	if err == nil {
		t.Fatal("existing output accepted")
	}
	data, readErr := os.ReadFile(index)
	if readErr != nil || string(data) != "original-owner-marker" {
		t.Fatal("owner file changed")
	}
	if _, err := os.Lstat(blob); !os.IsNotExist(err) {
		t.Fatal("output created before preflight")
	}
}
