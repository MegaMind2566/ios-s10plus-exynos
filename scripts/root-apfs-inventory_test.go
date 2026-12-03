// Original inert tree fixtures, not APFS or Apple data.
package main

import (
	"errors"
	"fmt"
	"io/fs"
	"reflect"
	"testing"
)

func inventoryFixture() inventorySource {
	return inventorySource{
		readDir: func(id uint64) ([]inventoryEntry, error) {
			switch id {
			case 2:
				return []inventoryEntry{{"bin", 3, 4}, {"link", 11, 10}, {"alias", 10, 8}}, nil
			case 3:
				return []inventoryEntry{{"tool", 10, 8}}, nil
			}
			return nil, errors.New("original fixture directory failure")
		},
		openFile: func(id uint64) (inventoryFile, error) {
			if id != 10 {
				return inventoryFile{}, errors.New("original fixture file failure")
			}
			return inventoryFile{100, 0755}, nil
		},
		readlink: func(id uint64) (string, error) { return "/bin/tool", nil },
	}
}

func TestInventoryCountsUniqueDataAndNeverFollowsSymlinks(t *testing.T) {
	var paths []string
	summary, err := walkInventory(2, inventoryFixture(), defaultInventoryLimits(), func(rec inventoryRecord) error {
		paths = append(paths, rec.Path)
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	if summary.Entries != 5 || summary.Directories != 2 || summary.RegularPaths != 2 ||
		summary.UniqueRegularFiles != 1 || summary.HardlinkAliases != 1 || summary.Symlinks != 1 ||
		summary.UniqueRegularBytes != 100 || summary.RegularBytesByPath != 200 {
		t.Fatalf("unexpected footprint: %+v", summary)
	}
	if !reflect.DeepEqual(paths, []string{"/", "/alias", "/bin", "/bin/tool", "/link"}) {
		t.Fatalf("non-deterministic physical traversal: %q", paths)
	}
	if summary.OwnershipAvailable || summary.XattrsAvailable || summary.FileContentsHashed || summary.CopyFidelityVerified {
		t.Fatal("limited reader metadata became a copy-fidelity claim")
	}
}

func TestInventoryRefusesBadNamesDuplicateChildrenAndDirectoryAliases(t *testing.T) {
	for _, entries := range [][]inventoryEntry{
		{{"..", 10, 8}}, {{"a/b", 10, 8}}, {{"bad\x00name", 10, 8}},
		{{"same", 10, 8}, {"same", 11, 10}}, {{"cycle", 2, 4}},
		{{"dir", 3, 4}, {"alias-dir", 3, 4}}, {{"unknown", 4, 99}},
		{{"file", 10, 8}, {"contradiction", 10, 10}},
	} {
		source := inventoryFixture()
		base := source.readDir
		source.readDir = func(id uint64) ([]inventoryEntry, error) {
			if id == 2 {
				return entries, nil
			}
			return base(id)
		}
		if _, err := walkInventory(2, source, defaultInventoryLimits(), func(inventoryRecord) error { return nil }); err == nil {
			t.Fatalf("invalid physical entries accepted: %+v", entries)
		}
	}
}

func TestInventoryEntryDepthPathFileAndUniqueByteBoundaries(t *testing.T) {
	base := defaultInventoryLimits()
	for _, change := range []func(*inventoryLimits){
		func(l *inventoryLimits) { l.Entries = 4 },
		func(l *inventoryLimits) { l.Depth = 1 },
		func(l *inventoryLimits) { l.PathBytes = 8 },
		func(l *inventoryLimits) { l.NameBytes = 4 },
		func(l *inventoryLimits) { l.FileBytes = 99 },
		func(l *inventoryLimits) { l.UniqueBytes = 99 },
		func(l *inventoryLimits) { l.LinkBytes = 8 },
	} {
		limits := base
		change(&limits)
		if _, err := walkInventory(2, inventoryFixture(), limits, func(inventoryRecord) error { return nil }); err == nil {
			t.Fatalf("limit not enforced: %+v", limits)
		}
	}
	exact := inventoryLimits{Entries: 5, Depth: 2, PathBytes: 9, NameBytes: 5, FileBytes: 100, UniqueBytes: 100, LinkBytes: 9}
	if _, err := walkInventory(2, inventoryFixture(), exact, func(inventoryRecord) error { return nil }); err != nil {
		t.Fatal("exact boundaries refused:", err)
	}
}

func TestInventoryPropagatesReadOrOutputFailureAndRefusesWrongFileMode(t *testing.T) {
	source := inventoryFixture()
	source.openFile = func(uint64) (inventoryFile, error) { return inventoryFile{100, fs.ModeDir | 0755}, nil }
	if _, err := walkInventory(2, source, defaultInventoryLimits(), func(inventoryRecord) error { return nil }); err == nil {
		t.Fatal("directory inode accepted as a regular file")
	}
	source = inventoryFixture()
	source.readlink = func(uint64) (string, error) { return "", errors.New("original fixture failure") }
	if _, err := walkInventory(2, source, defaultInventoryLimits(), func(inventoryRecord) error { return nil }); err == nil {
		t.Fatal("failed symlink read accepted")
	}
	if _, err := walkInventory(2, inventoryFixture(), defaultInventoryLimits(), func(inventoryRecord) error {
		return errors.New("original fixture output failure")
	}); err == nil {
		t.Fatal("failed inventory output accepted")
	}
}

func TestOwnerApprovedEntryBoundaryAndUnchangedOtherLimits(t *testing.T) {
	limits := defaultInventoryLimits()
	if limits.Entries != 750000 || limits.Depth != 64 || limits.PathBytes != 4096 ||
		limits.NameBytes != 255 || limits.LinkBytes != 4096 || limits.FileBytes != 16<<30 ||
		limits.UniqueBytes != 64<<30 {
		t.Fatal("approved entry limit or another unchanged bound differs")
	}
	children := make([]inventoryEntry, limits.Entries-1, limits.Entries)
	for index := range children {
		children[index] = inventoryEntry{fmt.Sprintf("f%06d", index), 10, 8}
	}
	source := inventorySource{
		readDir:  func(uint64) ([]inventoryEntry, error) { return children, nil },
		openFile: func(uint64) (inventoryFile, error) { return inventoryFile{0, 0644}, nil },
		readlink: func(uint64) (string, error) { return "", errors.New("must not follow links") },
	}
	summary, err := walkInventory(2, source, limits, func(inventoryRecord) error { return nil })
	if err != nil || summary.Entries != limits.Entries || summary.UniqueRegularFiles != 1 {
		t.Fatal("exact approved entry boundary refused")
	}
	children = append(children, inventoryEntry{"one-more", 10, 8})
	if _, err := walkInventory(2, source, limits, func(inventoryRecord) error { return nil }); err == nil {
		t.Fatal("entry immediately above the approved boundary accepted")
	}
}
