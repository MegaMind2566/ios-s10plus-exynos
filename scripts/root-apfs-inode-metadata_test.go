// Original typed inode/xattr fixtures; no firmware data or filesystem writes.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"testing"

	"github.com/blacktop/go-apfs/types"
)

func inodeFixture(id uint64) types.NodeEntry {
	var value types.JInodeVal
	value.Owner, value.Group, value.Mode = 501, 501, 0100644
	value.NchildrenOrNlink = 2
	value.BsdFlags = 0x20
	return types.NodeEntry{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_INODE)<<60 | id}, Val: value}
}

func attrFixture(id uint64, name string, data []byte) types.NodeEntry {
	var value types.JXattrValT
	value.Flags, value.DataLen, value.Data = types.XATTR_DATA_EMBEDDED, uint16(len(data)), data
	return types.NodeEntry{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_XATTR)<<60 | id},
		Key: types.JXattrKeyT{Name: name, NameLen: uint16(len(name) + 1)}, Val: value}
}

func TestInodeProbeRetainsNumericMetadataAndOnlyHashesEmbeddedValues(t *testing.T) {
	data := []byte("original-inert-xattr-fixture")
	result, err := inodeMetadataFromRecords(19, types.FSRecords{inodeFixture(19), attrFixture(19, "test.original", data)})
	if err != nil {
		t.Fatal(err)
	}
	digest := sha256.Sum256(data)
	if result.UID != 501 || result.GID != 501 || result.Mode != 0100644 || result.BSDFlags != 0x20 ||
		result.LinkOrChildCount != 2 || len(result.Xattrs) != 1 ||
		result.Xattrs[0].SHA256 != hex.EncodeToString(digest[:]) || result.CopyFidelityVerified {
		t.Fatalf("unexpected bounded metadata: %+v", result)
	}
}

func TestInodeProbeRefusesMissingDuplicateWrongIDAndMalformedXattrs(t *testing.T) {
	wrong := inodeFixture(19)
	wrong.Val = "not-an-inode"
	badLength := attrFixture(19, "test.original", []byte("original"))
	value := badLength.Val.(types.JXattrValT)
	value.DataLen++
	badLength.Val = value
	for _, records := range []types.FSRecords{
		nil, {inodeFixture(19), inodeFixture(19)}, {inodeFixture(20)}, {wrong},
		{inodeFixture(19), badLength},
		{inodeFixture(19), attrFixture(19, "same", nil), attrFixture(19, "same", nil)},
	} {
		if _, err := inodeMetadataFromRecords(19, records); err == nil {
			t.Fatal("invalid inode/attribute records accepted")
		}
	}
}

func TestInodeProbeDoesNotPretendStreamAttributesWereRead(t *testing.T) {
	var value types.JXattrValT
	value.Flags, value.DataLen = types.XATTR_DATA_STREAM, 48
	value.Data = types.JXattrDstreamT{XattrObjID: 71, DStream: types.JDstreamT{Size: 1024}}
	records := types.FSRecords{inodeFixture(19), {
		Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_XATTR)<<60 | 19},
		Key: types.JXattrKeyT{Name: "test.stream", NameLen: 12}, Val: value}}
	result, err := inodeMetadataFromRecords(19, records)
	if err != nil {
		t.Fatal(err)
	}
	if result.AllXattrValuesHashed || result.CopyFidelityVerified || len(result.Xattrs) != 1 ||
		result.Xattrs[0].Storage != "stream-unread" || result.Xattrs[0].SHA256 != "" {
		t.Fatal("stream metadata became complete content/copy acceptance")
	}
}

func TestInodeProbeCLIRefusesMissingDuplicateAndTooManyIDs(t *testing.T) {
	for _, args := range [][]string{nil, {"missing"}, {"missing", "0"}, {"missing", "19", "19"},
		{"missing", "1", "2", "3", "4", "5", "6", "7", "8", "9"}} {
		if _, err := probeInodeMetadata(args); err == nil {
			t.Fatalf("invalid bounded probe arguments accepted: %q", args)
		}
	}
}
