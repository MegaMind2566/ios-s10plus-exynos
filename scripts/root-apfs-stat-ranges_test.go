// Logical-byte descriptor controls; the earlier physical v2 controls stay intact.
package main

import (
	"testing"

	"github.com/blacktop/go-apfs/types"
)

func statRangeInode(size uint64) types.NodeEntry {
	inode := statInodeFixture(19, false, 1)
	value := inode.Val.(types.JInodeVal)
	value.BsdFlags = 0
	value.Xfields = []types.Xfield{{XType: types.INO_EXT_TYPE_DSTREAM, XSize: 40,
		Field: types.JDstreamT{Size: size, AllocedSize: (size + 4095) / 4096 * 4096}}}
	inode.Val = value
	return inode
}

func TestStatRangesUseFileByteOffsetsNotPhysicalBlockNumbers(t *testing.T) {
	request := statRequest{"SystemOS", 19, 8, 0, 1}
	records := types.FSRecords{statRangeInode(32767),
		statFileInfoFixture(19, 0, 4, 32), statFileInfoFixture(19, 16384, 4, 32)}
	if _, _, err := projectInodeStatWithFileInfo(request, records, 1<<20, 32767); err == nil {
		t.Fatal("historical physical v2 hypothesis changed")
	}
	result, observation, err := projectInodeStatFileRanges(request, records, 1<<20, 32767)
	if err != nil || observation.Records != 2 || observation.HashedBlocks != 8 ||
		result.Private != 77 || result.Metadata.UID != 501 || result.RecordTypes&(1<<13) == 0 {
		t.Fatal("logical-byte descriptor coverage failed", err)
	}
}

func TestStatRangesRefuseGapsOverlapAlignmentAndLogicalEndBeyondFile(t *testing.T) {
	request := statRequest{"SystemOS", 19, 8, 0, 1}
	for _, control := range []struct {
		name   string
		ranges types.FSRecords
	}{
		{"missing prefix", types.FSRecords{statFileInfoFixture(19, 16384, 4, 32)}},
		{"gap", types.FSRecords{statFileInfoFixture(19, 0, 1, 32), statFileInfoFixture(19, 16384, 4, 32)}},
		{"overlap", types.FSRecords{statFileInfoFixture(19, 0, 4, 32), statFileInfoFixture(19, 12288, 5, 32)}},
		{"misaligned", types.FSRecords{statFileInfoFixture(19, 1, 8, 32)}},
		{"incomplete", types.FSRecords{statFileInfoFixture(19, 0, 4, 32)}},
		{"beyond file", types.FSRecords{statFileInfoFixture(19, 0, 9, 32)}},
		{"foreign inode", types.FSRecords{statFileInfoFixture(20, 0, 8, 32)}},
		{"zero length", types.FSRecords{statFileInfoFixture(19, 0, 0, 32)}},
		{"unknown size", types.FSRecords{statFileInfoFixture(19, 0, 8, 20)}},
		{"mixed sizes", types.FSRecords{statFileInfoFixture(19, 0, 4, 32), statFileInfoFixture(19, 16384, 4, 48)}},
	} {
		t.Run(control.name, func(t *testing.T) {
			records := append(types.FSRecords{statRangeInode(32768)}, control.ranges...)
			if _, _, err := projectInodeStatFileRanges(request, records, 1<<20, 32768); err == nil {
				t.Fatal("invalid logical descriptor coverage accepted")
			}
		})
	}
}

func TestStatRangesRefuseUnknownSubtypeAndNonPlainDstream(t *testing.T) {
	request := statRequest{"SystemOS", 19, 8, 0, 1}
	for _, kind := range []string{"unknown subtype", "compressed", "encrypted", "wrong size", "missing stream"} {
		t.Run(kind, func(t *testing.T) {
			inode, descriptor := statRangeInode(16384), statFileInfoFixture(19, 0, 4, 32)
			value := inode.Val.(types.JInodeVal)
			switch kind {
			case "unknown subtype":
				descriptor.Key = struct{ InfoAndLba uint64 }{2 << 56}
			case "compressed":
				value.BsdFlags = 0x20
			case "encrypted":
				value.Xfields[0].Field = types.JDstreamT{Size: 16384, DefaultCryptoID: 1}
			case "wrong size":
				value.Xfields[0].Field = types.JDstreamT{Size: 16383}
			case "missing stream":
				value.Xfields = nil
			}
			inode.Val = value
			if _, _, err := projectInodeStatFileRanges(request,
				types.FSRecords{inode, descriptor}, 1<<20, 16384); err == nil {
				t.Fatal("unsupported file-data representation accepted")
			}
		})
	}
}

