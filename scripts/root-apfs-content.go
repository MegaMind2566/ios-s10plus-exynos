// Original bounded ordinary-data packer. It neither writes HFS nor applies metadata.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"io/fs"
)

type contentRequest struct {
	Component string
	Inode     uint64
	Size      int64
}

type contentFile struct {
	Reader io.ReaderAt
	Size   int64
	Mode   fs.FileMode
}

type contentRecord struct {
	Component string `json:"component"`
	Inode     uint64 `json:"inode"`
	Offset    int64  `json:"offset"`
	Size      int64  `json:"size_bytes"`
	SHA256    string `json:"sha256"`
}

type contentSummary struct {
	Files  int    `json:"files"`
	Bytes  int64  `json:"bytes"`
	SHA256 string `json:"sha256,omitempty"`
}

func packContents(requests []contentRequest, open func(string, uint64) (contentFile, error),
	output io.Writer, emit func(contentRecord) error, maxBytes int64) (contentSummary, error) {
	var summary contentSummary
	if len(requests) == 0 || len(requests) > 750000 || maxBytes <= 0 || maxBytes > 64<<30 {
		return summary, errors.New("content_pack_limits_refused")
	}
	type identity struct {
		component string
		inode     uint64
	}
	seen, expected := make(map[identity]bool), int64(0)
	for _, request := range requests {
		id := identity{request.Component, request.Inode}
		if (request.Component != "OS" && request.Component != "SystemOS" && request.Component != "AppOS") ||
			request.Inode == 0 || request.Inode >= 1<<60 || request.Size < 0 || request.Size > 16<<30 ||
			seen[id] || request.Size > maxBytes-expected {
			return summary, errors.New("content_pack_request_refused")
		}
		seen[id], expected = true, expected+request.Size
	}
	aggregate, buffer := sha256.New(), make([]byte, 1<<20)
	for _, request := range requests {
		file, err := open(request.Component, request.Inode)
		if err != nil || file.Reader == nil || file.Size != request.Size || !file.Mode.IsRegular() {
			return summary, errors.New("content_pack_source_refused")
		}
		var probe [1]byte
		if n, err := file.Reader.ReadAt(probe[:], request.Size); n != 0 || !errors.Is(err, io.EOF) {
			return summary, errors.New("content_pack_source_length_refused")
		}
		digest := sha256.New()
		for position := int64(0); position < request.Size; {
			want := min(int64(len(buffer)), request.Size-position)
			n, err := file.Reader.ReadAt(buffer[:want], position)
			if int64(n) != want || (err != nil && (!errors.Is(err, io.EOF) || position+want != request.Size)) {
				return summary, errors.New("content_pack_read_failed")
			}
			if count, err := output.Write(buffer[:n]); err != nil || count != n {
				return summary, errors.New("content_pack_write_failed")
			}
			digest.Write(buffer[:n])
			aggregate.Write(buffer[:n])
			position += want
		}
		record := contentRecord{request.Component, request.Inode, summary.Bytes, request.Size,
			hex.EncodeToString(digest.Sum(nil))}
		if err := emit(record); err != nil {
			return summary, errors.New("content_pack_index_failed")
		}
		summary.Files++
		summary.Bytes += request.Size
	}
	summary.SHA256 = hex.EncodeToString(aggregate.Sum(nil))
	return summary, nil
}
