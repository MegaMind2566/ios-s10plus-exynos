// Explicit-profile and exclusive-output controls, with no image/device fixture.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/blacktop/go-apfs/types"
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

func TestResourceForkLookupRefusalRetainsOnlyBoundedScalarObservations(t *testing.T) {
	records := types.FSRecords{
		{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_DSTREAM_ID)<<60 | 77}},
		{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_FILE_INFO)<<60 | 77}},
		{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_FILE_INFO)<<60 | 77}},
	}
	observation := forkLookupRefusal(records, errors.New("private lookup text"), true)
	if !observation.LookupFailed || !observation.FextPresent || observation.RecordCount != 3 ||
		observation.RecordTypes[6] != 1 || observation.RecordTypes[13] != 2 ||
		observation.Error() != "resource_fork_extent_lookup_refused" {
		t.Fatal("lookup refusal lost bounded scalar observations")
	}
	data, err := json.Marshal(observation)
	if err != nil || strings.Contains(string(data), "private lookup text") ||
		strings.Contains(string(data), "stream_id") || strings.Contains(string(data), "inode") {
		t.Fatal("diagnostic exposed request identity or library error text", err)
	}
}

func TestResourceForkUsesFextNamespaceWithoutReadingUnrelatedIntegrityRecords(t *testing.T) {
	var entry types.FextNodeEntry
	entry.Key.PrivateID, entry.Val.PhysBlockNum, entry.Val.LenAndFlags = 77, 1, 4096
	calledFS := false
	fsLookup := func() (types.FSRecords, error) {
		calledFS = true
		records := make(types.FSRecords, 2067)
		for index := range records {
			records[index].Hdr.ObjIDAndType = uint64(types.APFS_TYPE_FILE_INFO)<<60 | 77
		}
		return records, nil
	}
	result, err := lookupForkExtents(77, 16384, fsLookup, func() ([]types.FextNodeEntry, error) {
		return []types.FextNodeEntry{entry}, nil
	})
	if err != nil || calledFS || len(result) != 1 || result[0] != (streamExtent{0, 4096, 4096}) {
		t.Fatal("data lookup used inode-integrity records instead of the available Fext tree", err)
	}
	if _, err := lookupForkExtents(77, 16384, fsLookup, nil); err == nil ||
		err.Error() != "resource_fork_extent_lookup_refused" {
		t.Fatal("original filesystem record budget changed", err)
	}
}

func TestResourceForkBadFextCannotFallBackAndFilesystemPathStillWorks(t *testing.T) {
	fsLookup := func() (types.FSRecords, error) {
		return types.FSRecords{smallExtentFixture(77, 1, 0, 0)}, nil
	}
	if got, err := lookupForkExtents(77, 16384, fsLookup, nil); err != nil || len(got) != 1 {
		t.Fatal("ordinary filesystem extent path changed", err)
	}
	var foreign types.FextNodeEntry
	foreign.Key.PrivateID, foreign.Val.PhysBlockNum, foreign.Val.LenAndFlags = 78, 1, 4096
	for _, control := range []struct {
		entries []types.FextNodeEntry
		err     error
	}{
		{nil, errors.New("private Fext lookup failure")},
		{nil, nil}, {[]types.FextNodeEntry{foreign}, nil}, {make([]types.FextNodeEntry, 257), nil},
	} {
		calledFS := false
		_, err := lookupForkExtents(77, 16384, func() (types.FSRecords, error) {
			calledFS = true
			return fsLookup()
		}, func() ([]types.FextNodeEntry, error) { return control.entries, control.err })
		if err == nil || calledFS {
			t.Fatal("invalid preferred Fext mapping caused permissive cross-tree fallback", err)
		}
	}
}
