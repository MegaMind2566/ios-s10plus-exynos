// Original exact numeric inode projection, not an HFS metadata converter.
package main

import (
	"encoding/hex"
	"errors"

	"github.com/blacktop/go-apfs/types"
)

type statRequest struct {
	Component string `json:"component"`
	Inode     uint64 `json:"inode"`
	Kind      uint16 `json:"kind"`
	Children  uint32 `json:"children"`
	Paths     uint32 `json:"paths"`
}

type statProjection struct {
	Metadata        inodeMetadata
	Parent, Private uint64
	Times           [4]uint64
	Uncompressed    uint64
	WriteGeneration uint32
	XfieldTypes     uint64
	XfieldFlags     uint8
	FinderHex       string
	FinderFlags     uint8
	Dstream         types.JDstreamT
	RecordTypes     uint64
}

// JSON integers must be read without float64 conversion. Unexported xattr/other
// xfield values remain an explicit gap; column presence grants no copy clearance.
var statColumns = []string{
	"component", "inode", "parent_inode", "private_id", "uid", "gid", "posix_mode",
	"bsd_flags", "apfs_internal_flags", "protection_class_raw", "nlink_or_children",
	"create_ns", "mod_ns", "change_ns", "access_ns", "uncompressed_size_raw",
	"write_generation", "xfield_type_bits", "xfield_flag_bits", "finder_info_hex",
	"finder_info_flags", "dstream_size_raw", "dstream_allocated_raw", "dstream_crypto_id_raw",
	"dstream_total_written_raw", "dstream_total_read_raw", "xattr_count", "stream_xattr_count",
	"compression_xattr_count", "resource_fork_count", "xattr_flag_bits", "record_type_bits",
}

func (s statProjection) values(component string) []any {
	streams, compressed, forks, flags := 0, 0, 0, uint16(0)
	for _, attribute := range s.Metadata.Xattrs {
		if attribute.Storage == "stream-unread" {
			streams++
		}
		if attribute.Name == types.XATTR_DECMPFS_EA_NAME {
			compressed++
		}
		if attribute.Name == types.XATTR_RESOURCEFORK_EA_NAME {
			forks++
		}
		flags |= attribute.Flags
	}
	return []any{component, s.Metadata.Inode, s.Parent, s.Private, s.Metadata.UID, s.Metadata.GID,
		s.Metadata.Mode, s.Metadata.BSDFlags, s.Metadata.InternalFlags, s.Metadata.ProtectionClass,
		s.Metadata.LinkOrChildCount, s.Times[0], s.Times[1], s.Times[2], s.Times[3], s.Uncompressed,
		s.WriteGeneration, s.XfieldTypes, s.XfieldFlags, s.FinderHex, s.FinderFlags,
		s.Dstream.Size, s.Dstream.AllocedSize, s.Dstream.DefaultCryptoID, s.Dstream.TotalBytesWritten,
		s.Dstream.TotalBytesRead, len(s.Metadata.Xattrs), streams, compressed, forks, flags, s.RecordTypes}
}

func projectInodeStat(request statRequest, records types.FSRecords) (statProjection, error) {
	var result statProjection
	expectedMode := map[uint16]uint16{4: 0040000, 8: 0100000, 10: 0120000}[request.Kind]
	if request.Inode == 0 || request.Inode >= 1<<60 || expectedMode == 0 ||
		(request.Component != "OS" && request.Component != "SystemOS" && request.Component != "AppOS") ||
		request.Children > 750000 || (request.Kind != 4 && request.Children != 0) ||
		request.Paths == 0 || request.Paths > 750000 || (request.Kind == 4 && request.Paths != 1) ||
		len(records) > int(request.Children)+int(request.Paths)+256 {
		return result, errors.New("stat_request_or_record_budget_refused")
	}
	metadataRecords := make(types.FSRecords, 0, min(len(records), 256))
	children, siblings := uint32(0), uint32(0)
	for _, record := range records {
		if record.Hdr.GetID() != request.Inode || uint64(record.Hdr.GetType()) >= 64 {
			return result, errors.New("stat_record_identity_refused")
		}
		result.RecordTypes |= uint64(1) << uint8(record.Hdr.GetType())
		if record.Hdr.GetType() == types.APFS_TYPE_DIR_REC {
			children++
			if request.Kind != 4 || children > request.Children {
				return result, errors.New("stat_directory_records_refused")
			}
			continue
		}
		if record.Hdr.GetType() == types.APFS_TYPE_SIBLING_LINK {
			siblings++
			if request.Kind == 4 || siblings > request.Paths {
				return result, errors.New("stat_sibling_records_refused")
			}
			continue
		}
		if len(metadataRecords) == 256 {
			return result, errors.New("stat_metadata_record_budget_refused")
		}
		metadataRecords = append(metadataRecords, record)
	}
	if children != request.Children || (siblings != 0 && siblings != request.Paths) {
		return result, errors.New("stat_namespace_count_mismatch")
	}
	metadata, err := inodeMetadataFromRecords(request.Inode, metadataRecords)
	if err != nil {
		return result, err
	}
	if metadata.Mode&0170000 != expectedMode ||
		(request.Kind == 4 && uint32(metadata.LinkOrChildCount) != request.Children) ||
		(request.Kind != 4 && uint32(metadata.LinkOrChildCount) != request.Paths) {
		return result, errors.New("stat_inode_kind_or_namespace_count_mismatch")
	}
	result.Metadata = metadata
	for _, record := range metadataRecords {
		if record.Hdr.GetType() != types.APFS_TYPE_INODE {
			continue
		}
		inode := record.Val.(types.JInodeVal) // checked by the unchanged typed projection
		result.Parent, result.Private = inode.ParentID, inode.PrivateID
		result.Times = [4]uint64{uint64(inode.CreateTime), uint64(inode.ModTime),
			uint64(inode.ChangeTime), uint64(inode.AccessTime)}
		result.Uncompressed, result.WriteGeneration = inode.UncompressedSize, inode.WriteGenerationCounter
		if len(inode.Xfields) > 64 {
			return result, errors.New("stat_extended_field_budget_refused")
		}
		for _, field := range inode.Xfields {
			kind := uint8(field.XType)
			if kind == 0 || kind >= 64 || result.XfieldTypes&(uint64(1)<<kind) != 0 {
				return result, errors.New("stat_extended_field_identity_refused")
			}
			result.XfieldTypes |= uint64(1) << kind
			result.XfieldFlags |= uint8(field.XFlags)
			switch field.XType {
			case types.INO_EXT_TYPE_FINDER_INFO:
				data, ok := field.Field.([]byte)
				if !ok || field.XSize != 32 || len(data) != 32 {
					return result, errors.New("stat_finder_info_refused")
				}
				result.FinderHex, result.FinderFlags = hex.EncodeToString(data), uint8(field.XFlags)
			case types.INO_EXT_TYPE_DSTREAM:
				stream, ok := field.Field.(types.JDstreamT)
				if !ok || field.XSize != 40 {
					return result, errors.New("stat_dstream_refused")
				}
				result.Dstream = stream
			}
		}
	}
	return result, nil
}
