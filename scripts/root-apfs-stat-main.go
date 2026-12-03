// Read-only whole-input inode stat table. No metadata is applied to any host file.
package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"os"

	apfs "github.com/blacktop/go-apfs"
	"github.com/blacktop/go-apfs/pkg/disk"
	"github.com/blacktop/go-apfs/types"
)

type statImage struct {
	device disk.Device
	tree   types.BTreeNodePhys
	root   types.BTreeNodePhys
	before os.FileInfo
	path   string
}

// Record types occupy four bits in the on-disk key. Failure reports retain
// only these fixed numeric counters, never inode IDs, names or values.
func statRecordTypeCounts(records types.FSRecords) [16]uint64 {
	var counts [16]uint64
	for _, record := range records {
		counts[uint8(record.Hdr.GetType())&15]++
	}
	return counts
}

func runInodeStats(args []string) (map[string]any, error) {
	if len(args) != 6 {
		return nil, errors.New("stat_arguments_refused")
	}
	digest, err := hex.DecodeString(args[4])
	if err != nil || len(digest) != sha256.Size {
		return nil, errors.New("stat_request_reference_refused")
	}
	if _, err := os.Lstat(args[5]); !os.IsNotExist(err) {
		return nil, errors.New("stat_output_exists_or_unavailable")
	}
	info, err := os.Lstat(args[3])
	if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 128<<20 {
		return nil, errors.New("stat_request_file_refused")
	}
	input, err := os.Open(args[3])
	if err != nil {
		return nil, errors.New("stat_request_open_failed")
	}
	defer input.Close()
	hash := sha256.New()
	scanner := bufio.NewScanner(io.TeeReader(io.LimitReader(input, (128<<20)+1), hash))
	scanner.Buffer(make([]byte, 4096), 65536)
	var requests []statRequest
	type identity struct {
		component string
		inode     uint64
	}
	seen := map[identity]bool{}
	for scanner.Scan() {
		var request statRequest
		if len(requests) >= 750000 || json.Unmarshal(scanner.Bytes(), &request) != nil ||
			request.Inode == 0 || request.Inode >= 1<<60 || request.Children > 750000 ||
			request.Paths == 0 || request.Paths > 750000 || (request.Kind == 4 && request.Paths != 1) ||
			(request.Component != "OS" && request.Component != "SystemOS" && request.Component != "AppOS") ||
			(request.Kind != 4 && request.Kind != 8 && request.Kind != 10) ||
			(request.Kind != 4 && request.Children != 0) || seen[identity{request.Component, request.Inode}] {
			return nil, errors.New("stat_request_record_refused")
		}
		seen[identity{request.Component, request.Inode}] = true
		requests = append(requests, request)
	}
	after, statErr := input.Stat()
	if scanner.Err() != nil || len(requests) == 0 || statErr != nil || !os.SameFile(info, after) ||
		info.Size() != after.Size() || !info.ModTime().Equal(after.ModTime()) ||
		hex.EncodeToString(hash.Sum(nil)) != args[4] {
		return nil, errors.New("stat_request_changed_or_digest_mismatch")
	}

	sources := map[string]*statImage{}
	for index, component := range []string{"OS", "SystemOS", "AppOS"} {
		before, err := os.Lstat(args[index])
		if err != nil || !before.Mode().IsRegular() || before.Size() <= 0 || before.Size() > 64<<30 {
			return nil, errors.New("stat_image_refused")
		}
		device, err := disk.Open(args[index]) // the pinned implementation uses os.Open, never O_RDWR
		if err != nil {
			return nil, errors.New("stat_image_open_failed")
		}
		defer device.Close()
		if device.GetSize() != uint64(before.Size()) {
			return nil, errors.New("stat_image_size_changed")
		}
		image, err := apfs.NewAPFS(device)
		if err != nil || image == nil || image.Volume == nil || image.Volume.OMap == nil {
			return nil, errors.New("stat_volume_refused")
		}
		omap, ok := image.Volume.OMap.Body.(types.OMap)
		if !ok || omap.Tree == nil {
			return nil, errors.New("stat_omap_refused")
		}
		tree, ok := omap.Tree.Body.(types.BTreeNodePhys)
		if !ok {
			return nil, errors.New("stat_tree_refused")
		}
		// This public value is distinct from APFS's private cached tree. Give
		// each image its own bounded cache, never one keyed across devices.
		if err := tree.EnableNodeCache(256); err != nil {
			return nil, errors.New("stat_tree_cache_refused")
		}
		sources[component] = &statImage{device, tree, image.FSRootBtree, before, args[index]}
	}
	output, err := os.OpenFile(args[5], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("stat_output_exists_or_unavailable")
	}
	defer output.Close()
	digestOut, written := sha256.New(), int64(0)
	write := func(value any) error {
		data, err := json.Marshal(value)
		if err != nil || len(data)+1 > 65536 || int64(len(data)+1) > (128<<20)-written {
			return errors.New("stat_output_budget_refused")
		}
		data = append(data, '\n')
		count, err := io.MultiWriter(output, digestOut).Write(data)
		written += int64(count)
		return err
	}
	if err := write(map[string]any{"schema": "b2l-inode-stat-v1", "columns": statColumns,
		"integers_require_exact_parsing": true, "xattr_values_exported": false,
		"other_xfield_values_exported": false, "copy_fidelity_verified": false}); err != nil {
		return nil, err
	}
	counts, completed := map[string]int{}, 0
	finders, streams, crypto, compressed := 0, 0, 0, 0
	report := map[string]any{"status": "FAILED", "phone_access": false, "flash_clearance": "BLOCKED",
		"filesystem_mounted": false, "metadata_applied": false, "copy_fidelity_verified": false,
		"xattr_values_exported": false, "other_xfield_values_exported": false}
	for _, request := range requests {
		source := sources[request.Component]
		records, err := source.tree.GetFSRecordsForOid(source.device, source.root,
			types.OidT(request.Inode), types.XidT(^uint64(0)))
		if err != nil {
			report["completed_records"] = completed
			return report, errors.New("stat_inode_lookup_failed")
		}
		observation, err := projectInodeStat(request, records)
		if err != nil {
			report["completed_records"] = completed
			report["failed_record_count"] = len(records)
			report["failed_record_type_counts"] = statRecordTypeCounts(records)
			return report, err
		}
		if err := write(observation.values(request.Component)); err != nil {
			return report, err
		}
		counts[request.Component]++
		completed++
		if observation.FinderHex != "" {
			finders++
		}
		if observation.Dstream.DefaultCryptoID != 0 {
			crypto++
		}
		if observation.Metadata.BSDFlags&0x20 != 0 {
			compressed++
		}
		for _, attribute := range observation.Metadata.Xattrs {
			if attribute.Storage == "stream-unread" {
				streams++
			}
		}
	}
	for _, source := range sources {
		after, err := os.Lstat(source.path)
		if err != nil || !os.SameFile(source.before, after) || source.before.Size() != after.Size() ||
			!source.before.ModTime().Equal(after.ModTime()) {
			return report, errors.New("stat_image_changed")
		}
	}
	if output.Sync() != nil || output.Close() != nil {
		return report, errors.New("stat_output_flush_failed")
	}
	report["status"], report["records"], report["component_records"] = "COMPLETE_INODE_STATS_PENDING_READBACK", completed, counts
	report["finder_info_records"], report["stream_xattrs_observed"] = finders, streams
	report["nonzero_dstream_crypto_records"], report["compressed_flag_records"] = crypto, compressed
	report["table_bytes"], report["table_sha256"] = written, hex.EncodeToString(digestOut.Sum(nil))
	return report, nil
}

func main() {
	report, err := runInodeStats(os.Args[1:])
	if report == nil {
		report = map[string]any{"status": "FAILED"}
	}
	if err != nil {
		report["error"] = err.Error()
	}
	if json.NewEncoder(os.Stdout).Encode(report) != nil || err != nil {
		os.Exit(1)
	}
}
