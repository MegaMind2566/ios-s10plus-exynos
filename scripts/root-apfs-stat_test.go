// Original complete-inode-stat projection fixtures; no firmware or host metadata changes.
package main

import (
	"bytes"
	"encoding/json"
	"testing"

	"github.com/blacktop/go-apfs/types"
)

func statInodeFixture(id uint64, directory bool, children int32) types.NodeEntry {
	var value types.JInodeVal
	value.Owner, value.Group, value.Mode = 501, 20, 0104755
	if directory {
		value.Mode = 0040755
	}
	value.ParentID, value.PrivateID = 2, 77
	value.NchildrenOrNlink = children
	value.CreateTime, value.ModTime = 1<<60+123, 1<<60+124
	value.ChangeTime, value.AccessTime = 1<<60+125, 1<<60+126
	value.BsdFlags, value.InternalFlags, value.DefaultProtectionClass = 0x20, 0x40000, 3
	value.UncompressedSize, value.WriteGenerationCounter = 1234, 8
	return types.NodeEntry{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_INODE)<<60 | id}, Val: value}
}

func statChildFixture(id uint64) types.NodeEntry {
	return types.NodeEntry{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_DIR_REC)<<60 | id}}
}

func TestStatRetainsExactOwnersModesFlagsAndNanosecondIntegers(t *testing.T) {
	result, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 1}, types.FSRecords{statInodeFixture(19, false, 1)})
	if err != nil {
		t.Fatal(err)
	}
	if result.Metadata.UID != 501 || result.Metadata.GID != 20 || result.Metadata.Mode != 0104755 ||
		result.Metadata.BSDFlags != 0x20 || result.Times[0] != 1<<60+123 ||
		result.Parent != 2 || result.Private != 77 || result.Uncompressed != 1234 {
		t.Fatal("numeric source metadata changed")
	}
	data, err := json.Marshal(result.values("OS"))
	if err != nil || len(result.values("OS")) != len(statColumns) {
		t.Fatal("schema/row mismatch")
	}
	decoder := json.NewDecoder(bytes.NewReader(data))
	decoder.UseNumber()
	var row []any
	if decoder.Decode(&row) != nil || row[11].(json.Number).String() != "1152921504606847099" {
		t.Fatal("large timestamp lost precision")
	}
}

func TestStatDirectoryRecordsAreBoundByExactInventoriedChildren(t *testing.T) {
	records := types.FSRecords{statInodeFixture(19, true, 300)}
	for range 300 {
		records = append(records, statChildFixture(19))
	}
	if _, err := projectInodeStat(statRequest{"OS", 19, 4, 300, 1}, records); err != nil {
		t.Fatal("known child records consumed non-child metadata budget", err)
	}
	for _, expected := range []uint32{299, 301} {
		if _, err := projectInodeStat(statRequest{"OS", 19, 4, expected, 1}, records); err == nil {
			t.Fatal("contradictory physical child count accepted")
		}
	}
	if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 1}, records); err == nil {
		t.Fatal("directory records accepted on a file")
	}
}

func TestStatNonNamespaceRecordBudgetRemains256(t *testing.T) {
	records := types.FSRecords{statInodeFixture(19, false, 1)}
	for range 255 {
		records = append(records, types.NodeEntry{
			Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_FILE_EXTENT)<<60 | 19}})
	}
	if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 1}, records); err != nil {
		t.Fatal("exact metadata record boundary refused", err)
	}
	records = append(records, records[1])
	if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 1}, records); err == nil {
		t.Fatal("next non-child metadata record accepted")
	}
}

