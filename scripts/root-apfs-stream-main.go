// Read one bounded stream-backed xattr from an accepted raw APFS image.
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

func extractAttribute(args []string) (map[string]any, error) {
	if len(args) != 4 {
		return nil, errors.New("attribute_arguments_refused")
	}
	id, err := strconv.ParseUint(args[1], 10, 60)
	if err != nil || id == 0 || len(args[2]) == 0 || len(args[2]) > 255 {
		return nil, errors.New("attribute_identity_refused")
	}
	info, err := os.Lstat(args[0])
	if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 64<<30 {
		return nil, errors.New("attribute_input_refused")
	}
	device, err := disk.Open(args[0])
	if err != nil {
		return nil, errors.New("attribute_input_open_failed")
	}
	defer device.Close()
	image, err := apfs.NewAPFS(device)
	if err != nil || image == nil || image.Volume == nil || image.Container == nil ||
		image.Container.BlockSize != 4096 || image.Volume.OMap == nil {
		return nil, errors.New("attribute_container_refused")
	}
	omap, ok := image.Volume.OMap.Body.(types.OMap)
	if !ok || omap.Tree == nil {
		return nil, errors.New("attribute_omap_refused")
	}
	tree, ok := omap.Tree.Body.(types.BTreeNodePhys)
	if !ok {
		return nil, errors.New("attribute_tree_refused")
	}
	records, err := tree.GetFSRecordsForOid(device, image.FSRootBtree, types.OidT(id), types.XidT(^uint64(0)))
	if err != nil {
		return nil, errors.New("attribute_inode_lookup_failed")
	}
	if _, err := inodeMetadataFromRecords(id, records); err != nil {
		return nil, err
	}
	var selected *types.JXattrDstreamT
	for _, record := range records {
		if record.Hdr.GetType() != types.APFS_TYPE_XATTR {
			continue
		}
		key := record.Key.(types.JXattrKeyT)
		value := record.Val.(types.JXattrValT)
		if key.Name == args[2] && value.Flags.DataStream() {
			stream := value.Data.(types.JXattrDstreamT)
			selected = &stream
		}
	}
	if selected == nil || selected.DStream.Size == 0 || selected.DStream.Size > 1<<20 ||
		selected.DStream.DefaultCryptoID != 0 {
		return nil, errors.New("attribute_stream_missing_large_or_encrypted")
	}
	streamID := selected.XattrObjID
	records, err = tree.GetFSRecordsForOid(device, image.FSRootBtree, types.OidT(streamID), types.XidT(^uint64(0)))
	if err != nil || len(records) > 256 {
		return nil, errors.New("attribute_extent_lookup_failed")
	}
	var extents []streamExtent
	add := func(logical, block, length, flags uint64) error {
		if flags != 0 || logical > uint64(info.Size()) || block > uint64(info.Size())/4096 || length > uint64(info.Size()) {
			return errors.New("attribute_extent_flags_or_bounds_refused")
		}
		extents = append(extents, streamExtent{int64(logical), int64(block * 4096), int64(length)})
		return nil
	}
	for _, record := range records {
		if record.Hdr.GetID() != streamID {
			return nil, errors.New("attribute_extent_object_mismatch")
		}
		if record.Hdr.GetType() == types.APFS_TYPE_FILE_EXTENT {
			key, keyOK := record.Key.(types.JFileExtentKeyT)
			value, valueOK := record.Val.(types.JFileExtentValT)
			if !keyOK || !valueOK || value.CryptoID != 0 {
				return nil, errors.New("attribute_extent_type_or_crypto_refused")
			}
			if err := add(key.LogicalAddr, value.PhysBlockNum, value.Length(), value.Flags()); err != nil {
				return nil, err
			}
		}
	}
	if len(extents) == 0 && image.Volume.FextTree != nil {
		fext, ok := image.Volume.FextTree.Body.(types.BTreeNodePhys)
		if !ok {
			return nil, errors.New("attribute_fext_tree_refused")
		}
		entries, err := fext.GetFextRecordsForPrivateID(device, streamID)
		if err != nil || len(entries) > 256 {
			return nil, errors.New("attribute_fext_lookup_failed")
		}
		for _, entry := range entries {
			if entry.Key.PrivateID != streamID {
				return nil, errors.New("attribute_fext_identity_mismatch")
			}
			if err := add(entry.Key.LogicalAddr, entry.Val.PhysBlockNum, entry.Val.Length(), entry.Val.Flags()); err != nil {
				return nil, err
			}
		}
	}
	output, err := os.OpenFile(args[3], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("attribute_output_exists_or_unavailable")
	}
	defer output.Close()
	digest, err := copyBoundedStream(device, output, info.Size(), int64(selected.DStream.Size), extents)
	if err != nil {
		return nil, err
	}
	after, statErr := os.Lstat(args[0])
	if statErr != nil || !os.SameFile(info, after) || info.Size() != after.Size() || !info.ModTime().Equal(after.ModTime()) ||
		output.Sync() != nil || output.Close() != nil {
		return nil, errors.New("attribute_input_changed_or_flush_failed")
	}
	return map[string]any{"status": "BOUNDED_ATTRIBUTE_STREAM_COPIED_PENDING_READBACK",
		"bytes": selected.DStream.Size, "sha256": digest, "copy_fidelity_verified": false,
		"filesystem_mounted": false, "phone_access": false, "flash_clearance": "BLOCKED"}, nil
}

func main() {
	report, err := extractAttribute(os.Args[1:])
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
