// Original filesystem/prefix fixtures; no mounted image or Apple cache.
package main

import (
	"bytes"
	"encoding/base64"
	"encoding/json"
	"errors"
	"io"
	"os"
	"path/filepath"
	"testing"
)

func testDirectory() map[uint64][]physicalEntry {
	return map[uint64][]physicalEntry{
		2: {{"System", 3, 4}},
		3: {{"Library", 4, 4}},
		4: {{"Caches", 5, 4}, {"dyld", 9, 4}},
		5: {{"com.apple.dyld", 6, 4}},
		6: {{"dyld_shared_cache_arm64e", 100, 8}},
	}
}

func directoryReader(entries map[uint64][]physicalEntry) directoryLookup {
	return func(id uint64) ([]physicalEntry, error) { return entries[id], nil }
}

func TestUniquePhysicalCachePath(t *testing.T) {
	entry, variant, err := selectCache(directoryReader(testDirectory()), 2)
	if err != nil || entry.ID != 100 || variant != 0 {
		t.Fatal("expected unique physical iPhone cache")
	}
}

func TestAliasesDuplicatesAndAmbiguousPaths(t *testing.T) {
	entries := testDirectory()
	entries[6][0].Kind = 10 // Symlink: never resolve its target.
	if _, _, err := selectCache(directoryReader(entries), 2); !errors.Is(err, missingPath) {
		t.Fatal("symlink-only path accepted")
	}
	entries[9] = []physicalEntry{{"dyld_shared_cache_arm64e", 200, 8}}
	if entry, variant, err := selectCache(directoryReader(entries), 2); err != nil || variant != 1 || entry.ID != 200 {
		t.Fatal("alias should not hide a distinct physical path")
	}
	entries[6][0].Kind = 8
	if _, _, err := selectCache(directoryReader(entries), 2); err == nil {
		t.Fatal("two physical paths accepted")
	}
	entries = testDirectory()
	entries[2] = append(entries[2], entries[2][0])
	if _, _, err := selectCache(directoryReader(entries), 2); err == nil {
		t.Fatal("duplicate directory name accepted")
	}
}

type readSpy struct {
	reader io.ReaderAt
	calls  int
}

func (s *readSpy) ReadAt(p []byte, offset int64) (int, error) {
	if offset != 0 || len(p) > 65536 {
		return 0, errors.New("fixture_read_outside_prefix")
	}
	s.calls++
	return s.reader.ReadAt(p, offset)
}

func TestOnlyPrefixIsReadAndPublishedWithMetadata(t *testing.T) {
	source := &readSpy{reader: bytes.NewReader(bytes.Repeat([]byte{0x42}, 65536))}
	output := filepath.Join(t.TempDir(), "prefix")
	report, err := writeCachePrefix(source, 1<<30, output)
	if err != nil {
		t.Fatal(err)
	}
	data, err := os.ReadFile(filepath.Join(output, "cache-prefix.bin"))
	if err != nil || len(data) != 65536 || source.calls != 1 || report.FileBytes != 1<<30 ||
		report.PrefixBytes != 65536 || len(report.PrefixSHA256) != 64 {
		t.Fatal("prefix bounds or receipt mismatch")
	}
}

func TestExistingOutputRefusesWithoutReadingOrOverwriting(t *testing.T) {
	output := t.TempDir()
	marker := filepath.Join(output, "owner.fixture")
	os.WriteFile(marker, []byte("retain"), 0600)
	source := &readSpy{reader: bytes.NewReader(make([]byte, 65536))}
	if _, err := writeCachePrefix(source, 1<<30, output); err == nil || source.calls != 0 {
		t.Fatal("existing output used")
	}
	if data, err := os.ReadFile(marker); err != nil || string(data) != "retain" {
		t.Fatal("existing output changed")
	}
}

func TestIncompletePrefixOrUnsupportedFileSizeCannotBeAccepted(t *testing.T) {
	for _, size := range []int64{65535, 16<<30 + 1, 1 << 30} {
		output := filepath.Join(t.TempDir(), "prefix")
		if _, err := writeCachePrefix(bytes.NewReader(make([]byte, 65535)), size, output); err == nil {
			t.Fatal("short prefix or invalid file accepted")
		}
		if _, err := os.Lstat(output); !os.IsNotExist(err) {
			t.Fatal("failed read created accepted output")
		}
	}
}

func TestExplicitRestoreKeyFileUsesOnlyTheMatchingCanonicalIdentifier(t *testing.T) {
	name := base64.URLEncoding.EncodeToString(make([]byte, 32))
	filename := filepath.Join(t.TempDir(), "key.fixture.json")
	data, _ := json.Marshal(map[string][]byte{name: []byte("original-key-format-fixture")})
	os.WriteFile(filename, data, 0600)
	metadata := map[string][]byte{"com.apple.wkms.fcs-key-url": []byte("https://wkms-public.apple.com/fcs-keys/" + name)}
	pem, err := restorePEM(metadata, filename)
	if err != nil || string(pem) != "original-key-format-fixture" {
		t.Fatal("explicit restore-key selection failed")
	}
}

func TestWrongKeyIdentityEmbeddedKeyAndOversizedKeyFileRefuse(t *testing.T) {
	name := base64.URLEncoding.EncodeToString(make([]byte, 32))
	filename := filepath.Join(t.TempDir(), "key.fixture.json")
	data, _ := json.Marshal(map[string][]byte{name: []byte("original-key-format-fixture")})
	os.WriteFile(filename, data, 0600)
	for _, metadata := range []map[string][]byte{
		{"com.apple.wkms.fcs-key-url": []byte("https://unexpected.invalid/" + name)},
		{"com.apple.wkms.fcs-key-url": []byte("https://wkms-public.apple.com/fcs-keys/SHORT")},
		{"com.apple.wkms.fcs-key-url": []byte("https://wkms-public.apple.com/fcs-keys/" + name), "encryption_key": []byte("00")},
	} {
		if _, err := restorePEM(metadata, filename); err == nil {
			t.Fatal("unexpected key identity accepted")
		}
	}
	os.WriteFile(filename, make([]byte, 16385), 0600)
	if _, err := restorePEM(nil, filename); err == nil {
		t.Fatal("oversized restore-key file accepted")
	}
}
