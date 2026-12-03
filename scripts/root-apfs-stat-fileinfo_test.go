// Original file-data-hash descriptor controls; no hash bytes or firmware inputs.
package main

import (
	"errors"
	"testing"

	"github.com/blacktop/go-apfs/types"
)

func statFileInfoFixture(id, block uint64, length uint16, size uint8) types.NodeEntry {
	return types.NodeEntry{
		Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_FILE_INFO)<<60 | id},
		Key: struct{ InfoAndLba uint64 }{1<<56 | block},
		Val: struct {
			HashedLen uint16
			HashSize  uint8
		}{length, size},
	}
}

func TestStatFileInfoMeasuredCountIsSeparateFromUnchangedV1MetadataCap(t *testing.T) {
	request := statRequest{"SystemOS", 19, 8, 0, 1}
	records := types.FSRecords{statInodeFixture(19, false, 1)}
	for index := range 8029 {
		records = append(records, statFileInfoFixture(19, uint64(100+index*4), 4, 32))
	}
	if _, err := projectInodeStat(request, records); err == nil {
		t.Fatal("original v1 record refusal changed")
	}
	result, observation, err := projectInodeStatWithFileInfo(request, records, 1<<30, 8029*16384)
	if err != nil || observation.Records != 8029 || observation.HashedBlocks != 8029*4 ||
		result.Metadata.UID != 501 || result.RecordTypes&(1<<13) == 0 {
		t.Fatal("file-data descriptors lost or consumed the metadata budget", err)
	}
}

func TestStatFileInfoRefusesMalformedUnknownForeignAndOverlappingDescriptors(t *testing.T) {
	request := statRequest{"SystemOS", 19, 8, 0, 1}
	for _, control := range []struct {
		name string
		info types.NodeEntry
	}{
		{"zero length", statFileInfoFixture(19, 100, 0, 32)},
		{"unknown hash size", statFileInfoFixture(19, 100, 4, 33)},
		{"foreign inode", statFileInfoFixture(20, 100, 4, 32)},
		{"outside image", statFileInfoFixture(19, (1<<20)/4096-1, 4, 32)},
		{"overlap", statFileInfoFixture(19, 102, 4, 32)},
		{"mixed hash sizes", statFileInfoFixture(19, 104, 4, 64)},
		{"unknown subtype", types.NodeEntry{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_FILE_INFO)<<60 | 19},
			Key: struct{ InfoAndLba uint64 }{2<<56 | 104},
			Val: struct {
				HashedLen uint16
				HashSize  uint8
			}{4, 32}}},
		{"malformed descriptor", types.NodeEntry{Hdr: types.JKeyT{
			ObjIDAndType: uint64(types.APFS_TYPE_FILE_INFO)<<60 | 19}, Key: "wrong", Val: uint8(1)}},
	} {
		t.Run(control.name, func(t *testing.T) {
			records := types.FSRecords{statInodeFixture(19, false, 1),
				statFileInfoFixture(19, 100, 4, 32), control.info}
			if _, _, err := projectInodeStatWithFileInfo(request, records, 1<<20, 32768); err == nil {
				t.Fatal("invalid file-data descriptor accepted")
			}
		})
	}
}

func TestStatFileInfoChecksFileSizeAndRemainingMetadataLimit(t *testing.T) {
	request := statRequest{"SystemOS", 19, 8, 0, 1}
	records := types.FSRecords{statInodeFixture(19, false, 1), statFileInfoFixture(19, 100, 4, 32)}
	for _, size := range []uint64{0, 1, (16 << 30) + 1} {
		if _, _, err := projectInodeStatWithFileInfo(request, records, 1<<30, size); err == nil {
			t.Fatal("contradictory inventoried file size accepted")
		}
	}
	for range 256 {
		records = append(records, types.NodeEntry{
			Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_FILE_EXTENT)<<60 | 19}})
	}
	if _, _, err := projectInodeStatWithFileInfo(request, records, 1<<30, 16384); err == nil {
		t.Fatal("file-data profile increased the ordinary metadata cap")
	}
}

func TestStatFileInfoExactDescriptorBudgetThenNextRefuses(t *testing.T) {
	request := statRequest{"SystemOS", 19, 8, 0, 1}
	records := types.FSRecords{statInodeFixture(19, false, 1)}
	for index := range 65536 {
		records = append(records, statFileInfoFixture(19, uint64(100+index), 1, 32))
	}
	if _, _, err := projectInodeStatWithFileInfo(request, records, 1<<30, 65537*4096); err != nil {
		t.Fatal("exact descriptor budget refused", err)
	}
	records = append(records, statFileInfoFixture(19, 100+65536, 1, 32))
	if _, _, err := projectInodeStatWithFileInfo(request, records, 1<<30, 65537*4096); err == nil {
		t.Fatal("next descriptor above its separate budget accepted")
	}
}

func TestStatFileInfoRefusalPreservesOnlyBoundedScalarDiagnostics(t *testing.T) {
	records := types.FSRecords{statInodeFixture(19, false, 1),
		statFileInfoFixture(19, 100, 4, 20)}
	_, _, err := projectInodeStatWithFileInfo(statRequest{"SystemOS", 19, 8, 0, 1},
		records, 1<<20, 16384)
	var refused *statFileInfoDescriptorError
	if !errors.As(err, &refused) || refused.Subtype != 1 || refused.Length != 4 ||
		refused.HashSize != 20 || !refused.BlockSpanWithinImage ||
		err.Error() != "stat_file_info_descriptor_refused" {
		t.Fatal("descriptor refusal lost its bounded scalar observations", err)
	}
}
