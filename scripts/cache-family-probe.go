// Read-only family metadata; no cache payload or instruction export.
package main

import (
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"errors"
	"io"
	"sort"

	apfs "github.com/blacktop/go-apfs"
	"github.com/blacktop/go-apfs/types"
)

func probeCacheFamily(filesystem *apfs.Reader, main *apfs.File, variant int, observed map[string]any, view *spawnView) (map[string]any, error) {
	prefix := make([]byte, 65536)
	if _, err := io.ReadFull(io.NewSectionReader(main, 0, int64(len(prefix))), prefix); err != nil {
		return nil, err
	}
	first := sha256.Sum256(prefix)
	if hex.EncodeToString(first[:]) != "0d7bfe66bae3e81a1dbb6d33d731de1d0d40c8adac0798a88e73f38e0a9cd66d" {
		return nil, errors.New("family_main_prefix_mismatch")
	}
	offset, count := binary.LittleEndian.Uint32(prefix[392:]), binary.LittleEndian.Uint32(prefix[396:])
	tableEnd := uint64(offset) + uint64(count)*56
	observed["table_offset"], observed["entry_count"], observed["entry_bytes"] = offset, count, 56
	observed["prefix_bytes"], observed["file_bytes"] = len(prefix), main.Size
	observed["table_fits_prefix"], observed["table_fits_file"] = tableEnd <= uint64(len(prefix)), tableEnd <= uint64(main.Size)
	entries, err := familyEntries(main, prefix, main.Size)
	if err != nil {
		return nil, err
	}
	if len(entries) != 79 {
		return nil, errors.New("family_table_refused")
	}
	start, span, slide := binary.LittleEndian.Uint64(prefix[224:]), binary.LittleEndian.Uint64(prefix[232:]), binary.LittleEndian.Uint64(prefix[240:])
	var primary [16]byte
	copy(primary[:], prefix[88:104])
	initial, err := memberMetadata(prefix, main.Size, primary, start, span)
	if err != nil {
		return nil, err
	}
	mappings := append([]familyMapping(nil), initial.Mappings...)
	if view != nil {
		view.Members = append(view.Members, spawnMember{main, main.Size, initial.Mappings})
	}
	directory := uint64(types.ROOT_DIR_INO_NUM)
	parts := cachePaths[variant]
	for _, name := range parts[:len(parts)-1] {
		children, err := filesystem.ReadDirID(directory)
		if err != nil {
			return nil, err
		}
		matches := 0
		validType := false
		for _, child := range children {
			if child.Name == name {
				directory, matches = child.ID, matches+1
				validType = child.Type == uint16(types.DT_DIR)
			}
		}
		if matches != 1 || !validType {
			return nil, errors.New("family_directory_refused")
		}
	}
	children, err := filesystem.ReadDirID(directory)
	if err != nil {
		return nil, err
	}
	digest := sha256.New()
	digest.Write(prefix)
	headerBytes, slideRegions := len(prefix), 0
	versions, pages := map[uint32]bool{}, map[uint32]bool{}
	knownFormats := true
	readSlides := func(file *apfs.File, regions []familySlide) error {
		for _, region := range regions {
			header := make([]byte, 8)
			if _, err := io.ReadFull(io.NewSectionReader(file, int64(region.Offset), 8), header); err != nil {
				return err
			}
			version, page, supported, err := slideMetadata(header)
			if err != nil {
				return err
			}
			versions[version], pages[page], knownFormats = true, true, knownFormats && supported
			slideRegions++
		}
		return nil
	}
	if err := readSlides(main, initial.Slides); err != nil {
		return nil, err
	}
	for _, member := range entries {
		name := parts[len(parts)-1] + member.Suffix
		var id uint64
		matches := 0
		validType := false
		for _, child := range children {
			if child.Name == name {
				id, matches = child.ID, matches+1
				validType = child.Type == uint16(types.DT_REG)
			}
		}
		if matches != 1 || !validType {
			return nil, errors.New("family_member_missing_or_ambiguous")
		}
		file, err := filesystem.OpenFileID(id)
		if err != nil {
			return nil, err
		}
		if !file.Mode.IsRegular() || file.Size < 456 {
			return nil, errors.New("family_member_header_refused")
		}
		data := make([]byte, min(int64(65536), file.Size))
		if _, err := io.ReadFull(io.NewSectionReader(file, 0, int64(len(data))), data); err != nil {
			return nil, err
		}
		info, err := memberMetadata(data, file.Size, member.UUID, start, span)
		if err != nil {
			return nil, err
		}
		minimum := info.Mappings[0].Address
		for _, mapping := range info.Mappings {
			minimum = min(minimum, mapping.Address)
		}
		if member.VMOffset > span || minimum != start+member.VMOffset {
			return nil, errors.New("family_member_vm_offset_refused")
		}
		mappings = append(mappings, info.Mappings...)
		if view != nil {
			view.Members = append(view.Members, spawnMember{file, file.Size, info.Mappings})
		}
		headerBytes += len(data)
		digest.Write(data)
		if err := readSlides(file, info.Slides); err != nil {
			return nil, err
		}
	}
	sort.Slice(mappings, func(i, j int) bool { return mappings[i].Address < mappings[j].Address })
	end := start
	for _, mapping := range mappings {
		if mapping.Address < end {
			return nil, errors.New("family_global_mapping_overlap")
		}
		end = mapping.Address + mapping.Size
	}
	toList := func(set map[uint32]bool) []uint32 {
		result := make([]uint32, 0, len(set))
		for value := range set {
			result = append(result, value)
		}
		sort.Slice(result, func(i, j int) bool { return result[i] < result[j] })
		return result
	}
	return map[string]any{
		"subcache_members_verified": len(entries), "mapping_count": len(mappings),
		"slide_region_count": slideRegions, "header_bytes_read": headerBytes,
		"header_set_sha256": hex.EncodeToString(digest.Sum(nil)), "uuid_membership_verified": true,
		"global_mapping_nonoverlap": true, "maximum_mapped_end": end,
		"fits_seven_gib_all_slides":      slide <= ^uint64(0)-end && end+slide <= start+(7<<30),
		"baseline_slide_formats_present": knownFormats && slideRegions > 0, "slide_versions": toList(versions),
		"slide_page_bytes": toList(pages), "all_payloads_verified": false, "signatures_verified": false,
		"kernel_runtime": "NOT_RUN",
	}, nil
}
