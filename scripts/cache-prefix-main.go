// Sparse acquisition with explicit metadata/function modes and no binary export.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"os"
	"strings"
	"time"

	apfs "github.com/blacktop/go-apfs"
	"github.com/blacktop/go-apfs/pkg/disk/dmg"
	"github.com/blacktop/go-apfs/types"
	"github.com/blacktop/ipsw/internal/download"
	"github.com/blacktop/ipsw/pkg/aea"
)

const (
	memberOffset = int64(8184688763)
	memberBytes  = int64(2415919104)
	envelopeHash = "9348e73864d9f5970992a8750b8043ff8015de537d8dc04b5e903b9ca74a3e85"
)

func imageReader(source io.ReaderAt, size int64) (io.ReaderAt, int64, string, error) {
	if size < 4096 || size > 16<<30 {
		return nil, 0, "", errors.New("systemos_layout_refused")
	}
	kind := "naked_apfs"
	footer := make([]byte, 4)
	if _, err := source.ReadAt(footer, size-512); err != nil {
		return nil, 0, "", err
	}
	if string(footer) == "koly" {
		image, err := dmg.NewDMG(io.NewSectionReader(source, 0, size))
		if err != nil {
			return nil, 0, "", err
		}
		if err := image.Load(); err != nil {
			return nil, 0, "", err
		}
		source, size, kind = image, int64(image.GetSize()), "udif_apfs"
	}
	header := make([]byte, 64)
	if _, err := source.ReadAt(header, 0); err != nil {
		return nil, 0, "", err
	}
	// No generic disk extraction, mounting or whole-image fallback.
	if string(header[32:36]) != "NXSB" || size < 4096 || size > 16<<30 {
		return nil, 0, "", errors.New("systemos_layout_refused")
	}
	return source, size, kind, nil
}

func acquire(args []string, report map[string]any) (err error) {
	defer func() {
		if recover() != nil {
			err = errors.New("reader_panicked")
		}
	}()
	report["phase"] = "arguments"
	if len(args) != 2 && (len(args) != 3 || (args[2] != "family" && args[2] != "spawn")) {
		return errors.New("arguments_refused")
	}
	transport := &http.Transport{DisableCompression: true, ResponseHeaderTimeout: 30 * time.Second, MaxConnsPerHost: 2}
	defer transport.CloseIdleConnections()
	bounded := &boundedTransport{base: transport}
	client := &http.Client{Transport: bounded, Timeout: 120 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error {
		return errors.New("archive_redirect_refused")
	}}
	report["phase"] = "archive_ranges"
	remote, err := download.NewRangeReader(archiveURL, &download.RemoteConfig{Client: client})
	if err != nil {
		return err
	}
	defer func() {
		requests, transferred := remote.Stats()
		report["range_requests"], report["fetched_bytes"] = requests, transferred
	}()
	if remote.Size() != archiveSize {
		return errors.New("archive_response_refused")
	}
	var source io.ReaderAt = io.NewSectionReader(remote, memberOffset, memberBytes)
	report["phase"] = "systemos_envelope"
	prefix := make([]byte, 2172)
	if _, err := io.ReadFull(io.NewSectionReader(source, 0, int64(len(prefix))), prefix); err != nil {
		return err
	}
	digest := sha256.Sum256(prefix)
	if hex.EncodeToString(digest[:]) != envelopeHash {
		return errors.New("systemos_prefix_mismatch")
	}
	metadata, err := aea.ReadMetadata(source, memberBytes)
	if err != nil {
		return err
	}
	pem, err := restorePEM(metadata, args[0])
	if err != nil {
		return err
	}
	report["phase"] = "aea_authentication"
	// Explicit PEM bytes prevent the library's embedded/online-key fallback.
	key, err := metadata.SymmetricKey(pem, "", "", false)
	if err != nil {
		return err
	}
	decoded, err := aea.NewReader(source, memberBytes, key)
	if err != nil {
		return err
	}
	report["phase"] = "systemos_apfs"
	source, size, kind, err := imageReader(decoded, decoded.Size())
	if err != nil {
		return err
	}
	report["image_format"] = kind
	filesystem, err := apfs.OpenReader(source, size)
	if err != nil {
		return err
	}
	report["phase"] = "physical_cache_lookup"
	lookup := func(id uint64) ([]physicalEntry, error) {
		entries, err := filesystem.ReadDirID(id)
		if err != nil {
			return nil, err
		}
		result := make([]physicalEntry, len(entries))
		for i, entry := range entries {
			result[i] = physicalEntry{entry.Name, entry.ID, entry.Type}
		}
		return result, nil
	}
	entry, variant, err := selectCache(lookup, types.ROOT_DIR_INO_NUM)
	if err != nil {
		return err
	}
	file, err := filesystem.OpenFileID(entry.ID)
	if err != nil {
		return err
	}
	if !file.Mode.IsRegular() {
		return errors.New("physical_cache_type_refused")
	}
	report["phase"] = "cache_prefix"
	receipt, err := writeCachePrefix(file, file.Size, args[1])
	if err != nil {
		return err
	}
	report["prefix"], report["path_variant"] = receipt, variant
	if len(args) == 3 {
		report["phase"] = "cache_family_metadata"
		observed := map[string]any{}
		var view *spawnView
		if args[2] == "spawn" {
			view = &spawnView{}
		}
		family, err := probeCacheFamily(filesystem, file, variant, observed, view)
		if len(observed) > 0 {
			report["family_observation"] = observed
		}
		if err != nil {
			return err
		}
		report["family"] = family
		if view != nil {
			report["phase"] = "spawn_function_metadata"
			observation := map[string]any{}
			spawn, err := probeSpawn(view, file, file.Size, observation)
			if len(observation) > 0 {
				report["spawn_observation"] = observation
			}
			if err != nil {
				return err
			}
			report["spawn"] = spawn
		}
		report["phase"] = "cache_prefix"
	}
	report["status"] = "READ_ONLY_CACHE_PREFIX_READ"
	return nil
}

