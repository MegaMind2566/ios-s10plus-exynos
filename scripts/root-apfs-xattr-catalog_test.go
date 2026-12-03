// Original attribute-descriptor fixtures; no firmware data or host attributes.
package main

import (
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"testing"

	"github.com/blacktop/go-apfs/types"
)

func catalogAttrFixture(id uint64, name string, data []byte) types.NodeEntry {
	var value types.JXattrValT
	value.Flags, value.DataLen, value.Data = 2, uint16(len(data)), data
	return types.NodeEntry{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_XATTR)<<60 | id},
		Key: types.JXattrKeyT{Name: name, NameLen: uint16(len(name) + 1)}, Val: value}
}

func catalogCompressionFixture(size uint64) []byte {
	data := make([]byte, 17)
	binary.LittleEndian.PutUint32(data, 0x636d7066)
	binary.LittleEndian.PutUint32(data[4:], 12)
	binary.LittleEndian.PutUint64(data[8:], size)
	data[16] = 0xff
	return data
}

func TestCatalogRetainsNamesEmbeddedHashesAndRawStreamDescriptors(t *testing.T) {
	request := catalogRequest{Stat: statRequest{"OS", 19, 8, 0, 1},
		Attributes: 2, Streams: 1, Compression: 1, ResourceForks: 1, FileBytes: 1234}
	resource := catalogAttrFixture(19, types.XATTR_RESOURCEFORK_EA_NAME, nil)
	var stream types.JXattrDstreamT
	stream.XattrObjID, stream.DStream.Size, stream.DStream.DefaultCryptoID = 77, 4097, 9
	value := resource.Val.(types.JXattrValT)
	value.Flags, value.DataLen, value.Data = 1, 48, stream
	resource.Val = value
	records := types.FSRecords{statInodeFixture(19, false, 1), resource,
		catalogAttrFixture(19, types.XATTR_DECMPFS_EA_NAME, catalogCompressionFixture(1234))}
	result, err := projectXattrCatalog(request, records)
	if err != nil || len(result.Attributes) != 2 {
		t.Fatal("catalog lost an attribute", err)
	}
	digest := sha256.Sum256(catalogCompressionFixture(1234))
	for _, attribute := range result.Attributes {
		switch attribute.Name {
		case types.XATTR_DECMPFS_EA_NAME:
			if attribute.SHA256 != hex.EncodeToString(digest[:]) || attribute.Compression == nil ||
				attribute.Compression.Type != 12 || attribute.Compression.Uncompressed != 1234 {
				t.Fatal("compression scalars or embedded digest changed")
			}
		case types.XATTR_RESOURCEFORK_EA_NAME:
			if attribute.StreamID != 77 || attribute.StreamCrypto != 9 || attribute.Bytes != 4097 ||
				attribute.Storage != "stream-unread" || attribute.SHA256 != "" {
				t.Fatal("stream descriptor was dropped or falsely hashed")
			}
		default:
			t.Fatal("unexpected fixture attribute")
		}
	}
	data, err := json.Marshal(result)
	if err != nil || len(data) > 65536 {
		t.Fatal("catalog row encoding refused", err)
	}
}

func TestCatalogUnknownNamesRemainVisibleAndSourceCountsStayExact(t *testing.T) {
	request := catalogRequest{Stat: statRequest{"OS", 19, 8, 0, 1}, Attributes: 1, FileBytes: 1234}
	records := types.FSRecords{statInodeFixture(19, false, 1),
		catalogAttrFixture(19, "original.fixture", []byte("opaque"))}
	result, err := projectXattrCatalog(request, records)
	if err != nil || result.Attributes[0].Name != "original.fixture" {
		t.Fatal("unknown valid name was discarded", err)
	}
	request.Attributes = 2
	if _, err := projectXattrCatalog(request, records); err == nil {
		t.Fatal("numeric-sidecar attribute count mismatch accepted")
	}
	request.Attributes = 1
	records = append(records, statChildFixture(19))
	if _, err := projectXattrCatalog(request, records); err == nil {
		t.Fatal("original namespace guard was bypassed")
	}
}

func TestCatalogSymlinkHashMatchesOnlySingleTrailingNulRule(t *testing.T) {
	request := catalogRequest{Stat: statRequest{"OS", 19, 10, 0, 1}, Attributes: 1}
	inode := statInodeFixture(19, false, 1)
	value := inode.Val.(types.JInodeVal)
	value.Mode = 0120777
	inode.Val = value
	for _, raw := range []string{"../original", "../original\x00"} {
		result, err := projectXattrCatalog(request, types.FSRecords{inode,
			catalogAttrFixture(19, types.XATTR_SYMLINK_EA_NAME, []byte(raw))})
		digest := sha256.Sum256([]byte("../original"))
		if err != nil || result.Attributes[0].LinkSHA256 != hex.EncodeToString(digest[:]) ||
			result.Attributes[0].LinkBytes != 11 {
			t.Fatal("symlink reference differs from pinned reader", err)
		}
	}
	for _, raw := range []string{"", "a\x00\x00", "a\x00b", string([]byte{0xff})} {
		if _, err := projectXattrCatalog(request, types.FSRecords{inode,
			catalogAttrFixture(19, types.XATTR_SYMLINK_EA_NAME, []byte(raw))}); err == nil {
			t.Fatal("malformed symlink target accepted")
		}
	}
}

func TestCatalogMalformedCompressionAndNewIntegrityRecordsRefuse(t *testing.T) {
	request := catalogRequest{Stat: statRequest{"OS", 19, 8, 0, 1},
		Attributes: 1, Compression: 1, FileBytes: 1234}
	for _, data := range [][]byte{make([]byte, 16), []byte("short"), catalogCompressionFixture(1235)} {
		if _, err := projectXattrCatalog(request, types.FSRecords{statInodeFixture(19, false, 1),
			catalogAttrFixture(19, types.XATTR_DECMPFS_EA_NAME, data)}); err == nil {
			t.Fatal("malformed or contradictory compression header accepted")
		}
	}
	request.Compression = 0
	records := types.FSRecords{statInodeFixture(19, false, 1),
		catalogAttrFixture(19, "original.fixture", []byte("opaque")),
		{Hdr: types.JKeyT{ObjIDAndType: uint64(types.APFS_TYPE_FILE_INFO)<<60 | 19}}}
	if _, err := projectXattrCatalog(request, records); err == nil {
		t.Fatal("unrequested integrity records silently discarded")
	}
}
