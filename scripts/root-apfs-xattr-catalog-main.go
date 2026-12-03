// Read-only private catalog of attributes selected by the accepted numeric table.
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

func runXattrCatalog(args []string) (map[string]any, error) {
	if len(args) != 6 {
		return nil, errors.New("catalog_arguments_refused")
	}
	digest, err := hex.DecodeString(args[4])
	if err != nil || len(digest) != sha256.Size {
		return nil, errors.New("catalog_request_reference_refused")
	}
	if _, err := os.Lstat(args[5]); !os.IsNotExist(err) {
		return nil, errors.New("catalog_output_exists_or_unavailable")
	}
	before, err := os.Lstat(args[3])
	if err != nil || !before.Mode().IsRegular() || before.Size() <= 0 || before.Size() > 128<<20 {
		return nil, errors.New("catalog_request_file_refused")
	}
	input, err := os.Open(args[3])
	if err != nil {
		return nil, errors.New("catalog_request_open_failed")
	}
	defer input.Close()
	hash := sha256.New()
	scanner := bufio.NewScanner(io.TeeReader(io.LimitReader(input, (128<<20)+1), hash))
	scanner.Buffer(make([]byte, 4096), 65536)
	var requests []catalogRequest
	type identity struct {
		component string
		inode     uint64
	}
	seen := map[identity]bool{}
	for scanner.Scan() {
		var request catalogRequest
		if len(requests) == 750000 || json.Unmarshal(scanner.Bytes(), &request) != nil ||
			request.Stat.Inode == 0 || request.Stat.Inode >= 1<<60 || request.Stat.Children > 750000 ||
			request.Stat.Paths == 0 || request.Stat.Paths > 750000 ||
			(request.Stat.Kind == 4 && request.Stat.Paths != 1) ||
			(request.Stat.Component != "OS" && request.Stat.Component != "SystemOS" && request.Stat.Component != "AppOS") ||
			(request.Stat.Kind != 4 && request.Stat.Kind != 8 && request.Stat.Kind != 10) ||
			(request.Stat.Kind != 4 && request.Stat.Children != 0) ||
			request.Attributes == 0 || request.Attributes > 64 || request.Streams > request.Attributes ||
			request.Compression > 1 || request.ResourceForks > 1 || request.FileBytes > 16<<30 ||
			(request.Stat.Kind != 8 && request.FileBytes != 0) ||
			seen[identity{request.Stat.Component, request.Stat.Inode}] {
			return nil, errors.New("catalog_request_record_refused")
		}
		seen[identity{request.Stat.Component, request.Stat.Inode}] = true
		requests = append(requests, request)
	}
	after, statErr := input.Stat()
	if scanner.Err() != nil || len(requests) == 0 || statErr != nil || !os.SameFile(before, after) ||
		before.Size() != after.Size() || !before.ModTime().Equal(after.ModTime()) ||
		hex.EncodeToString(hash.Sum(nil)) != args[4] {
		return nil, errors.New("catalog_request_changed_or_digest_mismatch")
	}
	type source struct {
		device disk.Device
		tree   types.BTreeNodePhys
		root   types.BTreeNodePhys
		before os.FileInfo
		path   string
	}
	sources := map[string]*source{}
	for index, component := range []string{"OS", "SystemOS", "AppOS"} {
		info, err := os.Lstat(args[index])
		if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 64<<30 {
			return nil, errors.New("catalog_image_refused")
		}
		device, err := disk.Open(args[index]) // unchanged pin: read-only os.Open
		if err != nil {
			return nil, errors.New("catalog_image_open_failed")
		}
		defer device.Close()
		if device.GetSize() != uint64(info.Size()) {
			return nil, errors.New("catalog_image_size_changed")
		}
		image, err := apfs.NewAPFS(device)
		if err != nil || image == nil || image.Volume == nil || image.Volume.OMap == nil ||
			image.Container == nil || image.Container.BlockSize != 4096 {
			return nil, errors.New("catalog_volume_refused")
		}
		omap, ok := image.Volume.OMap.Body.(types.OMap)
		if !ok || omap.Tree == nil {
			return nil, errors.New("catalog_omap_refused")
		}
		tree, ok := omap.Tree.Body.(types.BTreeNodePhys)
		if !ok || tree.EnableNodeCache(256) != nil {
			return nil, errors.New("catalog_tree_or_cache_refused")
		}
		sources[component] = &source{device, tree, image.FSRootBtree, info, args[index]}
	}
	output, err := os.OpenFile(args[5], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("catalog_output_exists_or_unavailable")
	}
	defer output.Close()
	digestOut, written := sha256.New(), int64(0)
	write := func(value any) error {
		data, err := json.Marshal(value)
		if err != nil || len(data)+1 > 65536 || int64(len(data)+1) > (128<<20)-written {
			return errors.New("catalog_output_budget_refused")
		}
		data = append(data, '\n')
		count, err := io.MultiWriter(output, digestOut).Write(data)
		written += int64(count)
		if err != nil || count != len(data) {
			return errors.New("catalog_output_write_failed")
		}
		return nil
	}
	if err := write(map[string]any{"schema": "b2l-xattr-catalog-v1", "xattr_values_exported": false,
		"stream_values_read": false, "embedded_values_hashed": true, "copy_fidelity_verified": false}); err != nil {
		return nil, err
	}
	completed, attributes, streams := 0, 0, 0
	var largestStream uint64
	counts, classes := map[string]int{}, map[string]int{}
	report := map[string]any{"status": "FAILED", "phone_access": false, "flash_clearance": "BLOCKED",
		"metadata_applied": false, "filesystem_mounted": false, "xattr_values_exported": false,
		"stream_values_read": false, "copy_fidelity_verified": false}
	for _, request := range requests {
		source := sources[request.Stat.Component]
		records, err := source.tree.GetFSRecordsForOid(source.device, source.root,
			types.OidT(request.Stat.Inode), types.XidT(^uint64(0)))
		if err != nil {
			report["completed_records"] = completed
			return report, errors.New("catalog_inode_lookup_failed")
		}
		observation, err := projectXattrCatalog(request, records)
		if err != nil {
			report["completed_records"], report["failed_record_count"] = completed, len(records)
			return report, err
		}
		if err := write(observation); err != nil {
			return report, err
		}
		for _, attribute := range observation.Attributes {
			attributes++
			category := "other"
			switch attribute.Name {
			case types.XATTR_DECMPFS_EA_NAME:
				category = "compression"
			case types.XATTR_RESOURCEFORK_EA_NAME:
				category = "resource_fork"
			case types.XATTR_SYMLINK_EA_NAME:
				category = "symlink"
			}
			classes[category]++
			if attribute.Storage == "stream-unread" {
				streams++
				largestStream = max(largestStream, attribute.Bytes)
			}
		}
		counts[request.Stat.Component]++
		completed++
	}
	for _, source := range sources {
		after, err := os.Lstat(source.path)
		if err != nil || !os.SameFile(source.before, after) || source.before.Size() != after.Size() ||
			!source.before.ModTime().Equal(after.ModTime()) {
			return report, errors.New("catalog_image_changed")
		}
	}
	if output.Sync() != nil || output.Close() != nil {
		return report, errors.New("catalog_output_flush_failed")
	}
	report["status"], report["records"] = "COMPLETE_XATTR_CATALOG_PENDING_READBACK", completed
	report["component_records"], report["attribute_categories"] = counts, classes
	report["attributes"], report["stream_attributes"], report["largest_declared_stream_bytes"] = attributes, streams, largestStream
	report["catalog_bytes"], report["catalog_sha256"] = written, hex.EncodeToString(digestOut.Sum(nil))
	return report, nil
}

func main() {
	report, err := runXattrCatalog(os.Args[1:])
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
