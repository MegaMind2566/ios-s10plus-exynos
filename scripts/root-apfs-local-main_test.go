// Original local CLI boundary fixtures, never valid filesystem images.
package main

import (
	"os"
	"path/filepath"
	"testing"
)

func TestLocalInventoryRejectsInvalidArgumentsWithoutOutput(t *testing.T) {
	for _, args := range [][]string{nil, {"--unknown"}, {"--component", "Other"},
		{"--component", "OS", "--input", "missing", "--manifest", "unused", "extra"}} {
		if _, err := runLocalInventory(args); err == nil {
			t.Fatalf("invalid arguments accepted: %q", args)
		}
	}
}

func TestLocalInventoryRejectsNonAPFSAndRetainsOwnerOutput(t *testing.T) {
	root := t.TempDir()
	input, output := filepath.Join(root, "inert"), filepath.Join(root, "retain-owner-file")
	if err := os.WriteFile(input, []byte("original-inert-not-a-filesystem"), 0600); err != nil {
		t.Fatal(err)
	}
	retain := "original-owner-fixture-retain"
	if err := os.WriteFile(output, []byte(retain), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := runLocalInventory([]string{"--component", "OS", "--input", input, "--manifest", output}); err == nil {
		t.Fatal("invalid APFS accepted")
	}
	data, err := os.ReadFile(output)
	if err != nil || string(data) != retain {
		t.Fatal("owner output was changed")
	}
}
