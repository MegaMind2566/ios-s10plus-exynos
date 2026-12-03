// Original bounded projection of pinned public inode/xattr record types.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"slices"
	"strings"
	"unicode/utf8"

	"github.com/blacktop/go-apfs/types"
)

type inodeXattr struct {
	Name    string `json:"name"`
	Flags   uint16 `json:"raw_flags"`
	Storage string `json:"storage"`
	Bytes   uint64 `json:"bytes"`
	SHA256  string `json:"sha256,omitempty"`
}

type inodeMetadata struct {
	Inode                uint64       `json:"inode"`
	UID                  uint32       `json:"uid"`
	GID                  uint32       `json:"gid"`
	Mode                 uint16       `json:"posix_mode"`
	BSDFlags             uint32       `json:"bsd_flags"`
	InternalFlags        uint64       `json:"apfs_internal_flags"`
	ProtectionClass      uint32       `json:"default_protection_class_raw"`
	LinkOrChildCount     int32        `json:"link_or_child_count"`
	Xattrs               []inodeXattr `json:"xattrs"`
	OtherRecordTypes     []uint8      `json:"other_record_types"`
	AllXattrValuesHashed bool         `json:"all_xattr_values_hashed"`
	CopyFidelityVerified bool         `json:"copy_fidelity_verified"`
}

func inodeMetadataFromRecords(id uint64, records types.FSRecords) (inodeMetadata, error) {
	result := inodeMetadata{Inode: id, AllXattrValuesHashed: true}
	if id == 0 || id > types.OBJ_ID_MASK || len(records) == 0 || len(records) > 256 {
		return result, errors.New("inode_metadata_record_budget_refused")
	}
	found, embeddedBytes := false, 0
	names, other := make(map[string]bool), make(map[uint8]bool)
	for _, record := range records {
		if record.Hdr.GetID() != id {
			return result, errors.New("inode_metadata_object_mismatch")
		}
		switch record.Hdr.GetType() {
		case types.APFS_TYPE_INODE:
			value, ok := record.Val.(types.JInodeVal)
			if !ok || found || value.NchildrenOrNlink < 0 {
				return result, errors.New("inode_metadata_inode_refused")
			}
			kind := uint16(value.Mode) & 0170000
			if kind != 0040000 && kind != 0100000 && kind != 0120000 {
				return result, errors.New("inode_metadata_mode_refused")
			}
			result.UID, result.GID, result.Mode = uint32(value.Owner), uint32(value.Group), uint16(value.Mode)
			result.BSDFlags, result.InternalFlags = uint32(value.BsdFlags), uint64(value.InternalFlags)
			result.ProtectionClass, result.LinkOrChildCount = uint32(value.DefaultProtectionClass), value.NchildrenOrNlink
			found = true
		case types.APFS_TYPE_XATTR:
			key, keyOK := record.Key.(types.JXattrKeyT)
			value, valueOK := record.Val.(types.JXattrValT)
			if !keyOK || !valueOK || len(names) >= 64 || len(key.Name) == 0 || len(key.Name) > 255 ||
				int(key.NameLen) != len(key.Name)+1 ||
				strings.ContainsRune(key.Name, 0) || !utf8.ValidString(key.Name) || names[key.Name] {
				return result, errors.New("inode_metadata_xattr_refused")
			}
			names[key.Name] = true
			attr := inodeXattr{Name: key.Name, Flags: uint16(value.Flags)}
			switch uint16(value.Flags) & 3 {
			case 2:
				data, ok := value.Data.([]byte)
				if !ok || len(data) != int(value.DataLen) || len(data) > 65535 ||
					embeddedBytes+len(data) > 1<<20 {
					return result, errors.New("inode_metadata_embedded_xattr_refused")
				}
				digest := sha256.Sum256(data)
				attr.Storage, attr.Bytes, attr.SHA256 = "embedded-hashed", uint64(len(data)), hex.EncodeToString(digest[:])
				embeddedBytes += len(data)
			case 1:
				stream, ok := value.Data.(types.JXattrDstreamT)
				if !ok || value.DataLen != 48 || stream.XattrObjID == 0 {
					return result, errors.New("inode_metadata_stream_xattr_refused")
				}
				attr.Storage, attr.Bytes = "stream-unread", stream.DStream.Size
				result.AllXattrValuesHashed = false
			default:
				return result, errors.New("inode_metadata_xattr_storage_refused")
			}
			result.Xattrs = append(result.Xattrs, attr)
		default:
			other[uint8(record.Hdr.GetType())] = true
		}
	}
	if !found {
		return result, errors.New("inode_metadata_inode_missing")
	}
	for kind := range other {
		result.OtherRecordTypes = append(result.OtherRecordTypes, kind)
	}
	slices.Sort(result.OtherRecordTypes)
	slices.SortFunc(result.Xattrs, func(a, b inodeXattr) int { return strings.Compare(a.Name, b.Name) })
	return result, nil
}
