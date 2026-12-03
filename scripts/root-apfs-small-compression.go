// Small, catalog-selected decmpfs values only; no large ResourceFork exception.
package main

import (
	"encoding/binary"
	"errors"

	"github.com/blacktop/go-apfs/types"
)

type smallCompressionRequest struct {
	Component string `json:"component"`
	Inode     uint64 `json:"inode"`
	Name      string `json:"name"`
	StreamID  uint64 `json:"stream_id"`
	Bytes     uint64 `json:"bytes"`
	FileBytes uint64 `json:"file_bytes"`
	CryptoID  uint64 `json:"crypto_id"`
}

func validateSmallCompressionRequests(requests []smallCompressionRequest) (uint64, error) {
	if len(requests) == 0 || len(requests) > 4096 {
		return 0, errors.New("small_compression_request_budget_refused")
	}
	type identity struct {
		component string
		inode     uint64
	}
	seen, total := map[identity]bool{}, uint64(0)
	for _, request := range requests {
		key := identity{request.Component, request.Inode}
		if (request.Component != "OS" && request.Component != "SystemOS" && request.Component != "AppOS") ||
			request.Inode == 0 || request.Inode >= 1<<60 || request.Name != "com.apple.decmpfs" ||
			request.StreamID == 0 || request.StreamID >= 1<<60 || request.Bytes < 16 || request.Bytes > 1<<20 ||
			request.FileBytes > 16<<30 || request.CryptoID != 0 || seen[key] || request.Bytes > (16<<20)-total {
			return 0, errors.New("small_compression_request_refused")
		}
		seen[key], total = true, total+request.Bytes
	}
	return total, nil
}

type smallCompressionHeader struct {
	Type         uint32 `json:"compression_type"`
	Uncompressed uint64 `json:"uncompressed_bytes"`
}

func inspectSmallCompressionValue(data []byte, expectedLogical uint64) (smallCompressionHeader, error) {
	var header smallCompressionHeader
	if len(data) < 16 || len(data) > 1<<20 || expectedLogical > 16<<30 ||
		binary.LittleEndian.Uint32(data) != 0x636d7066 ||
		binary.LittleEndian.Uint64(data[8:]) != expectedLogical {
		return header, errors.New("small_compression_header_refused")
	}
	header.Type, header.Uncompressed = binary.LittleEndian.Uint32(data[4:]), binary.LittleEndian.Uint64(data[8:])
	return header, nil
}

func smallAttributeExtents(streamID, imageBytes uint64, records types.FSRecords,
	fext []types.FextNodeEntry) ([]streamExtent, error) {
	if streamID == 0 || streamID >= 1<<60 || imageBytes == 0 || imageBytes > 64<<30 ||
		imageBytes%4096 != 0 || len(records) > 256 || len(fext) > 256 {
		return nil, errors.New("small_attribute_extent_budget_refused")
	}
	var extents []streamExtent
	add := func(logical, block, length, flags uint64) error {
		if flags != 0 || logical > imageBytes || block >= imageBytes/4096 || length > imageBytes {
			return errors.New("small_attribute_extent_flags_or_bounds_refused")
		}
		extents = append(extents, streamExtent{int64(logical), int64(block * 4096), int64(length)})
		return nil
	}
	streamIDs := 0
	for _, record := range records {
		if record.Hdr.GetID() != streamID {
			return nil, errors.New("small_attribute_extent_object_mismatch")
		}
		switch record.Hdr.GetType() {
		case types.APFS_TYPE_DSTREAM_ID:
			streamIDs++
			if streamIDs > 1 || binary.Size(record.Val) != 4 {
				return nil, errors.New("small_attribute_dstream_record_refused")
			}
		case types.APFS_TYPE_FILE_EXTENT:
			key, keyOK := record.Key.(types.JFileExtentKeyT)
			value, valueOK := record.Val.(types.JFileExtentValT)
			if !keyOK || !valueOK || value.CryptoID != 0 {
				return nil, errors.New("small_attribute_extent_type_or_crypto_refused")
			}
			if err := add(key.LogicalAddr, value.PhysBlockNum, value.Length(), value.Flags()); err != nil {
				return nil, err
			}
		default:
			return nil, errors.New("small_attribute_record_class_refused")
		}
	}
	if len(extents) != 0 && len(fext) != 0 {
		return nil, errors.New("small_attribute_ambiguous_extents")
	}
	for _, entry := range fext {
		if entry.Key.PrivateID != streamID {
			return nil, errors.New("small_attribute_fext_identity_mismatch")
		}
		if err := add(entry.Key.LogicalAddr, entry.Val.PhysBlockNum, entry.Val.Length(), entry.Val.Flags()); err != nil {
			return nil, err
		}
	}
	return extents, nil
}
