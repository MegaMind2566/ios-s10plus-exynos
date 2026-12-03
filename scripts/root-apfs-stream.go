// Original bounded raw attribute stream copier; never interprets or executes data.
package main

import (
	"cmp"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"slices"
)

type streamExtent struct {
	Logical, Physical, Length int64
}

func copyBoundedStream(source io.ReaderAt, output io.Writer, imageBytes, size int64, extents []streamExtent) (string, error) {
	if imageBytes <= 0 || imageBytes > 64<<30 || size <= 0 || size > 1<<20 || len(extents) == 0 || len(extents) > 256 {
		return "", errors.New("attribute_stream_budget_refused")
	}
	extents = append([]streamExtent(nil), extents...)
	slices.SortFunc(extents, func(a, b streamExtent) int { return cmp.Compare(a.Logical, b.Logical) })
	var end int64
	for index, extent := range extents {
		if extent.Logical != end || extent.Physical <= 0 || extent.Physical >= imageBytes ||
			extent.Length <= 0 || extent.Length > imageBytes-extent.Physical ||
			extent.Length > imageBytes-end || (index < len(extents)-1 && extent.Logical+extent.Length >= size) {
			return "", errors.New("attribute_stream_geometry_refused")
		}
		for _, previous := range extents[:index] {
			if extent.Physical < previous.Physical+previous.Length && previous.Physical < extent.Physical+extent.Length {
				return "", errors.New("attribute_stream_physical_overlap")
			}
		}
		end += extent.Length
	}
	if end < size {
		return "", errors.New("attribute_stream_incomplete_mapping")
	}
	digest := sha256.New()
	remaining := size
	for _, extent := range extents {
		length := min(remaining, extent.Length)
		if _, err := io.CopyN(io.MultiWriter(output, digest), io.NewSectionReader(source, extent.Physical, length), length); err != nil {
			return "", errors.New("attribute_stream_copy_failed")
		}
		remaining -= length
	}
	if remaining != 0 {
		return "", errors.New("attribute_stream_copy_length_mismatch")
	}
	return hex.EncodeToString(digest.Sum(nil)), nil
}
