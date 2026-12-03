// Original metadata-command refusal controls, with no APFS image.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"os"
	"path/filepath"
	"testing"

	"github.com/blacktop/go-apfs/types"
)

func TestStatCommandMissingArgumentsRefuses(t *testing.T) {
	if _, err := runInodeStats(nil); err == nil {
		t.Fatal("implicit metadata inputs accepted")
	}
}

func TestStatCommandDoesNotOverwriteExistingOutput(t *testing.T) {
	output := filepath.Join(t.TempDir(), "owned-existing-table")
	if err := os.WriteFile(output, []byte("original-owner-marker"), 0600); err != nil {
		t.Fatal(err)
	}
	_, err := runInodeStats([]string{"missing-OS", "missing-SystemOS", "missing-AppOS", "missing-plan",
		"0000000000000000000000000000000000000000000000000000000000000000", output})
	if err == nil || err.Error() != "stat_output_exists_or_unavailable" {
		t.Fatal("existing output accepted")
	}
	data, readErr := os.ReadFile(output)
	if readErr != nil || string(data) != "original-owner-marker" {
		t.Fatal("owner file changed")
	}
}

func TestStatCommandChecksRequestBeforeOpeningAnyImage(t *testing.T) {
	valid := "{\"component\":\"OS\",\"inode\":19,\"kind\":8,\"children\":0,\"paths\":1}\n"
	for _, control := range []struct {
		name, data, expected string
		badHash              bool
	}{
		{"valid reaches image boundary", valid, "stat_image_refused", false},
		{"wrong reference", valid, "stat_request_changed_or_digest_mismatch", true},
		{"duplicate identity", valid + valid, "stat_request_record_refused", false},
		{"invalid component", "{\"component\":\"other\",\"inode\":19,\"kind\":8,\"paths\":1}\n",
			"stat_request_record_refused", false},
		{"missing path count", "{\"component\":\"OS\",\"inode\":19,\"kind\":8}\n",
			"stat_request_record_refused", false},
	} {
		t.Run(control.name, func(t *testing.T) {
			directory := t.TempDir()
			request, output := filepath.Join(directory, "requests"), filepath.Join(directory, "output")
			if err := os.WriteFile(request, []byte(control.data), 0600); err != nil {
				t.Fatal(err)
			}
			digest := sha256.Sum256([]byte(control.data))
			if control.badHash {
				digest[0] ^= 1
			}
			_, err := runInodeStats([]string{"missing-OS", "missing-SystemOS", "missing-AppOS",
				request, hex.EncodeToString(digest[:]), output})
			if err == nil || err.Error() != control.expected {
				t.Fatal("wrong request/refusal boundary", err)
			}
			if _, err := os.Lstat(output); !os.IsNotExist(err) {
				t.Fatal("refusal created an output")
			}
		})
	}
}

func TestStatFailureCountsRetainOnlyBoundedRecordTypeNumbers(t *testing.T) {
	records := types.FSRecords{statInodeFixture(19, false, 1)}
	for range 300 {
		records = append(records, types.NodeEntry{
			Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_FILE_EXTENT)<<60 | 19}})
	}
	counts := statRecordTypeCounts(records)
	if len(counts) != 16 || counts[3] != 1 || counts[8] != 300 {
		t.Fatal("failure lost record type counts or exported unbounded data")
	}
	if counts := statRecordTypeCounts(nil); counts != [16]uint64{} {
		t.Fatal("empty record counts are not empty")
	}
}

func TestStatFileInfoCommandRequiresAnExplicitInventoriedFileSize(t *testing.T) {
	for _, control := range []struct {
		data, expected string
	}{
		{"{\"component\":\"OS\",\"inode\":19,\"kind\":8,\"children\":0,\"paths\":1}\n",
			"stat_request_record_refused"},
		{"{\"component\":\"OS\",\"inode\":19,\"kind\":8,\"children\":0,\"paths\":1,\"file_bytes\":16384}\n",
			"stat_image_refused"},
		{"{\"component\":\"OS\",\"inode\":19,\"kind\":8,\"children\":0,\"paths\":1,\"file_bytes\":17179869185}\n",
			"stat_request_record_refused"},
	} {
		directory := t.TempDir()
		request, output := filepath.Join(directory, "requests"), filepath.Join(directory, "output")
		if err := os.WriteFile(request, []byte(control.data), 0600); err != nil {
			t.Fatal(err)
		}
		digest := sha256.Sum256([]byte(control.data))
		_, err := runInodeStatsFileInfo([]string{"missing-OS", "missing-SystemOS", "missing-AppOS",
			request, hex.EncodeToString(digest[:]), output})
		if err == nil || err.Error() != control.expected {
			t.Fatal("wrong explicit file-data profile boundary", err)
		}
		if _, err := os.Lstat(output); !os.IsNotExist(err) {
			t.Fatal("file-data profile refusal created output")
		}
	}
}

func TestStatLogicalRangeCommandKeepsRequestAndOutputGuards(t *testing.T) {
	directory := t.TempDir()
	request, output := filepath.Join(directory, "requests"), filepath.Join(directory, "output")
	data := []byte("{\"component\":\"SystemOS\",\"inode\":19,\"kind\":8,\"children\":0,\"paths\":1}\n")
	if err := os.WriteFile(request, data, 0600); err != nil {
		t.Fatal(err)
	}
	digest := sha256.Sum256(data)
	args := []string{"missing-OS", "missing-SystemOS", "missing-AppOS",
		request, hex.EncodeToString(digest[:]), output}
	if _, err := runInodeStatsFileRanges(args); err == nil || err.Error() != "stat_request_record_refused" {
		t.Fatal("logical-byte profile accepted an unbound file size", err)
	}
	if _, err := os.Lstat(output); !os.IsNotExist(err) {
		t.Fatal("logical-byte refusal created output")
	}
	if err := os.WriteFile(output, []byte("keep"), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := runInodeStatsFileRanges(args); err == nil || err.Error() != "stat_output_exists_or_unavailable" {
		t.Fatal("logical-byte profile ignored an existing output", err)
	}
}
