// Explicit logical-byte FILE_INFO profile; v1 and the physical v2 stay unchanged.
package main

import (
	"cmp"
	"encoding/binary"
	"errors"
	"slices"

	"github.com/blacktop/go-apfs/types"
)

func projectInodeStatFileRanges(request statRequest, records types.FSRecords,
	imageBytes, fileBytes uint64) (statProjection, statFileInfoObservation, error) {
	var result statProjection
	var observation statFileInfoObservation
	if imageBytes == 0 || imageBytes > 64<<30 || imageBytes%4096 != 0 ||
		fileBytes > 16<<30 || request.Children > 750000 || request.Paths > 750000 ||
		len(records) > int(request.Children)+int(request.Paths)+256+65536 {
		return result, observation, errors.New("stat_file_range_budget_refused")
	}
	type span struct{ first, end uint64 }
	var spans []span
	rounded := (fileBytes + 4095) / 4096 * 4096
	remaining := make(types.FSRecords, 0, min(len(records), int(request.Children)+int(request.Paths)+256))
	for _, record := range records {
		if record.Hdr.GetType() != types.APFS_TYPE_FILE_INFO {
			remaining = append(remaining, record)
			continue
		}
		if request.Kind != 8 || request.Inode == 0 || record.Hdr.GetID() != request.Inode ||
			observation.Records == 65536 || binary.Size(record.Key) != 8 || binary.Size(record.Val) != 3 {
			return result, observation, errors.New("stat_file_range_record_refused")
		}
		// The pinned API retains these scalars, NOT the variable digest bytes.
		var key [8]byte
		var value [3]byte
		if _, err := binary.Encode(key[:], binary.LittleEndian, record.Key); err != nil {
			return result, observation, errors.New("stat_file_range_key_refused")
		}
		if _, err := binary.Encode(value[:], binary.LittleEndian, record.Val); err != nil {
			return result, observation, errors.New("stat_file_range_value_refused")
		}
		info := binary.LittleEndian.Uint64(key[:])
		first := info & 0x00ffffffffffffff
		blocks, size := uint64(binary.LittleEndian.Uint16(value[:2])), value[2]
		// Only length is in blocks; the key offset is in file-relative bytes.
		length := blocks * 4096
		if info>>56 != 1 || blocks == 0 || first%4096 != 0 ||
			first >= rounded || length > rounded-first ||
			(size != 32 && size != 48 && size != 64) ||
			(observation.Records != 0 && size != observation.HashSize) {
			return result, observation, errors.New("stat_file_range_descriptor_refused")
		}
		observation.Records++
		observation.HashedBlocks += blocks
		observation.HashSize = size
		spans = append(spans, span{first, first + length})
	}
	slices.SortFunc(spans, func(a, b span) int { return cmp.Compare(a.first, b.first) })
	var end uint64
	for _, span := range spans {
		if span.first != end {
			return result, observation, errors.New("stat_file_range_gap_or_overlap")
		}
		end = span.end
	}
	if observation.Records != 0 && end != rounded {
		return result, observation, errors.New("stat_file_range_incomplete")
	}
	result, err := projectInodeStat(request, remaining)
	if err != nil {
		return result, observation, err
	}
	if observation.Records == 0 {
		return result, observation, nil
	}
	if result.Private == 0 || result.Private >= 1<<60 ||
		result.XfieldTypes&(1<<uint8(types.INO_EXT_TYPE_DSTREAM)) == 0 ||
		result.Dstream.Size != fileBytes || result.Dstream.DefaultCryptoID != 0 ||
		result.Metadata.BSDFlags&0x20 != 0 {
		return result, observation, errors.New("stat_file_range_nonplain_dstream")
	}
	for _, attribute := range result.Metadata.Xattrs {
		if attribute.Name == types.XATTR_DECMPFS_EA_NAME {
			return result, observation, errors.New("stat_file_range_compression_refused")
		}
	}
	result.RecordTypes |= 1 << uint8(types.APFS_TYPE_FILE_INFO)
	return result, observation, nil
}

type statDataExtent struct {
	Logical, Physical, Length uint64
}

func checkStatFextEntries(privateID uint64, entries []types.FextNodeEntry, imageBytes, fileBytes uint64) error {
	if privateID == 0 || privateID >= 1<<60 || len(entries) == 0 || len(entries) > 256 {
		return errors.New("stat_file_range_fext_budget_refused")
	}
	extents := make([]statDataExtent, 0, len(entries))
	for _, entry := range entries {
		if entry.Key.PrivateID != privateID || entry.Val.Flags() != 0 ||
			entry.Val.PhysBlockNum >= imageBytes/4096 {
			return errors.New("stat_file_range_fext_identity_flags_or_block_refused")
		}
		extents = append(extents, statDataExtent{entry.Key.LogicalAddr,
			entry.Val.PhysBlockNum * 4096, entry.Val.Length()})
	}
	return checkStatDataExtents(extents, imageBytes, fileBytes)
}

// Independently bind the complete logical stream to positive in-image extents.
func checkStatDataExtents(extents []statDataExtent, imageBytes, fileBytes uint64) error {
	if imageBytes == 0 || imageBytes > 64<<30 || imageBytes%4096 != 0 ||
		fileBytes == 0 || fileBytes > 16<<30 || len(extents) == 0 || len(extents) > 256 {
		return errors.New("stat_file_range_extent_budget_refused")
	}
	extents = slices.Clone(extents)
	slices.SortFunc(extents, func(a, b statDataExtent) int { return cmp.Compare(a.Logical, b.Logical) })
	var end uint64
	rounded := (fileBytes + 4095) / 4096 * 4096
	for _, extent := range extents {
		if extent.Logical != end || extent.Length == 0 || extent.Length%4096 != 0 ||
			extent.Physical == 0 || extent.Physical%4096 != 0 || extent.Physical >= imageBytes ||
			extent.Length > imageBytes-extent.Physical || end >= rounded || extent.Length > rounded-end {
			return errors.New("stat_file_range_extent_geometry_refused")
		}
		end += extent.Length
	}
	if end != rounded {
		return errors.New("stat_file_range_extent_incomplete")
	}
	slices.SortFunc(extents, func(a, b statDataExtent) int { return cmp.Compare(a.Physical, b.Physical) })
	for index := 1; index < len(extents); index++ {
		if extents[index].Physical < extents[index-1].Physical+extents[index-1].Length {
			return errors.New("stat_file_range_extent_physical_overlap")
		}
	}
	return nil
}
