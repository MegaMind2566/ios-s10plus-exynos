// Original physical-path selection and bounded prefix publication.
package main

import (
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"os"
	"strings"
)

type physicalEntry struct {
	Name string
	ID   uint64
	Kind uint16
}

type directoryLookup func(uint64) ([]physicalEntry, error)

var missingPath = errors.New("physical_cache_missing")
var cachePaths = [][]string{
	{"System", "Library", "Caches", "com.apple.dyld", "dyld_shared_cache_arm64e"},
	{"System", "Library", "dyld", "dyld_shared_cache_arm64e"},
}

func lookupPhysical(read directoryLookup, root uint64, parts []string) (physicalEntry, error) {
	entry := physicalEntry{ID: root, Kind: 4}
	for index, name := range parts {
		children, err := read(entry.ID)
		if err != nil {
			return physicalEntry{}, err
		}
		matches := 0
		for _, child := range children {
			if child.Name == name {
				entry = child
				matches++
			}
		}
		if matches == 0 {
			return physicalEntry{}, missingPath
		}
		if matches != 1 {
			return physicalEntry{}, errors.New("physical_cache_path_ambiguous")
		}
		expected := uint16(4)
		if index == len(parts)-1 {
			expected = 8
		}
		// Ignore aliases rather than following either their absolute or relative target.
		if entry.Kind != expected {
			return physicalEntry{}, missingPath
		}
	}
	return entry, nil
}

func selectCache(read directoryLookup, root uint64) (physicalEntry, int, error) {
	var selected physicalEntry
	variant := -1
	for index, parts := range cachePaths {
		entry, err := lookupPhysical(read, root, parts)
		if errors.Is(err, missingPath) {
			continue
		}
		if err != nil {
			return physicalEntry{}, -1, err
		}
		if variant != -1 {
			return physicalEntry{}, -1, errors.New("physical_cache_path_ambiguous")
		}
		selected, variant = entry, index
	}
	if variant == -1 {
		return physicalEntry{}, -1, missingPath
	}
	return selected, variant, nil
}

type prefixReceipt struct {
	FileBytes    int64  `json:"file_bytes"`
	PrefixBytes  int    `json:"prefix_bytes"`
	PrefixSHA256 string `json:"prefix_sha256"`
}

func writeCachePrefix(source io.ReaderAt, fileBytes int64, output string) (prefixReceipt, error) {
	var receipt prefixReceipt
	if source == nil || fileBytes < 65536 || fileBytes > 16<<30 {
		return receipt, errors.New("cache_file_size_refused")
	}
	if _, err := os.Lstat(output); !os.IsNotExist(err) {
		return receipt, errors.New("prefix_output_exists_or_unavailable")
	}
	data := make([]byte, 65536)
	if _, err := io.ReadFull(io.NewSectionReader(source, 0, int64(len(data))), data); err != nil {
		return receipt, err
	}
	if err := os.Mkdir(output, 0700); err != nil {
		return receipt, err
	}
	root, err := os.OpenRoot(output)
	if err != nil {
		return receipt, err
	}
	defer root.Close()
	file, err := root.OpenFile("cache-prefix.partial", os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return receipt, err
	}
	n, writeErr := file.Write(data)
	closeErr := file.Close()
	if writeErr != nil || n != len(data) || closeErr != nil {
		return receipt, errors.New("prefix_write_failed")
	}
	if err := root.Rename("cache-prefix.partial", "cache-prefix.bin"); err != nil {
		return receipt, err
	}
	digest := sha256.Sum256(data)
	return prefixReceipt{fileBytes, len(data), hex.EncodeToString(digest[:])}, nil
}

func restorePEM(metadata map[string][]byte, filename string) ([]byte, error) {
	info, err := os.Lstat(filename)
	if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 16384 {
		return nil, errors.New("restore_key_file_refused")
	}
	file, err := os.Open(filename)
	if err != nil {
		return nil, err
	}
	defer file.Close()
	info, err = file.Stat()
	if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 16384 {
		return nil, errors.New("restore_key_file_refused")
	}
	data, err := io.ReadAll(io.LimitReader(file, 16385))
	if err != nil || len(data) > 16384 {
		return nil, errors.New("restore_key_file_refused")
	}
	var keys map[string][]byte
	if err := json.Unmarshal(data, &keys); err != nil || len(keys) != 1 {
		return nil, errors.New("restore_key_file_refused")
	}
	prefix := "https://wkms-public.apple.com/fcs-keys/"
	identifier, ok := strings.CutPrefix(string(metadata["com.apple.wkms.fcs-key-url"]), prefix)
	decoded, err := base64.URLEncoding.DecodeString(identifier)
	if !ok || err != nil || len(decoded) != 32 || base64.URLEncoding.EncodeToString(decoded) != identifier ||
		len(metadata["encryption_key"]) != 0 || len(keys[identifier]) == 0 || len(keys[identifier]) > 8192 {
		return nil, errors.New("restore_key_file_refused")
	}
	return keys[identifier], nil
}
