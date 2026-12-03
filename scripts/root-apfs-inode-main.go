// Read-only bounded inode probe using pinned, unmodified public record APIs.
package main

import (
	"encoding/json"
	"errors"
	"os"
	"strconv"

	apfs "github.com/blacktop/go-apfs"
	"github.com/blacktop/go-apfs/pkg/disk"
	"github.com/blacktop/go-apfs/types"
)

func probeInodeMetadata(args []string) ([]inodeMetadata, error) {
	if len(args) < 2 || len(args) > 9 {
		return nil, errors.New("inode_probe_arguments_refused")
	}
	ids, seen := make([]uint64, 0, len(args)-1), make(map[uint64]bool)
	for _, arg := range args[1:] {
		id, err := strconv.ParseUint(arg, 10, 60)
		if err != nil || id == 0 || seen[id] {
			return nil, errors.New("inode_probe_ID_refused")
		}
		seen[id] = true
		ids = append(ids, id)
	}
	info, err := os.Lstat(args[0])
	if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 64<<30 {
		return nil, errors.New("inode_probe_input_refused")
	}
	device, err := disk.Open(args[0])
	if err != nil {
		return nil, errors.New("inode_probe_open_failed")
	}
	defer device.Close()
	if device.GetSize() != uint64(info.Size()) {
		return nil, errors.New("inode_probe_input_changed")
	}
	image, err := apfs.NewAPFS(device)
	if err != nil || image == nil || image.Volume == nil || image.Volume.OMap == nil {
		return nil, errors.New("inode_probe_volume_refused")
	}
	omap, ok := image.Volume.OMap.Body.(types.OMap)
	if !ok || omap.Tree == nil {
		return nil, errors.New("inode_probe_omap_refused")
	}
	tree, ok := omap.Tree.Body.(types.BTreeNodePhys)
	if !ok {
		return nil, errors.New("inode_probe_omap_tree_refused")
	}
	result := make([]inodeMetadata, 0, len(ids))
	for _, id := range ids {
		records, err := tree.GetFSRecordsForOid(device, image.FSRootBtree, types.OidT(id), types.XidT(^uint64(0)))
		if err != nil {
			return nil, errors.New("inode_probe_records_failed")
		}
		metadata, err := inodeMetadataFromRecords(id, records)
		if err != nil {
			return nil, err
		}
		result = append(result, metadata)
	}
	after, err := os.Lstat(args[0])
	if err != nil || !os.SameFile(info, after) || info.Size() != after.Size() || !info.ModTime().Equal(after.ModTime()) {
		return nil, errors.New("inode_probe_input_changed")
	}
	return result, nil
}

func main() {
	result, err := probeInodeMetadata(os.Args[1:])
	report := map[string]any{"status": "FAILED", "copy_fidelity_verified": false,
		"filesystem_mounted": false, "phone_access": false, "flash_clearance": "BLOCKED"}
	if err != nil {
		report["error"] = err.Error()
	} else {
		report["status"], report["metadata"] = "BOUNDED_TYPED_INODE_METADATA_OBSERVED", result
	}
	if json.NewEncoder(os.Stdout).Encode(report) != nil || err != nil {
		os.Exit(1)
	}
}
