// Export only small catalog-selected raw decmpfs values, never ResourceForks.
package main

import (
	"bufio"
	"bytes"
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

type smallAttributeImage struct {
	device disk.Device
	tree   types.BTreeNodePhys
	root   types.BTreeNodePhys
	fext   *types.BTreeNodePhys
	before os.FileInfo
	path   string
}

func (source *smallAttributeImage) extents(streamID uint64) ([]streamExtent, error) {
	records, err := source.tree.GetFSRecordsForOid(source.device, source.root,
		types.OidT(streamID), types.XidT(^uint64(0)))
	if err != nil || len(records) > 256 {
		return nil, errors.New("small_attribute_extent_lookup_refused")
	}
	hasExtents := false
	for _, record := range records {
		hasExtents = hasExtents || record.Hdr.GetType() == types.APFS_TYPE_FILE_EXTENT
	}
	var fext []types.FextNodeEntry
	if !hasExtents && source.fext != nil {
		fext, err = source.fext.GetFextRecordsForPrivateID(source.device, streamID)
		if err != nil {
			return nil, errors.New("small_attribute_fext_lookup_failed")
		}
	}
	return smallAttributeExtents(streamID, uint64(source.before.Size()), records, fext)
}

func runSmallCompressionValues(args []string) (map[string]any, error) {
	if len(args) != 7 {
		return nil, errors.New("small_compression_arguments_refused")
	}
	digest, err := hex.DecodeString(args[4])
	if err != nil || len(digest) != sha256.Size {
		return nil, errors.New("small_compression_request_reference_refused")
	}
	for _, path := range args[5:] {
		if _, err := os.Lstat(path); !os.IsNotExist(err) {
			return nil, errors.New("small_compression_output_exists_or_unavailable")
		}
	}
	before, err := os.Lstat(args[3])
	if err != nil || !before.Mode().IsRegular() || before.Size() <= 0 || before.Size() > 8<<20 {
		return nil, errors.New("small_compression_request_file_refused")
	}
	input, err := os.Open(args[3])
	if err != nil {
		return nil, errors.New("small_compression_request_open_failed")
	}
	defer input.Close()
	hash := sha256.New()
	scanner := bufio.NewScanner(io.TeeReader(io.LimitReader(input, (8<<20)+1), hash))
	scanner.Buffer(make([]byte, 4096), 65536)
	var requests []smallCompressionRequest
	for scanner.Scan() {
		var request smallCompressionRequest
		if len(requests) == 4096 || json.Unmarshal(scanner.Bytes(), &request) != nil {
			return nil, errors.New("small_compression_request_record_refused")
		}
		requests = append(requests, request)
	}
	after, statErr := input.Stat()
	if scanner.Err() != nil || statErr != nil || !os.SameFile(before, after) ||
		before.Size() != after.Size() || !before.ModTime().Equal(after.ModTime()) ||
		hex.EncodeToString(hash.Sum(nil)) != args[4] {
		return nil, errors.New("small_compression_request_changed_or_digest_mismatch")
	}
	expectedBytes, err := validateSmallCompressionRequests(requests)
	if err != nil {
		return nil, err
	}
	sources := map[string]*smallAttributeImage{}
	for index, component := range []string{"OS", "SystemOS", "AppOS"} {
		info, err := os.Lstat(args[index])
		if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 64<<30 {
			return nil, errors.New("small_compression_image_refused")
		}
		device, err := disk.Open(args[index]) // unchanged pin opens read-only
		if err != nil {
			return nil, errors.New("small_compression_image_open_failed")
		}
		defer device.Close()
		if device.GetSize() != uint64(info.Size()) {
			return nil, errors.New("small_compression_image_size_changed")
		}
		image, err := apfs.NewAPFS(device)
		if err != nil || image == nil || image.Container == nil || image.Container.BlockSize != 4096 ||
			image.Volume == nil || image.Volume.OMap == nil {
			return nil, errors.New("small_compression_volume_refused")
		}
		omap, ok := image.Volume.OMap.Body.(types.OMap)
		if !ok || omap.Tree == nil {
			return nil, errors.New("small_compression_omap_refused")
		}
		tree, ok := omap.Tree.Body.(types.BTreeNodePhys)
		if !ok || tree.EnableNodeCache(256) != nil {
			return nil, errors.New("small_compression_tree_or_cache_refused")
		}
		source := &smallAttributeImage{device: device, tree: tree, root: image.FSRootBtree, before: info, path: args[index]}
		if image.Volume.FextTree != nil {
			fext, ok := image.Volume.FextTree.Body.(types.BTreeNodePhys)
			if !ok || fext.EnableNodeCache(256) != nil {
				return nil, errors.New("small_compression_fext_tree_refused")
			}
			source.fext = &fext
		}
		sources[component] = source
	}
	blob, err := os.OpenFile(args[5], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("small_compression_output_exists_or_unavailable")
	}
	defer blob.Close()
	index, err := os.OpenFile(args[6], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("small_compression_output_exists_or_unavailable")
	}
	defer index.Close()
	blobHash, indexHash := sha256.New(), sha256.New()
	var blobBytes, indexBytes uint64
	writeIndex := func(value any) error {
		data, err := json.Marshal(value)
		if err != nil || len(data)+1 > 65536 || uint64(len(data)+1) > (8<<20)-indexBytes {
			return errors.New("small_compression_index_budget_refused")
		}
		data = append(data, '\n')
		count, err := io.MultiWriter(index, indexHash).Write(data)
		indexBytes += uint64(count)
		if err != nil || count != len(data) {
			return errors.New("small_compression_index_write_failed")
		}
		return nil
	}
	if err := writeIndex(map[string]any{"schema": "b2l-small-decmpfs-values-v1",
		"raw_values_exported": true, "values_decoded": false, "resource_forks_exported": false,
		"copy_fidelity_verified": false}); err != nil {
		return nil, err
	}
	report := map[string]any{"status": "FAILED", "phone_access": false, "flash_clearance": "BLOCKED",
		"filesystem_mounted": false, "metadata_applied": false, "copy_fidelity_verified": false,
		"resource_forks_exported": false, "values_decoded": false}
	typesObserved := map[uint32]int{}
	for number, request := range requests {
		source := sources[request.Component]
		extents, err := source.extents(request.StreamID)
		if err != nil {
			report["completed_records"] = number
			return report, err
		}
		var value bytes.Buffer // bounded by the unchanged one-MiB copier
		digest, err := copyBoundedStream(source.device, &value, source.before.Size(), int64(request.Bytes), extents)
		if err != nil {
			report["completed_records"] = number
			return report, err
		}
		header, err := inspectSmallCompressionValue(value.Bytes(), request.FileBytes)
		if err != nil {
			report["completed_records"] = number
			return report, err
		}
		count, err := io.MultiWriter(blob, blobHash).Write(value.Bytes())
		if err != nil || uint64(count) != request.Bytes {
			return report, errors.New("small_compression_blob_write_failed")
		}
		record := map[string]any{"component": request.Component, "inode": request.Inode, "stream_id": request.StreamID,
			"offset": blobBytes, "size_bytes": request.Bytes, "sha256": digest,
			"compression_type": header.Type, "uncompressed_bytes": header.Uncompressed}
		if err := writeIndex(record); err != nil {
			return report, err
		}
		blobBytes += uint64(count)
		typesObserved[header.Type]++
	}
	for _, source := range sources {
		after, err := os.Lstat(source.path)
		if err != nil || !os.SameFile(source.before, after) || source.before.Size() != after.Size() ||
			!source.before.ModTime().Equal(after.ModTime()) {
			return report, errors.New("small_compression_image_changed")
		}
	}
	if blobBytes != expectedBytes || blob.Sync() != nil || index.Sync() != nil || blob.Close() != nil || index.Close() != nil {
		return report, errors.New("small_compression_length_or_flush_failed")
	}
	report["status"], report["records"] = "COMPLETE_SMALL_COMPRESSION_VALUES_PENDING_READBACK", len(requests)
	report["blob_bytes"], report["blob_sha256"] = blobBytes, hex.EncodeToString(blobHash.Sum(nil))
	report["index_bytes"], report["index_sha256"] = indexBytes, hex.EncodeToString(indexHash.Sum(nil))
	report["compression_type_counts"] = typesObserved
	return report, nil
}

func main() {
	report, err := runSmallCompressionValues(os.Args[1:])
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
