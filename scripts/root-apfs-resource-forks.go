// Explicit owner-approved 512-MiB/8-GiB raw-fork profile; old copier unchanged.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"slices"
)

type resourceForkRequest struct {
	Component string `json:"component"`
	Inode     uint64 `json:"inode"`
	Name      string `json:"name"`
	StreamID  uint64 `json:"stream_id"`
	Bytes     uint64 `json:"bytes"`
	CryptoID  uint64 `json:"crypto_id"`
}

func validateResourceForkRequests(requests []resourceForkRequest) (uint64, error) {
	if len(requests) == 0 || len(requests) > 750000 {
		return 0, errors.New("resource_fork_request_budget_refused")
	}
	type identity struct {
		component string
		inode     uint64
	}
	seen, total := map[identity]bool{}, uint64(0)
	for _, request := range requests {
		key := identity{request.Component, request.Inode}
		if (request.Component != "OS" && request.Component != "SystemOS" && request.Component != "AppOS") ||
			request.Inode == 0 || request.Inode >= 1<<60 || request.Name != "com.apple.ResourceFork" ||
			request.StreamID == 0 || request.StreamID >= 1<<60 || request.Bytes == 0 || request.Bytes > 512<<20 ||
			request.CryptoID != 0 || seen[key] || request.Bytes > (8<<30)-total {
			return 0, errors.New("resource_fork_request_refused")
		}
		seen[key], total = true, total+request.Bytes
	}
	return total, nil
}

func copyResourceForkStream(source io.ReaderAt, output io.Writer, imageBytes, size int64,
	extents []streamExtent) (string, error) {
	if imageBytes <= 0 || imageBytes > 64<<30 || size <= 0 || size > 512<<20 ||
		len(extents) == 0 || len(extents) > 256 {
		return "", errors.New("resource_fork_stream_budget_refused")
	}
	extents = slices.Clone(extents)
	slices.SortFunc(extents, func(a, b streamExtent) int {
		if a.Logical < b.Logical {
			return -1
		}
		if a.Logical > b.Logical {
			return 1
		}
		return 0
	})
	var end int64
	for index, extent := range extents {
		if extent.Logical != end || extent.Physical <= 0 || extent.Physical >= imageBytes ||
			extent.Length <= 0 || extent.Length > imageBytes-extent.Physical ||
			extent.Length > imageBytes-end || (index < len(extents)-1 && extent.Logical+extent.Length >= size) {
			return "", errors.New("resource_fork_stream_geometry_refused")
		}
		for _, previous := range extents[:index] {
			if extent.Physical < previous.Physical+previous.Length && previous.Physical < extent.Physical+extent.Length {
				return "", errors.New("resource_fork_stream_physical_overlap")
			}
		}
		end += extent.Length
	}
	if end < size {
		return "", errors.New("resource_fork_stream_incomplete_mapping")
	}
	digest, buffer, remaining := sha256.New(), make([]byte, 1<<20), size
	for _, extent := range extents {
		length := min(remaining, extent.Length)
		input := io.NewSectionReader(source, extent.Physical, length)
		for left := length; left > 0; {
			want := min(left, int64(len(buffer)))
			if _, err := io.ReadFull(input, buffer[:want]); err != nil {
				return "", errors.New("resource_fork_stream_read_failed")
			}
			if count, err := io.MultiWriter(output, digest).Write(buffer[:want]); err != nil || int64(count) != want {
				return "", errors.New("resource_fork_stream_write_failed")
			}
			left -= want
		}
		remaining -= length
	}
	if remaining != 0 {
		return "", errors.New("resource_fork_stream_length_mismatch")
	}
	return hex.EncodeToString(digest.Sum(nil)), nil
}
