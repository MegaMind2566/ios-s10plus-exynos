// Only the command and linkedit fields required by this fixed-symbol probe.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"errors"
)

type spawnExtent struct {
	Offset, Size uint64
}

type spawnMachImage struct {
	Base, CodeStart, CodeSize, LinkAddress, LinkOffset, LinkSize uint64
	Starts, Exports                                              spawnExtent
	CommandsSHA256                                               [32]byte
}

func (image *spawnMachImage) linkedit(view *spawnView, offset, length uint64) ([]byte, error) {
	if offset < image.LinkOffset || offset-image.LinkOffset > image.LinkSize ||
		length == 0 || length > image.LinkSize-(offset-image.LinkOffset) {
		return nil, errors.New("spawn_linkedit_extent_refused")
	}
	return view.readVM(image.LinkAddress+(offset-image.LinkOffset), length)
}

func spawnMachO(view *spawnView, base uint64) (*spawnMachImage, error) {
	refused := errors.New("spawn_macho_commands_refused")
	header, err := view.readVM(base, 32)
	if err != nil {
		return nil, err
	}
	u32, u64 := binary.LittleEndian.Uint32, binary.LittleEndian.Uint64
	count, length := u32(header[16:]), u32(header[20:])
	if u32(header) != 0xfeedfacf || u32(header[4:]) != 0x100000c ||
		u32(header[8:])&0xffffff != 2 || u32(header[12:]) != 6 ||
		count == 0 || count > 128 || length < 8 || length > 65536 {
		return nil, refused
	}
	data, err := view.readVM(base, 32+uint64(length))
	if err != nil {
		return nil, err
	}
	image := &spawnMachImage{Base: base, CommandsSHA256: sha256.Sum256(data)}
	texts, codes, links, identities, starts, exports := 0, 0, 0, 0, 0, 0
	position := 32
	for index := uint32(0); index < count; index++ {
		if len(data)-position < 8 {
			return nil, refused
		}
		cmd, size := u32(data[position:]), u32(data[position+4:])
		if size < 8 || size%8 != 0 || uint64(size) > uint64(len(data)-position) {
			return nil, refused
		}
		command := data[position : position+int(size)]
		position += int(size)
		switch cmd {
		case 0x19: // LC_SEGMENT_64
			if size < 72 {
				return nil, refused
			}
			sections := u32(command[64:])
			if sections > 256 || uint64(size) != 72+uint64(sections)*80 {
				return nil, refused
			}
			name := string(bytes.TrimRight(command[8:24], "\x00"))
			address, vmSize := u64(command[24:]), u64(command[32:])
			fileOffset, fileSize := u64(command[40:]), u64(command[48:])
			maximum, protection := u32(command[56:]), u32(command[60:])
			if vmSize > ^uint64(0)-address || fileSize > vmSize ||
				fileSize > ^uint64(0)-fileOffset || maximum > 7 || protection & ^maximum != 0 {
				return nil, refused
			}
			if name == "__TEXT" {
				texts++
				if address != base || uint64(len(data)) > fileSize {
					return nil, refused
				}
			}
			if name == "__LINKEDIT" {
				links++
				if protection&4 != 0 || fileSize == 0 {
					return nil, refused
				}
				image.LinkAddress, image.LinkOffset, image.LinkSize = address, fileOffset, fileSize
			}
			for section := uint32(0); section < sections; section++ {
				raw := command[72+section*80 : 72+(section+1)*80]
				if string(bytes.TrimRight(raw[:16], "\x00")) != "__text" {
					continue
				}
				start, span := u64(raw[32:]), u64(raw[40:])
				if string(bytes.TrimRight(raw[16:32], "\x00")) != name || protection&4 == 0 ||
					start < address || start-address >= fileSize || span == 0 || span > fileSize-(start-address) ||
					start%4 != 0 || span%4 != 0 {
					return nil, refused
				}
				codes++
				image.CodeStart, image.CodeSize = start, span
			}
		case 0xd: // LC_ID_DYLIB
			if size < 24 {
				return nil, refused
			}
			offset := u32(command[8:])
			if offset < 24 || offset >= size {
				return nil, refused
			}
			tail := command[offset:]
			end := bytes.IndexByte(tail, 0)
			if end < 0 || string(tail[:end]) != spawnImagePath {
				return nil, errors.New("spawn_install_identity_refused")
			}
			identities++
		case 0x26, 0x80000033: // LC_FUNCTION_STARTS / LC_DYLD_EXPORTS_TRIE
			if size != 16 {
				return nil, refused
			}
			extent := spawnExtent{uint64(u32(command[8:])), uint64(u32(command[12:]))}
			if cmd == 0x26 {
				starts++
				image.Starts = extent
			} else {
				exports++
				image.Exports = extent
			}
		case 0x22, 0x80000022: // LC_DYLD_INFO[_ONLY], export fields only
			if size != 48 {
				return nil, refused
			}
			extent := spawnExtent{uint64(u32(command[40:])), uint64(u32(command[44:]))}
			if extent.Size != 0 {
				exports++
				image.Exports = extent
			}
		}
	}
	if position != len(data) || texts != 1 || codes != 1 || links != 1 ||
		identities != 1 || starts != 1 || exports != 1 {
		return nil, refused
	}
	for _, extent := range []spawnExtent{image.Starts, image.Exports} {
		if extent.Size == 0 || extent.Size > 1<<20 || extent.Offset < image.LinkOffset ||
			extent.Offset-image.LinkOffset > image.LinkSize ||
			extent.Size > image.LinkSize-(extent.Offset-image.LinkOffset) {
			return nil, errors.New("spawn_linkedit_extent_refused")
		}
	}
	return image, nil
}
