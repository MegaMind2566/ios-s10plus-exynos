// Original minimal Mach-O command fixtures; contain no Apple function bytes.
package main

import (
	"bytes"
	"encoding/binary"
	"testing"
)

func spawnMachOFixture() (*spawnView, []byte, []int) {
	text, linkedit := make([]byte, 4096), bytes.Repeat([]byte{7}, 4096)
	put32 := func(offset int, value uint32) { binary.LittleEndian.PutUint32(text[offset:], value) }
	put64 := func(offset int, value uint64) { binary.LittleEndian.PutUint64(text[offset:], value) }
	put32(0, 0xfeedfacf)
	put32(4, 0x100000c)
	put32(8, 2)
	put32(12, 6)
	put32(16, 5)
	command := 32
	offsets := []int{command}
	put32(command, 0x19)
	put32(command+4, 152)
	copy(text[command+8:], "__TEXT")
	put64(command+24, 0x1000)
	put64(command+32, 4096)
	put64(command+48, 4096)
	put32(command+56, 5)
	put32(command+60, 5)
	put32(command+64, 1)
	copy(text[command+72:], "__text")
	copy(text[command+88:], "__TEXT")
	put64(command+104, 0x1800)
	put64(command+112, 256)
	command += 152
	offsets = append(offsets, command)
	put32(command, 0x19)
	put32(command+4, 72)
	copy(text[command+8:], "__LINKEDIT")
	put64(command+24, 0x4000)
	put64(command+32, 4096)
	put64(command+40, 0)
	put64(command+48, 4096)
	put32(command+56, 1)
	put32(command+60, 1)
	command += 72
	offsets = append(offsets, command)
	put32(command, 0xd)
	idSize := (24 + len(spawnImagePath) + 1 + 7) &^ 7
	put32(command+4, uint32(idSize))
	put32(command+8, 24)
	copy(text[command+24:], spawnImagePath)
	command += idSize
	offsets = append(offsets, command)
	for _, kind := range []uint32{0x26, 0x80000033} {
		put32(command, kind)
		put32(command+4, 16)
		put32(command+8, 32)
		put32(command+12, 16)
		command += 16
	}
	put32(20, uint32(command-32))
	return &spawnView{Members: []spawnMember{
		{bytes.NewReader(text), 4096, []familyMapping{{0x1000, 4096, 0}}},
		{bytes.NewReader(linkedit), 4096, []familyMapping{{0x4000, 4096, 0}}},
	}}, text, offsets
}

func TestSpawnMachOReadsOnlyCommandsAndTranslatesLinkeditThroughItsVM(t *testing.T) {
	view, _, _ := spawnMachOFixture()
	image, err := spawnMachO(view, 0x1000)
	if err != nil || image.CodeStart != 0x1800 || image.CodeSize != 256 {
		t.Fatal("bounded ARM64e command fixture refused", err)
	}
	data, err := image.linkedit(view, 32, 16)
	if err != nil || !bytes.Equal(data, bytes.Repeat([]byte{7}, 16)) {
		t.Fatal("linkedit read used the text member with the same physical offset")
	}
	if _, err := image.linkedit(view, 4090, 16); err == nil {
		t.Fatal("out-of-segment linkedit extent accepted")
	}
}

func TestSpawnMachORefusesWrongIdentityCommandsAndMissingFunctionStarts(t *testing.T) {
	for _, change := range []func([]byte, []int){
		func(p []byte, _ []int) { binary.LittleEndian.PutUint32(p[8:], 0) },
		func(p []byte, _ []int) { binary.LittleEndian.PutUint32(p[20:], 65537) },
		func(p []byte, offsets []int) { binary.LittleEndian.PutUint32(p[offsets[0]+4:], 8) },
		func(p []byte, offsets []int) { p[offsets[2]+24] = 'x' },
		func(p []byte, offsets []int) { binary.LittleEndian.PutUint32(p[offsets[3]:], 0) },
		func(p []byte, offsets []int) { binary.LittleEndian.PutUint32(p[offsets[3]+12:], (1<<20)+1) },
		func(p []byte, offsets []int) { binary.LittleEndian.PutUint64(p[offsets[0]+112:], 8192) },
	} {
		view, data, offsets := spawnMachOFixture()
		change(data, offsets)
		if _, err := spawnMachO(view, 0x1000); err == nil {
			t.Fatal("unsupported or contradictory Mach-O accepted")
		}
	}
}
