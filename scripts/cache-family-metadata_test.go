// Original cache-family header fixtures, not a real cache family.
package main

import (
	"bytes"
	"encoding/binary"
	"io"
	"testing"
)

func familyFixture() ([]byte, [16]byte) {
	p := make([]byte, 4096)
	copy(p[:16], []byte("dyld_v1  arm64e"))
	p[88] = 1
	binary.LittleEndian.PutUint32(p[16:], 512)
	binary.LittleEndian.PutUint32(p[20:], 1)
	binary.LittleEndian.PutUint32(p[312:], 544)
	binary.LittleEndian.PutUint32(p[316:], 1)
	binary.LittleEndian.PutUint64(p[512:], 0x180000000)
	binary.LittleEndian.PutUint64(p[520:], 4096)
	binary.LittleEndian.PutUint64(p[528:], 0)
	binary.LittleEndian.PutUint32(p[536:], 5)
	binary.LittleEndian.PutUint32(p[540:], 5)
	binary.LittleEndian.PutUint64(p[544:], 0x180000000)
	binary.LittleEndian.PutUint64(p[552:], 4096)
	binary.LittleEndian.PutUint64(p[560:], 0)
	binary.LittleEndian.PutUint64(p[568:], 4096)
	binary.LittleEndian.PutUint64(p[576:], 16)
	binary.LittleEndian.PutUint32(p[592:], 5)
	binary.LittleEndian.PutUint32(p[596:], 5)
	var uuid [16]byte
	uuid[0] = 1
	return p, uuid
}

func TestFamilyEntriesBoundedSuffixAndIdentity(t *testing.T) {
	p, _ := familyFixture()
	binary.LittleEndian.PutUint32(p[392:], 1024)
	binary.LittleEndian.PutUint32(p[396:], 1)
	p[1024] = 2
	binary.LittleEndian.PutUint64(p[1040:], 4096)
	copy(p[1048:], []byte(".01.data"))
	entries, err := familyEntries(bytes.NewReader(p), p, int64(len(p)))
	if err != nil || len(entries) != 1 || entries[0].Suffix != ".01.data" || entries[0].VMOffset != 4096 {
		t.Fatal("valid family entry refused")
	}
	copy(p[1048:], []byte("../escape"))
	if _, err := familyEntries(bytes.NewReader(p), p, int64(len(p))); err == nil {
		t.Fatal("traversal suffix accepted")
	}
	binary.LittleEndian.PutUint32(p[396:], 0xffffffff)
	if _, err := familyEntries(bytes.NewReader(p), p, int64(len(p))); err == nil {
		t.Fatal("unbounded family table accepted")
	}
}

type familyTableReader struct {
	reader io.ReaderAt
	bytes  int
	offset int64
}

func (r *familyTableReader) ReadAt(p []byte, off int64) (int, error) {
	r.bytes += len(p)
	r.offset = off
	return r.reader.ReadAt(p, off)
}

func TestFamilyTableMayLiveOutsideHeaderPrefixWithoutFullFileRead(t *testing.T) {
	p, _ := familyFixture()
	binary.LittleEndian.PutUint32(p[392:], 6000)
	binary.LittleEndian.PutUint32(p[396:], 1)
	file := make([]byte, 8192)
	copy(file, p)
	file[6000] = 2
	binary.LittleEndian.PutUint64(file[6016:], 4096)
	copy(file[6024:], []byte(".01.data"))
	reader := &familyTableReader{reader: bytes.NewReader(file)}
	entries, err := familyEntries(reader, p, int64(len(file)))
	if err != nil || len(entries) != 1 || reader.bytes != 56 || reader.offset != 6000 {
		t.Fatal("referenced table was not read as its exact bounded range")
	}
	if _, err := familyEntries(reader, p, 6001); err == nil {
		t.Fatal("table outside logical file accepted")
	}
}

func TestMemberMappingAndSlideExtentsAreMetadataOnly(t *testing.T) {
	p, uuid := familyFixture()
	member, err := memberMetadata(p, 8192, uuid, 0x180000000, 7<<30)
	if err != nil || len(member.Mappings) != 1 || len(member.Slides) != 1 || member.Slides[0].Offset != 4096 {
		t.Fatal("valid member metadata refused")
	}
	uuid[1] = 3
	if _, err := memberMetadata(p, 8192, uuid, 0x180000000, 7<<30); err == nil {
		t.Fatal("wrong member identity accepted")
	}
}

func TestBadMemberBoundsAndMappingDisagreementRefuse(t *testing.T) {
	for _, change := range []func([]byte){
		func(p []byte) { binary.LittleEndian.PutUint64(p[520:], 16384) },
		func(p []byte) { binary.LittleEndian.PutUint32(p[312:], 4090) },
		func(p []byte) { binary.LittleEndian.PutUint64(p[552:], 8192) },
		func(p []byte) { binary.LittleEndian.PutUint64(p[568:], 8192) },
	} {
		p, uuid := familyFixture()
		change(p)
		if _, err := memberMetadata(p, 8192, uuid, 0x180000000, 7<<30); err == nil {
			t.Fatal("contradictory mapping/slide metadata accepted")
		}
	}
}

func TestSlideFormatSupportIsNotRuntimeAcceptance(t *testing.T) {
	for _, v := range []uint32{3, 5, 6} {
		p := make([]byte, 8)
		binary.LittleEndian.PutUint32(p, v)
		binary.LittleEndian.PutUint32(p[4:], 16384)
		version, page, supported, err := slideMetadata(p)
		if err != nil || version != v || page != 16384 || supported != (v == 3 || v == 5) {
			t.Fatal("slide format classified incorrectly")
		}
	}
	if _, _, _, err := slideMetadata([]byte("short")); err == nil {
		t.Fatal("truncated slide metadata accepted")
	}
}
