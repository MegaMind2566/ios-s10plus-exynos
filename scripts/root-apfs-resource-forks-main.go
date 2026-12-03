// Explicit-profile raw ResourceFork preservation. No metadata or HFS writes.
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

type forkImage struct {
	device disk.Device
	tree   types.BTreeNodePhys
	root   types.BTreeNodePhys
	fext   *types.BTreeNodePhys
	before os.FileInfo
	path   string
}

type resourceForkLookupObservation struct {
	LookupFailed bool       `json:"lookup_failed"`
	RecordCount  int        `json:"record_count"`
	RecordTypes  [16]uint64 `json:"record_type_counts"`
	FextPresent  bool       `json:"fext_tree_present"`
}

func (*resourceForkLookupObservation) Error() string {
	return "resource_fork_extent_lookup_refused"
}

func forkLookupRefusal(records types.FSRecords, lookupErr error, fextPresent bool) *resourceForkLookupObservation {
	observation := &resourceForkLookupObservation{
		LookupFailed: lookupErr != nil, RecordCount: len(records), FextPresent: fextPresent}
	for _, record := range records {
		observation.RecordTypes[uint8(record.Hdr.GetType())&15]++
	}
	return observation
}

func (source *forkImage) extents(streamID uint64) ([]streamExtent, error) {
	var fextLookup func() ([]types.FextNodeEntry, error)
	if source.fext != nil {
		fextLookup = func() ([]types.FextNodeEntry, error) {
			return source.fext.GetFextRecordsForPrivateID(source.device, streamID)
		}
	}
	return lookupForkExtents(streamID, uint64(source.before.Size()), func() (types.FSRecords, error) {
		return source.tree.GetFSRecordsForOid(source.device, source.root,
			types.OidT(streamID), types.XidT(^uint64(0)))
	}, fextLookup)
}

func lookupForkExtents(streamID, imageBytes uint64, fsLookup func() (types.FSRecords, error),
	fextLookup func() ([]types.FextNodeEntry, error)) ([]streamExtent, error) {
	// Match the pinned Reader's namespace selection. In a Fext-backed volume
	// this ID's filesystem records may be integrity descriptors, not extents.
	if fextLookup != nil {
		entries, err := fextLookup()
		if err != nil {
			return nil, errors.New("resource_fork_fext_lookup_failed")
		}
		if len(entries) == 0 || len(entries) > 256 {
			return nil, errors.New("resource_fork_fext_missing_or_budget_refused")
		}
		return smallAttributeExtents(streamID, imageBytes, nil, entries)
	}
	records, err := fsLookup()
	if err != nil || len(records) > 256 {
		return nil, forkLookupRefusal(records, err, false)
	}
	return smallAttributeExtents(streamID, imageBytes, records, nil)
}

