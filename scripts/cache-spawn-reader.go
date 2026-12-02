// Original narrow reader. Cache offsets are never treated as global file offsets.
// Formats: pinned Apple dyld_cache_format.h and XNU mach-o/loader.h (SOURCES.md).
package main

import (
	"bytes"
	"encoding/binary"
	"errors"
	"io"
)

const spawnImagePath = "/usr/lib/system/libsystem_kernel.dylib"

type spawnMember struct {
	Reader   io.ReaderAt
	Size     int64
	Mappings []familyMapping
}

type spawnView struct {
	Members []spawnMember
}

func spawnRead(source io.ReaderAt, fileSize int64, offset, length uint64) ([]byte, error) {
	if source == nil || fileSize < 0 || length == 0 || length > 1<<20 ||
		offset > uint64(fileSize) || length > uint64(fileSize)-offset {
		return nil, errors.New("spawn_read_extent_refused")
	}
	data := make([]byte, length)
	if _, err := io.ReadFull(io.NewSectionReader(source, int64(offset), int64(length)), data); err != nil {
		return nil, err
	}
	return data, nil
}

func (view *spawnView) readVM(address, length uint64) ([]byte, error) {
	if length == 0 || length > 1<<20 || length > ^uint64(0)-address {
		return nil, errors.New("spawn_read_extent_refused")
	}
	var selected *spawnMember
	var offset uint64
	for index := range view.Members {
		member := &view.Members[index]
		for _, mapping := range member.Mappings {
			if mapping.Size > ^uint64(0)-mapping.Address || address < mapping.Address ||
				address-mapping.Address >= mapping.Size {
				continue
			}
			delta := address - mapping.Address
			if selected != nil || length > mapping.Size-delta || delta > ^uint64(0)-mapping.Offset {
				return nil, errors.New("spawn_vm_mapping_refused")
			}
			selected, offset = member, mapping.Offset+delta
		}
	}
	if selected == nil {
		return nil, errors.New("spawn_vm_mapping_refused")
	}
	return spawnRead(selected.Reader, selected.Size, offset, length)
}

func spawnImage(source io.ReaderAt, size int64, prefix []byte) (uint64, uint32, error) {
	if len(prefix) < 456 {
		return 0, 0, errors.New("spawn_image_table_refused")
	}
	offset, count := binary.LittleEndian.Uint32(prefix[448:]), binary.LittleEndian.Uint32(prefix[452:])
	if offset < 456 || count == 0 || count > 8192 {
		return 0, count, errors.New("spawn_image_table_refused")
	}
	table, err := spawnRead(source, size, uint64(offset), uint64(count)*32)
	if err != nil {
		return 0, count, err
	}
	var address uint64
	matches := 0
	for index := uint32(0); index < count; index++ {
		entry := table[index*32 : (index+1)*32]
		pathOffset := binary.LittleEndian.Uint32(entry[24:])
		path, err := spawnRead(source, size, uint64(pathOffset), uint64(len(spawnImagePath)+1))
		if err != nil {
			return 0, count, err
		}
		if bytes.Equal(path, append([]byte(spawnImagePath), 0)) {
			address, matches = binary.LittleEndian.Uint64(entry), matches+1
		}
	}
	if matches != 1 || address == 0 || address%4 != 0 {
		return 0, count, errors.New("spawn_image_missing_or_ambiguous")
	}
	return address, count, nil
}
