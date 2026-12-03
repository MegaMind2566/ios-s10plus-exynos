// Attribute names/scalars/digests only; never export or apply attribute values.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"errors"
	"unicode/utf8"

	"github.com/blacktop/go-apfs/types"
)

type catalogRequest struct {
	Stat          statRequest `json:"stat"`
	Attributes    uint32      `json:"xattrs"`
	Streams       uint32      `json:"stream_xattrs"`
	Compression   uint32      `json:"compression_xattrs"`
	ResourceForks uint32      `json:"resource_forks"`
	FileBytes     uint64      `json:"file_bytes"`
}

type catalogCompression struct {
	Type         uint32 `json:"type"`
	Uncompressed uint64 `json:"uncompressed_bytes"`
}

type catalogAttribute struct {
	inodeXattr
	StreamID        uint64              `json:"stream_id,omitempty"`
	StreamAllocated uint64              `json:"stream_allocated_bytes,omitempty"`
	StreamCrypto    uint64              `json:"stream_crypto_id,omitempty"`
	StreamWritten   uint64              `json:"stream_total_written,omitempty"`
	StreamRead      uint64              `json:"stream_total_read,omitempty"`
	Compression     *catalogCompression `json:"embedded_compression_header,omitempty"`
	LinkBytes       uint32              `json:"symlink_target_bytes,omitempty"`
	LinkSHA256      string              `json:"symlink_target_sha256,omitempty"`
}

type catalogRecord struct {
	Component  string             `json:"component"`
	Inode      uint64             `json:"inode"`
	Attributes []catalogAttribute `json:"attributes"`
}

func projectXattrCatalog(request catalogRequest, records types.FSRecords) (catalogRecord, error) {
	result := catalogRecord{Component: request.Stat.Component, Inode: request.Stat.Inode}
	if request.Attributes == 0 || request.Attributes > 64 || request.Streams > request.Attributes ||
		request.Compression > 1 || request.ResourceForks > 1 || request.FileBytes > 16<<30 ||
		(request.Stat.Kind != 8 && request.FileBytes != 0) {
		return result, errors.New("catalog_request_counts_refused")
	}
	// No ignored record class or changed namespace/metadata budget here.
	stat, err := projectInodeStat(request.Stat, records)
	if err != nil {
		return result, err
	}
	if stat.RecordTypes&(1<<13) != 0 || len(stat.Metadata.Xattrs) != int(request.Attributes) {
		return result, errors.New("catalog_attribute_count_or_integrity_record_refused")
	}
	values := make(map[string]types.JXattrValT)
	for _, record := range records {
		if record.Hdr.GetType() == types.APFS_TYPE_XATTR {
			// Both assertions, exact lengths and unique names were checked above.
			values[record.Key.(types.JXattrKeyT).Name] = record.Val.(types.JXattrValT)
		}
	}
	var streams, compression, forks uint32
	for _, original := range stat.Metadata.Xattrs {
		attribute := catalogAttribute{inodeXattr: original}
		value := values[original.Name]
		if original.Storage == "stream-unread" {
			stream := value.Data.(types.JXattrDstreamT)
			attribute.StreamID, attribute.StreamAllocated = stream.XattrObjID, stream.DStream.AllocedSize
			attribute.StreamCrypto = stream.DStream.DefaultCryptoID
			attribute.StreamWritten, attribute.StreamRead = stream.DStream.TotalBytesWritten, stream.DStream.TotalBytesRead
			streams++
		}
		if original.Name == types.XATTR_DECMPFS_EA_NAME {
			compression++
			if original.Storage == "embedded-hashed" {
				data := value.Data.([]byte)
				if len(data) < 16 || binary.LittleEndian.Uint32(data) != 0x636d7066 ||
					binary.LittleEndian.Uint64(data[8:]) != request.FileBytes || request.Stat.Kind != 8 {
					return result, errors.New("catalog_embedded_compression_header_refused")
				}
				attribute.Compression = &catalogCompression{
					binary.LittleEndian.Uint32(data[4:]), binary.LittleEndian.Uint64(data[8:])}
			}
		}
		if original.Name == types.XATTR_RESOURCEFORK_EA_NAME {
			forks++
		}
		if original.Name == types.XATTR_SYMLINK_EA_NAME && original.Storage == "embedded-hashed" {
			target := bytes.TrimSuffix(value.Data.([]byte), []byte{0})
			if request.Stat.Kind != 10 || len(target) == 0 || len(target) > 4096 ||
				bytes.IndexByte(target, 0) != -1 || !utf8.Valid(target) {
				return result, errors.New("catalog_embedded_symlink_refused")
			}
			digest := sha256.Sum256(target)
			attribute.LinkBytes, attribute.LinkSHA256 = uint32(len(target)), hex.EncodeToString(digest[:])
		}
		result.Attributes = append(result.Attributes, attribute)
	}
	if streams != request.Streams || compression != request.Compression || forks != request.ResourceForks {
		return result, errors.New("catalog_storage_or_named_count_mismatch")
	}
	return result, nil
}