func TestStatFinderAndDstreamValuesStayExplicitAndBounded(t *testing.T) {
	record := statInodeFixture(19, false, 1)
	inode := record.Val.(types.JInodeVal)
	var finder, stream types.Xfield
	finder.XType, finder.XSize, finder.XFlags, finder.Field = types.INO_EXT_TYPE_FINDER_INFO, 32, 2, bytes.Repeat([]byte{7}, 32)
	stream.XType, stream.XSize = types.INO_EXT_TYPE_DSTREAM, 40
	stream.Field = types.JDstreamT{Size: 123, AllocedSize: 4096, DefaultCryptoID: 9}
	inode.Xfields = []types.Xfield{finder, stream}
	record.Val = inode
	result, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 1}, types.FSRecords{record})
	if err != nil || len(result.FinderHex) != 64 || result.FinderFlags != 2 ||
		result.Dstream.Size != 123 || result.Dstream.DefaultCryptoID != 9 {
		t.Fatal("FinderInfo or crypto descriptor hidden", err)
	}
	finder.Field = []byte{7}
	inode.Xfields = []types.Xfield{finder}
	record.Val = inode
	if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 1}, types.FSRecords{record}); err == nil {
		t.Fatal("short FinderInfo accepted")
	}
}

func TestStatWrongIdentityKindOrDuplicateXfieldRefuses(t *testing.T) {
	record := statInodeFixture(19, false, 1)
	if _, err := projectInodeStat(statRequest{"OS", 20, 8, 0, 1}, types.FSRecords{record}); err == nil {
		t.Fatal("wrong inode identity accepted")
	}
	if _, err := projectInodeStat(statRequest{"OS", 19, 4, 0, 1}, types.FSRecords{record}); err == nil {
		t.Fatal("wrong inode kind accepted")
	}
	if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 1},
		types.FSRecords{statInodeFixture(19, true, 1)}); err == nil {
		t.Fatal("directory accepted as an ordinary file")
	}
	inode := record.Val.(types.JInodeVal)
	var field types.Xfield
	field.XType, field.XSize, field.Field = types.INO_EXT_TYPE_DOCUMENT_ID, 4, uint32(7)
	inode.Xfields = []types.Xfield{field, field}
	record.Val = inode
	if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 1}, types.FSRecords{record}); err == nil {
		t.Fatal("duplicate extended field accepted")
	}
}

func TestStatHardlinkReferencesMatchExactKnownSourcePathCount(t *testing.T) {
	records := types.FSRecords{statInodeFixture(19, false, 6131)}
	for range 6131 {
		records = append(records, types.NodeEntry{
			Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_SIBLING_LINK)<<60 | 19}})
	}
	if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 6131}, records); err != nil {
		t.Fatal("measured namespace references consumed metadata budget", err)
	}
	for _, expected := range []uint32{0, 6130, 6132} {
		if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, expected}, records); err == nil {
			t.Fatal("contradictory physical hardlink count accepted")
		}
	}
}

func TestStatNamespaceRecordIdentityCannotHideBehindMatchingCounts(t *testing.T) {
	records := types.FSRecords{statInodeFixture(19, true, 1), statChildFixture(20)}
	if _, err := projectInodeStat(statRequest{"OS", 19, 4, 1, 1}, records); err == nil {
		t.Fatal("foreign directory record accepted behind matching child counters")
	}
	records = types.FSRecords{statInodeFixture(19, false, 1), {
		Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_SIBLING_LINK)<<60 | 20}}}
	if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 1}, records); err == nil {
		t.Fatal("foreign hardlink reference accepted behind matching link counters")
	}
}

func TestStatMissingNamespaceRecordCannotHideBehindInodeCounter(t *testing.T) {
	records := types.FSRecords{statInodeFixture(19, true, 2), statChildFixture(19)}
	if _, err := projectInodeStat(statRequest{"OS", 19, 4, 2, 1}, records); err == nil {
		t.Fatal("missing raw child accepted behind matching declared inode counter")
	}
	records = types.FSRecords{statInodeFixture(19, false, 2), {
		Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_SIBLING_LINK)<<60 | 19}}}
	if _, err := projectInodeStat(statRequest{"OS", 19, 8, 0, 2}, records); err == nil {
		t.Fatal("missing raw hardlink reference accepted behind matching inode counter")
	}
}