func errorCategory(err error) string {
	for _, code := range []string{"arguments_refused", "archive_request_refused", "archive_response_refused",
		"archive_read_budget_exceeded", "systemos_layout_refused", "systemos_prefix_mismatch",
		"restore_key_file_refused", "physical_cache_missing", "physical_cache_path_ambiguous",
		"physical_cache_type_refused", "cache_file_size_refused", "prefix_output_exists_or_unavailable",
		"prefix_write_failed", "reader_panicked", "family_main_prefix_mismatch", "family_table_refused",
		"family_directory_refused", "family_member_missing_or_ambiguous", "family_header_refused",
		"family_suffix_refused", "family_suffix_or_identity_refused", "family_member_header_refused",
		"family_member_table_refused", "family_member_mapping_refused", "family_slide_extent_refused",
		"family_member_mapping_overlap", "family_slide_header_refused", "family_member_vm_offset_refused",
		"family_global_mapping_overlap", "spawn_read_extent_refused", "spawn_vm_mapping_refused",
		"spawn_image_table_refused", "spawn_image_missing_or_ambiguous", "spawn_macho_commands_refused",
		"spawn_linkedit_extent_refused", "spawn_install_identity_refused", "spawn_uleb_refused",
		"spawn_export_trie_refused", "spawn_export_flags_refused", "spawn_export_missing",
		"spawn_function_starts_refused", "spawn_export_not_function_start",
		"spawn_function_budget_refused", "spawn_operand_budget_refused",
		"spawn_setter_catalog_refused", "spawn_setter_read_budget_refused"} {
		if strings.Contains(err.Error(), code) {
			return code
		}
	}
	if strings.Contains(err.Error(), "HMAC") {
		return "aea_authentication_refused"
	}
	if strings.Contains(err.Error(), "unsupported APFS") {
		return "apfs_layout_refused"
	}
	return "reader_or_io_failed"
}

func main() {
	report := map[string]any{"status": "FAILED", "binary_or_key_exported": false, "full_cache_read": false}
	if err := acquire(os.Args[1:], report); err != nil {
		report["error"] = errorCategory(err)
	}
	json.NewEncoder(os.Stdout).Encode(report)
	if report["status"] == "FAILED" {
		os.Exit(1)
	}
}
