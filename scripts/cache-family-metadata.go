// Original bounded cache-family metadata decoder; it never reads executable code.
package main

import (
	"bytes"
	"encoding/binary"
	"errors"
	"io"
	"sort"
	"strings"
)

type familyEntry struct {
	UUID     [16]byte
	VMOffset uint64
	Suffix   string
}

type familyMapping struct {
	Address, Size, Offset uint64
}

type familySlide struct {
	Offset, Size uint64
}

type familyMember struct {
	Mappings []familyMapping
	Slides   []familySlide
}

func boundedTable(length int, offset, count uint32, width uint64) bool {
	if count == 0 {
		return true
	}
	return offset >= 456 && uint64(offset) <= uint64(length) &&
		uint64(count) <= (uint64(length)-uint64(offset))/width
}

func familyEntries(source io.ReaderAt, prefix []byte, fileBytes int64) ([]familyEntry, error) {
	if source == nil || len(prefix) < 456 || len(prefix) > 65536 || fileBytes < int64(len(prefix)) {
		return nil, errors.New("family_header_refused")
	}
	offset, count := binary.LittleEndian.Uint32(prefix[392:]), binary.LittleEndian.Uint32(prefix[396:])
	length := uint64(count) * 56
	if count == 0 {
		return []familyEntry{}, nil
	}
	if offset < 456 || uint64(offset) > uint64(fileBytes) || length > uint64(fileBytes)-uint64(offset) || length > 65536 {
		return nil, errors.New("family_table_refused")
	}
	var table []byte
	if uint64(offset)+length <= uint64(len(prefix)) {
		table = prefix[uint64(offset) : uint64(offset)+length]
	} else {
		table = make([]byte, length)
		if _, err := io.ReadFull(io.NewSectionReader(source, int64(offset), int64(length)), table); err != nil {
			return nil, err
		}
	}
	result := make([]familyEntry, 0, count)
	names, identities := map[string]bool{}, map[[16]byte]bool{}
	for index := uint32(0); index < count; index++ {
		raw := table[uint64(index)*56 : uint64(index+1)*56]
		var entry familyEntry
		copy(entry.UUID[:], raw[:16])
		entry.VMOffset = binary.LittleEndian.Uint64(raw[16:])
		end := bytes.IndexByte(raw[24:], 0)
		if end < 2 {
			return nil, errors.New("family_suffix_refused")
		}
		entry.Suffix = string(raw[24 : 24+end])
		valid := entry.Suffix[0] == '.' && !strings.Contains(entry.Suffix, "..")
		for _, character := range entry.Suffix[1:] {
			valid = valid && (character >= '0' && character <= '9' || character >= 'A' && character <= 'Z' ||
				character >= 'a' && character <= 'z' || character == '.' || character == '_' || character == '-')
		}
		if !valid || names[entry.Suffix] || identities[entry.UUID] || entry.UUID == [16]byte{} {
			return nil, errors.New("family_suffix_or_identity_refused")
		}
		names[entry.Suffix], identities[entry.UUID] = true, true
		result = append(result, entry)
	}
	return result, nil
}

func memberMetadata(prefix []byte, fileBytes int64, expected [16]byte, regionStart, regionSize uint64) (familyMember, error) {
	var result familyMember
	if len(prefix) < 456 || len(prefix) > 65536 || fileBytes < int64(len(prefix)) ||
		fileBytes > 16<<30 || regionSize == 0 || regionSize > ^uint64(0)-regionStart ||
		!bytes.Equal(prefix[:16], []byte("dyld_v1  arm64e\x00")) ||
		!bytes.Equal(prefix[88:104], expected[:]) || expected == [16]byte{} {
		return result, errors.New("family_member_header_refused")
	}
	offset, count := binary.LittleEndian.Uint32(prefix[16:]), binary.LittleEndian.Uint32(prefix[20:])
	slideOffset, slideCount := binary.LittleEndian.Uint32(prefix[312:]), binary.LittleEndian.Uint32(prefix[316:])
	if count == 0 || !boundedTable(len(prefix), offset, count, 32) || !boundedTable(len(prefix), slideOffset, slideCount, 56) {
		return result, errors.New("family_member_table_refused")
	}
	keys := map[[3]uint64]bool{}
	for index := uint32(0); index < count; index++ {
		raw := prefix[uint64(offset)+uint64(index)*32:]
		address, size, fileOffset := binary.LittleEndian.Uint64(raw), binary.LittleEndian.Uint64(raw[8:]), binary.LittleEndian.Uint64(raw[16:])
		maximum, protection := binary.LittleEndian.Uint32(raw[24:]), binary.LittleEndian.Uint32(raw[28:])
		if size == 0 || address < regionStart || address > regionStart+regionSize ||
			size > regionStart+regionSize-address || fileOffset > uint64(fileBytes) ||
			size > uint64(fileBytes)-fileOffset || address%4096 != 0 || size%4096 != 0 ||
			fileOffset%4096 != 0 || maximum > 7 || protection & ^maximum != 0 {
			return result, errors.New("family_member_mapping_refused")
		}
		keys[[3]uint64{address, size, fileOffset}] = true
		result.Mappings = append(result.Mappings, familyMapping{address, size, fileOffset})
	}
	seen := map[[3]uint64]bool{}
	for index := uint32(0); index < slideCount; index++ {
		raw := prefix[uint64(slideOffset)+uint64(index)*56:]
		key := [3]uint64{binary.LittleEndian.Uint64(raw), binary.LittleEndian.Uint64(raw[8:]), binary.LittleEndian.Uint64(raw[16:])}
		position, length := binary.LittleEndian.Uint64(raw[24:]), binary.LittleEndian.Uint64(raw[32:])
		if !keys[key] || seen[key] || position > uint64(fileBytes) || length > uint64(fileBytes)-position ||
			length != 0 && length < 8 {
			return result, errors.New("family_slide_extent_refused")
		}
		seen[key] = true
		if length > 0 {
			result.Slides = append(result.Slides, familySlide{position, length})
		}
	}
	for _, fileOffsets := range []bool{false, true} {
		mappings := append([]familyMapping(nil), result.Mappings...)
		start := func(m familyMapping) uint64 {
			if fileOffsets {
				return m.Offset
			}
			return m.Address
		}
		sort.Slice(mappings, func(i, j int) bool { return start(mappings[i]) < start(mappings[j]) })
		for index := 1; index < len(mappings); index++ {
			if start(mappings[index-1])+mappings[index-1].Size > start(mappings[index]) {
				return result, errors.New("family_member_mapping_overlap")
			}
		}
	}
	return result, nil
}

func slideMetadata(data []byte) (uint32, uint32, bool, error) {
	if len(data) != 8 {
		return 0, 0, false, errors.New("family_slide_header_refused")
	}
	version, page := binary.LittleEndian.Uint32(data), binary.LittleEndian.Uint32(data[4:])
	if version == 0 || page < 4096 || page > 65536 || page&(page-1) != 0 {
		return 0, 0, false, errors.New("family_slide_header_refused")
	}
	return version, page, (version == 3 || version == 5) && (page == 4096 || page == 16384), nil
}