func TestStatRangesKeepBothDescriptorAndOrdinaryMetadataLimits(t *testing.T) {
	request := statRequest{"SystemOS", 19, 8, 0, 1}
	records := types.FSRecords{statRangeInode(65537 * 4096)}
	for index := range 65536 {
		records = append(records, statFileInfoFixture(19, uint64(index*4096), 1, 32))
	}
	// With the exact bound the final descriptor may cover two blocks.
	records[len(records)-1] = statFileInfoFixture(19, 65535*4096, 2, 32)
	if _, _, err := projectInodeStatFileRanges(request, records, 1<<30, 65537*4096); err != nil {
		t.Fatal("exact descriptor budget refused", err)
	}
	records[len(records)-1] = statFileInfoFixture(19, 65535*4096, 1, 32)
	records = append(records, statFileInfoFixture(19, 65536*4096, 1, 32))
	if _, _, err := projectInodeStatFileRanges(request, records, 1<<30, 65537*4096); err == nil {
		t.Fatal("descriptor budget exceeded")
	}
	records = types.FSRecords{statRangeInode(16384), statFileInfoFixture(19, 0, 4, 32)}
	for range 256 {
		records = append(records, types.NodeEntry{
			Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_DSTREAM_ID)<<60 | 19}})
	}
	if _, _, err := projectInodeStatFileRanges(request, records, 1<<20, 16384); err == nil {
		t.Fatal("ordinary metadata budget increased")
	}
}

func TestStatRangeExtentsRequireCompleteLogicalAndBoundedPhysicalCoverage(t *testing.T) {
	good := []statDataExtent{{0, 65536, 16384}, {16384, 131072, 16384}}
	if err := checkStatDataExtents(good, 1<<20, 32767); err != nil {
		t.Fatal("valid independent Fext geometry refused", err)
	}
	for _, extents := range [][]statDataExtent{
		nil, {{0, 65536, 16384}}, {{4096, 65536, 32768}},
		{{0, 65536, 16384}, {20480, 131072, 12288}},
		{{0, 65536, 16384}, {12288, 131072, 20480}},
		{{0, 65536, 16384}, {16384, 73728, 16384}},
		{{0, 0, 32768}}, {{0, 1<<20 - 16384, 32768}},
		{{0, 65537, 32768}}, {{0, 65536, 32769}},
	} {
		if err := checkStatDataExtents(extents, 1<<20, 32767); err == nil {
			t.Fatal("invalid Fext geometry accepted")
		}
	}
	exact := make([]statDataExtent, 256)
	for index := range exact {
		exact[index] = statDataExtent{uint64(index * 4096), uint64((index + 2) * 4096), 4096}
	}
	if err := checkStatDataExtents(exact, 2<<20, 256*4096); err != nil {
		t.Fatal("exact extent budget refused", err)
	}
	exact = append(exact, statDataExtent{256 * 4096, 258 * 4096, 4096})
	if err := checkStatDataExtents(exact, 2<<20, 257*4096); err == nil {
		t.Fatal("extent budget exceeded")
	}
}

func TestStatFextAdapterChecksPrivateIdentityFlagsAndBlockArithmetic(t *testing.T) {
	var good types.FextNodeEntry
	good.Key.PrivateID, good.Key.LogicalAddr = 77, 0
	good.Val.LenAndFlags, good.Val.PhysBlockNum = 32768, 16
	if err := checkStatFextEntries(77, []types.FextNodeEntry{good}, 1<<20, 32767); err != nil {
		t.Fatal("valid pinned public Fext types refused", err)
	}
	for _, control := range []string{"foreign", "flags", "overflow"} {
		bad := good
		switch control {
		case "foreign":
			bad.Key.PrivateID++
		case "flags":
			bad.Val.LenAndFlags |= 1 << 56
		case "overflow":
			bad.Val.PhysBlockNum = 1 << 63
		}
		if err := checkStatFextEntries(77, []types.FextNodeEntry{bad}, 1<<20, 32767); err == nil {
			t.Fatal("invalid Fext public scalar accepted", control)
		}
	}
}
