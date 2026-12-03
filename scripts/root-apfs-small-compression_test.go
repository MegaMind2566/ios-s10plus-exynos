// Small decmpfs controls. The original one-MiB raw-stream copier is unchanged.
package main

import (
	"bytes"
	"encoding/binary"
	"testing"

	"github.com/blacktop/go-apfs/types"
)

func smallHeaderFixture(size uint64) []byte {
	data := make([]byte, 17)
	binary.LittleEndian.PutUint32(data, 0x636d7066)
	binary.LittleEndian.PutUint32(data[4:], 9)
	binary.LittleEndian.PutUint64(data[8:], size)
	data[16] = 0xcc
	return data
}

func TestSmallCompressionHeaderUsesExactLittleEndianLogicalSize(t *testing.T) {
	header, err := inspectSmallCompressionValue(smallHeaderFixture(1<<32+123), 1<<32+123)
	if err != nil || header.Type != 9 || header.Uncompressed != 1<<32+123 {
		t.Fatal("exact compression header changed", err)
	}
	for _, control := range [][]byte{nil, make([]byte, 16), smallHeaderFixture(1235)} {
		if _, err := inspectSmallCompressionValue(control, 1234); err == nil {
			t.Fatal("invalid compression header accepted")
		}
	}
}

func TestSmallCompressionBatchRefusesOtherNamesDuplicatesAndOldSizeExcess(t *testing.T) {
	good := smallCompressionRequest{"OS", 19, "com.apple.decmpfs", 77, 17, 1234, 0}
	if total, err := validateSmallCompressionRequests([]smallCompressionRequest{good}); err != nil || total != 17 {
		t.Fatal("valid small request refused", err)
	}
	for _, control := range []smallCompressionRequest{
		{"OS", 19, "com.apple.ResourceFork", 77, 17, 1234, 0},
		{"OS", 19, "com.apple.decmpfs", 77, (1 << 20) + 1, 1234, 0},
		{"OS", 19, "com.apple.decmpfs", 77, 17, 1234, 1},
		{"foreign", 19, "com.apple.decmpfs", 77, 17, 1234, 0},
		{"OS", 19, "com.apple.decmpfs", 0, 17, 1234, 0},
	} {
		if _, err := validateSmallCompressionRequests([]smallCompressionRequest{control}); err == nil {
			t.Fatal("unselected or over-budget stream accepted")
		}
	}
	if _, err := validateSmallCompressionRequests([]smallCompressionRequest{good, good}); err == nil {
		t.Fatal("duplicate inode request accepted")
	}
	tooMany := make([]smallCompressionRequest, 4097)
	for index := range tooMany {
		tooMany[index] = smallCompressionRequest{"OS", uint64(index + 1), "com.apple.decmpfs", 77, 17, 1234, 0}
	}
	if _, err := validateSmallCompressionRequests(tooMany[:4096]); err != nil {
		t.Fatal("exact request budget refused", err)
	}
	if _, err := validateSmallCompressionRequests(tooMany); err == nil {
		t.Fatal("batch request budget exceeded")
	}
	for index := range 17 {
		tooMany[index].Bytes = 1 << 20
	}
	if total, err := validateSmallCompressionRequests(tooMany[:16]); err != nil || total != 16<<20 {
		t.Fatal("exact aggregate budget refused", err)
	}
	if _, err := validateSmallCompressionRequests(tooMany[:17]); err == nil {
		t.Fatal("aggregate byte budget exceeded")
	}
}

func smallExtentFixture(id, block, flags, crypto uint64) types.NodeEntry {
	var value types.JFileExtentValT
	value.LenAndFlags, value.PhysBlockNum, value.CryptoID = flags<<56|4096, block, crypto
	return types.NodeEntry{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_FILE_EXTENT)<<60 | id},
		Key: types.JFileExtentKeyT{LogicalAddr: 0}, Val: value}
}

func TestSmallCompressionExtentAdapterRetainsOriginalCopyGeometry(t *testing.T) {
	records := types.FSRecords{smallExtentFixture(77, 1, 0, 0)}
	extents, err := smallAttributeExtents(77, 16384, records, nil)
	if err != nil {
		t.Fatal(err)
	}
	image := make([]byte, 16384)
	copy(image[4096:], smallHeaderFixture(1234))
	var output bytes.Buffer
	if _, err := copyBoundedStream(bytes.NewReader(image), &output, 16384, 17, extents); err != nil ||
		!bytes.Equal(output.Bytes(), smallHeaderFixture(1234)) {
		t.Fatal("unchanged bounded copier lost logical stream bytes", err)
	}
	var fext types.FextNodeEntry
	fext.Key.PrivateID, fext.Val.PhysBlockNum, fext.Val.LenAndFlags = 77, 1, 4096
	if got, err := smallAttributeExtents(77, 16384, nil, []types.FextNodeEntry{fext}); err != nil || len(got) != 1 {
		t.Fatal("valid separate Fext mapping refused", err)
	}
}

func TestSmallCompressionExtentAdapterRefusesIdentityFlagsCryptoAndUnknownClasses(t *testing.T) {
	for _, records := range []types.FSRecords{
		{smallExtentFixture(78, 1, 0, 0)}, {smallExtentFixture(77, 1, 1, 0)},
		{smallExtentFixture(77, 1, 0, 9)}, {smallExtentFixture(77, 1<<63, 0, 0)},
		{{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_CRYPTO_STATE)<<60 | 77}}},
	} {
		if _, err := smallAttributeExtents(77, 16384, records, nil); err == nil {
			t.Fatal("invalid stream mapping accepted")
		}
	}
	var fext types.FextNodeEntry
	fext.Key.PrivateID, fext.Val.PhysBlockNum, fext.Val.LenAndFlags = 78, 1, 4096
	if _, err := smallAttributeExtents(77, 16384, nil, []types.FextNodeEntry{fext}); err == nil {
		t.Fatal("foreign Fext stream accepted")
	}
}