func runResourceForks(args []string) (map[string]any, error) {
	if len(args) != 9 || args[0] != "--profile" || args[1] != "resource-forks-512m" {
		return nil, errors.New("resource_fork_profile_arguments_refused")
	}
	args = args[2:]
	digest, err := hex.DecodeString(args[4])
	if err != nil || len(digest) != sha256.Size {
		return nil, errors.New("resource_fork_request_reference_refused")
	}
	for _, path := range args[5:] {
		if _, err := os.Lstat(path); !os.IsNotExist(err) {
			return nil, errors.New("resource_fork_output_exists_or_unavailable")
		}
	}
	before, err := os.Lstat(args[3])
	if err != nil || !before.Mode().IsRegular() || before.Size() <= 0 || before.Size() > 128<<20 {
		return nil, errors.New("resource_fork_request_file_refused")
	}
	input, err := os.Open(args[3])
	if err != nil {
		return nil, errors.New("resource_fork_request_open_failed")
	}
	defer input.Close()
	hash := sha256.New()
	scanner := bufio.NewScanner(io.TeeReader(io.LimitReader(input, (128<<20)+1), hash))
	scanner.Buffer(make([]byte, 4096), 65536)
	var requests []resourceForkRequest
	for scanner.Scan() {
		var request resourceForkRequest
		if len(requests) == 750000 || json.Unmarshal(scanner.Bytes(), &request) != nil {
			return nil, errors.New("resource_fork_request_record_refused")
		}
		requests = append(requests, request)
	}
	after, statErr := input.Stat()
	if scanner.Err() != nil || statErr != nil || !os.SameFile(before, after) ||
		before.Size() != after.Size() || !before.ModTime().Equal(after.ModTime()) ||
		hex.EncodeToString(hash.Sum(nil)) != args[4] {
		return nil, errors.New("resource_fork_request_changed_or_digest_mismatch")
	}
	expectedBytes, err := validateResourceForkRequests(requests)
	if err != nil {
		return nil, err
	}
	sources := map[string]*forkImage{}
	for index, component := range []string{"OS", "SystemOS", "AppOS"} {
		info, err := os.Lstat(args[index])
		if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 64<<30 {
			return nil, errors.New("resource_fork_image_refused")
		}
		device, err := disk.Open(args[index]) // unchanged pin opens read-only
		if err != nil {
			return nil, errors.New("resource_fork_image_open_failed")
		}
		defer device.Close()
		if device.GetSize() != uint64(info.Size()) {
			return nil, errors.New("resource_fork_image_size_changed")
		}
		image, err := apfs.NewAPFS(device)
		if err != nil || image == nil || image.Container == nil || image.Container.BlockSize != 4096 ||
			image.Volume == nil || image.Volume.OMap == nil {
			return nil, errors.New("resource_fork_volume_refused")
		}
		omap, ok := image.Volume.OMap.Body.(types.OMap)
		if !ok || omap.Tree == nil {
			return nil, errors.New("resource_fork_omap_refused")
		}
		tree, ok := omap.Tree.Body.(types.BTreeNodePhys)
		if !ok || tree.EnableNodeCache(256) != nil {
			return nil, errors.New("resource_fork_tree_or_cache_refused")
		}
		source := &forkImage{device: device, tree: tree, root: image.FSRootBtree, before: info, path: args[index]}
		if image.Volume.FextTree != nil {
			fext, ok := image.Volume.FextTree.Body.(types.BTreeNodePhys)
			if !ok || fext.EnableNodeCache(256) != nil {
				return nil, errors.New("resource_fork_fext_tree_refused")
			}
			source.fext = &fext
		}
		sources[component] = source
	}
	blob, err := os.OpenFile(args[5], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("resource_fork_output_exists_or_unavailable")
	}
	defer blob.Close()
	index, err := os.OpenFile(args[6], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("resource_fork_output_exists_or_unavailable")
	}
	defer index.Close()
	blobHash, indexHash := sha256.New(), sha256.New()
	var blobBytes, indexBytes, maximum uint64
	writeIndex := func(value any) error {
		data, err := json.Marshal(value)
		if err != nil || len(data)+1 > 65536 || uint64(len(data)+1) > (128<<20)-indexBytes {
			return errors.New("resource_fork_index_budget_refused")
		}
		data = append(data, '\n')
		count, err := io.MultiWriter(index, indexHash).Write(data)
		indexBytes += uint64(count)
		if err != nil || count != len(data) {
			return errors.New("resource_fork_index_write_failed")
		}
		return nil
	}
	if err := writeIndex(map[string]any{"schema": "b2l-resourcefork-values-v1",
		"profile": "resource-forks-512m", "per_fork_limit": 512 << 20, "aggregate_limit": 8 << 30,
		"raw_values_exported": true, "values_interpreted": false, "copy_fidelity_verified": false}); err != nil {
		return nil, err
	}
	report := map[string]any{"status": "FAILED", "profile": "resource-forks-512m",
		"phone_access": false, "flash_clearance": "BLOCKED", "filesystem_mounted": false,
		"metadata_applied": false, "copy_fidelity_verified": false, "values_interpreted": false}
	report["extent_namespace_policy"], report["apfs_seal_verified"] = "fext-when-present", false
	overOldLimit := 0
	for number, request := range requests {
		source := sources[request.Component]
		extents, err := source.extents(request.StreamID)
		if err != nil {
			report["completed_records"] = number
			var observation *resourceForkLookupObservation
			if errors.As(err, &observation) {
				report["extent_lookup_observation"] = observation
			}
			return report, err
		}
		digest, err := copyResourceForkStream(source.device, io.MultiWriter(blob, blobHash),
			source.before.Size(), int64(request.Bytes), extents)
		if err != nil {
			report["completed_records"] = number
			return report, err
		}
		if err := writeIndex(map[string]any{"component": request.Component, "inode": request.Inode,
			"stream_id": request.StreamID, "offset": blobBytes, "size_bytes": request.Bytes, "sha256": digest}); err != nil {
			return report, err
		}
		blobBytes += request.Bytes
		maximum = max(maximum, request.Bytes)
		if request.Bytes > 1<<20 {
			overOldLimit++
		}
	}
	for _, source := range sources {
		after, err := os.Lstat(source.path)
		if err != nil || !os.SameFile(source.before, after) || source.before.Size() != after.Size() ||
			!source.before.ModTime().Equal(after.ModTime()) {
			return report, errors.New("resource_fork_image_changed")
		}
	}
	if blobBytes != expectedBytes || blob.Sync() != nil || index.Sync() != nil || blob.Close() != nil || index.Close() != nil {
		return report, errors.New("resource_fork_length_or_flush_failed")
	}
	report["status"], report["records"] = "COMPLETE_RESOURCE_FORK_VALUES_PENDING_READBACK", len(requests)
	report["blob_bytes"], report["blob_sha256"] = blobBytes, hex.EncodeToString(blobHash.Sum(nil))
	report["index_bytes"], report["index_sha256"] = indexBytes, hex.EncodeToString(indexHash.Sum(nil))
	report["maximum_fork_bytes"], report["forks_over_old_one_mib_cap"] = maximum, overOldLimit
	return report, nil
}

func main() {
	report, err := runResourceForks(os.Args[1:])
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
