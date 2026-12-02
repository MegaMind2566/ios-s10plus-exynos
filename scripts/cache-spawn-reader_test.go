// Original split-cache fixtures, not Apple images.
package main

import (
	"bytes"
	"encoding/binary"
	"testing"
)

func TestSpawnVMReadUsesTheOwningMemberNotTheSameOffsetInAnotherFile(t *testing.T) {
	first, second := bytes.Repeat([]byte{1}, 4096), bytes.Repeat([]byte{2}, 4096)
	view := spawnView{Members: []spawnMember{
		{bytes.NewReader(first), 4096, []familyMapping{{0x1000, 4096, 0}}},
		{bytes.NewReader(second), 4096, []familyMapping{{0x3000, 4096, 0}}},
	}}
	data, err := view.readVM(0x3010, 4)
	if err != nil || !bytes.Equal(data, []byte{2, 2, 2, 2}) {
		t.Fatal("VM read used the wrong physical member")
	}
}

func TestSpawnVMReadRefusesGapsOverlapOverflowAndCrossMappingReads(t *testing.T) {
	reader := bytes.NewReader(make([]byte, 4096))
	view := spawnView{Members: []spawnMember{{reader, 4096, []familyMapping{{0x1000, 4096, 0}}}}}
	for _, args := range [][2]uint64{{0x999, 4}, {0x1ffe, 4}, {^uint64(0) - 1, 4}, {0x1000, 0}, {0x1000, (1 << 20) + 1}} {
		if _, err := view.readVM(args[0], args[1]); err == nil {
			t.Fatal("invalid VM extent accepted")
		}
	}
	view.Members = append(view.Members, view.Members[0])
	if _, err := view.readVM(0x1000, 4); err == nil {
		t.Fatal("ambiguous VM extent accepted")
	}
}

func TestSpawnImageSelectionIsExactUniqueAndBounded(t *testing.T) {
	file := make([]byte, 4096)
	binary.LittleEndian.PutUint32(file[448:], 512)
	binary.LittleEndian.PutUint32(file[452:], 1)
	binary.LittleEndian.PutUint64(file[512:], 0x180010000)
	binary.LittleEndian.PutUint32(file[536:], 1024)
	copy(file[1024:], spawnImagePath)
	reader := bytes.NewReader(file)
	address, count, err := spawnImage(reader, int64(len(file)), file[:456])
	if err != nil || count != 1 || address != 0x180010000 {
		t.Fatal("exact physical image was not selected")
	}
	file[1024+len(spawnImagePath)] = 'x'
	if _, _, err := spawnImage(reader, int64(len(file)), file[:456]); err == nil {
		t.Fatal("path prefix accepted as exact identity")
	}
	file[1024+len(spawnImagePath)] = 0
	copy(file[544:576], file[512:544])
	binary.LittleEndian.PutUint32(file[452:], 2)
	if _, _, err := spawnImage(reader, int64(len(file)), file[:456]); err == nil {
		t.Fatal("duplicate image identity accepted")
	}
	binary.LittleEndian.PutUint32(file[452:], 8193)
	if _, _, err := spawnImage(reader, int64(len(file)), file[:456]); err == nil {
		t.Fatal("image table budget not enforced")
	}
}
