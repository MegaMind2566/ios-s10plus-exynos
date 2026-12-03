// Original extent/data fixtures, never Apple data or device operations.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"io"
	"testing"
)

func TestBoundedStreamCopiesExactLogicalBytesNotAllocationPadding(t *testing.T) {
	image := make([]byte, 16384)
	copy(image[4096:], []byte("first"))
	copy(image[8192:], []byte("second-padding"))
	extents := []streamExtent{{5, 8192, 4096}, {0, 4096, 5}}
	var output bytes.Buffer
	digest, err := copyBoundedStream(bytes.NewReader(image), &output, int64(len(image)), 11, extents)
	expected := []byte("firstsecond")
	sum := sha256.Sum256(expected)
	if err != nil || !bytes.Equal(output.Bytes(), expected) || digest != hex.EncodeToString(sum[:]) {
		t.Fatal("logical stream readback mismatch", err)
	}
}

func TestBoundedStreamRejectsGapsOverlapsZeroPhysicalAndOutsideImageBeforeOutput(t *testing.T) {
	for _, extents := range [][]streamExtent{
		{{1, 4096, 10}}, {{0, 4096, 5}, {4, 8192, 5}}, {{0, 0, 10}},
		{{0, 16380, 10}}, {{0, 4096, 0}}, {{0, 4096, 5}},
	} {
		var output bytes.Buffer
		if _, err := copyBoundedStream(bytes.NewReader(make([]byte, 16384)), &output, 16384, 10, extents); err == nil {
			t.Fatal("invalid source geometry accepted")
		}
		if output.Len() != 0 {
			t.Fatal("invalid geometry produced output before validation")
		}
	}
}

func TestBoundedStreamKeepsSizeExtentAndShortReadLimits(t *testing.T) {
	var output bytes.Buffer
	for _, size := range []int64{0, (1 << 20) + 1} {
		if _, err := copyBoundedStream(bytes.NewReader(nil), &output, 16384, size, []streamExtent{{0, 4096, 4096}}); err == nil {
			t.Fatal("size bound bypassed")
		}
	}
	if _, err := copyBoundedStream(bytes.NewReader(nil), io.Discard, 16384, 10,
		[]streamExtent{{0, 4096, 4096}}); err == nil {
		t.Fatal("short physical read accepted")
	}
	tooMany := make([]streamExtent, 257)
	if _, err := copyBoundedStream(bytes.NewReader(nil), &output, 16384, 10, tooMany); err == nil {
		t.Fatal("extent bound bypassed")
	}
}
