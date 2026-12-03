// Classify bounded file-data hash descriptors, not their unavailable hash bytes.
package main

import (
	"encoding/binary"
	"errors"
	"slices"

	"github.com/blacktop/go-apfs/types"
)

type statFileInfoObservation struct {
	Records      uint32 `json:"descriptor_count"`
	HashedBlocks uint64 `json:"hashed_blocks"`
	HashSize     uint8  `json:"declared_hash_size"`
}

type statFileInfoDescriptorError struct {
	Subtype              uint8  `json:"subtype"`
	Length               uint16 `json:"declared_hashed_length"`
	HashSize             uint8  `json:"declared_hash_size"`
	BlockSpanWithinImage bool   `json:"block_span_within_image"`
	ByteSpanWithinImage  bool   `json:"byte_span_within_image"`
}

func (*statFileInfoDescriptorError) Error() string {
	return "stat_file_info_descriptor_refused"
}

func projectInodeStatWithFileInfo(request statRequest, records types.FSRecords,
	imageBytes, fileBytes uint64) (statProjection, statFileInfoObservation, error) {
	var result statProjection
	var observation statFileInfoObservation
	if imageBytes == 0 || imageBytes > 64<<30 || imageBytes%4096 != 0 ||
		fileBytes > 16<<30 || request.Children > 750000 || request.Paths > 750000 ||
		len(records) > int(request.Children)+int(request.Paths)+256+65536 {
		return result, observation, errors.New("stat_file_info_budget_refused")
	}
	type span struct{ first, end uint64 }
	var spans []span
	remaining := make(types.FSRecords, 0, min(len(records), int(request.Children)+int(request.Paths)+256))
	for _, record := range records {
		if record.Hdr.GetType() != types.APFS_TYPE_FILE_INFO {
			remaining = append(remaining, record)
			continue
		}
		if request.Kind != 8 || request.Inode == 0 || record.Hdr.GetID() != request.Inode ||
			observation.Records == 65536 || binary.Size(record.Key) != 8 || binary.Size(record.Val) != 3 {
			return result, observation, errors.New("stat_file_info_record_refused")
		}
		// The pinned API's structs are unexported but have these fixed exported
		// scalar fields. It does NOT retain the variable-length digest array.
		var key [8]byte
		var value [3]byte
		if _, err := binary.Encode(key[:], binary.LittleEndian, record.Key); err != nil {
			return result, observation, errors.New("stat_file_info_key_refused")
		}
		if _, err := binary.Encode(value[:], binary.LittleEndian, record.Val); err != nil {
			return result, observation, errors.New("stat_file_info_value_refused")
		}
		info := binary.LittleEndian.Uint64(key[:])
		first, length := info&0x00ffffffffffffff, uint64(binary.LittleEndian.Uint16(value[:2]))
		size := value[2]
		if info>>56 != 1 || length == 0 || first >= imageBytes/4096 ||
			length > imageBytes/4096-first || (size != 32 && size != 48 && size != 64) ||
			(observation.Records != 0 && size != observation.HashSize) {
			return result, observation, &statFileInfoDescriptorError{
				Subtype: uint8(info >> 56), Length: uint16(length), HashSize: size,
				BlockSpanWithinImage: first < imageBytes/4096 && length <= imageBytes/4096-first,
				ByteSpanWithinImage:  first < imageBytes && length <= imageBytes-first,
			}
		}
		observation.Records++
		observation.HashedBlocks += length
		observation.HashSize = size
		if observation.HashedBlocks > (fileBytes+4095)/4096 {
			return result, observation, errors.New("stat_file_info_exceeds_inventoried_file")
		}
		spans = append(spans, span{first, first + length})
	}
	slices.SortFunc(spans, func(a, b span) int {
		if a.first < b.first {
			return -1
		}
		if a.first > b.first {
			return 1
		}
		return 0
	})
	for index := 1; index < len(spans); index++ {
		if spans[index].first < spans[index-1].end {
			return result, observation, errors.New("stat_file_info_physical_overlap")
		}
	}
	// All original v1 namespace, metadata, xattr and xfield checks still run.
	result, err := projectInodeStat(request, remaining)
	if err != nil {
		return result, observation, err
	}
	if observation.Records != 0 {
		result.RecordTypes |= 1 << uint8(types.APFS_TYPE_FILE_INFO)
	}
	return result, observation, nil
}
