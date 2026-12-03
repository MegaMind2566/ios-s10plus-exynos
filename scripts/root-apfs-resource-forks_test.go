// Owner-approved full-fork controls; old one-MiB copier/tests remain unchanged.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"io"
	"testing"
)

type forkZeroSource struct {
	bytes, largest int64
}

func (s *forkZeroSource) ReadAt(data []byte, offset int64) (int, error) {
	clear(data)
	s.bytes += int64(len(data))
	s.largest = max(s.largest, int64(len(data)))
	return len(data), nil
}

func TestResourceForkExactNewSizeStreamsBoundedlyAndOldSizeRefusalRemains(t *testing.T) {
	source := &forkZeroSource{}
	extents := []streamExtent{{0, 4096, 512 << 20}}
	if _, err := copyBoundedStream(source, io.Discard, 768<<20, 512<<20, extents); err == nil || source.bytes != 0 {
		t.Fatal("original one-MiB refusal changed")
	}
	digest, err := copyResourceForkStream(source, io.Discard, 768<<20, 512<<20, extents)
	if err != nil || len(digest) != 64 || source.bytes != 512<<20 || source.largest > 1<<20 {
		t.Fatal("exact approved fork size or bounded reads failed", err)
	}
	source = &forkZeroSource{}
	if _, err := copyResourceForkStream(source, io.Discard, 768<<20, (512<<20)+1,
		[]streamExtent{{0, 4096, (512 << 20) + 1}}); err == nil || source.bytes != 0 {
		t.Fatal("next byte above approved fork size accepted")
	}
}

func TestResourceForkCopyRetainsExactBytesAndRejectsBadGeometryAndShortReads(t *testing.T) {
	image := make([]byte, 16384)
	copy(image[4096:], []byte("original"))
	var output bytes.Buffer
	digest, err := copyResourceForkStream(bytes.NewReader(image), &output, 16384, 8,
		[]streamExtent{{0, 4096, 4096}})
	want := sha256.Sum256([]byte("original"))
	if err != nil || output.String() != "original" || digest != hex.EncodeToString(want[:]) {
		t.Fatal("raw fork bytes/hash changed", err)
	}
	for _, extents := range [][]streamExtent{
		nil, {{1, 4096, 8}}, {{0, 0, 8}}, {{0, 16380, 8}},
		{{0, 4096, 4}, {3, 8192, 4}}, {{0, 4096, 4}, {4, 4098, 4}},
		{{0, 4096, 0}}, {{0, 4096, 4}}, make([]streamExtent, 257),
	} {
		var rejected bytes.Buffer
		if _, err := copyResourceForkStream(bytes.NewReader(image), &rejected, 16384, 8, extents); err == nil {
			t.Fatal("invalid full-fork mapping accepted")
		}
		if rejected.Len() != 0 {
			t.Fatal("bad geometry wrote bytes before validation")
		}
	}
	if _, err := copyResourceForkStream(bytes.NewReader(nil), io.Discard, 16384, 8,
		[]streamExtent{{0, 4096, 4096}}); err == nil {
		t.Fatal("short fork read accepted")
	}
}

func TestResourceForkRequestsKeepExactAggregateIdentityNameAndCryptoBudgets(t *testing.T) {
	requests := make([]resourceForkRequest, 17)
	for index := range requests {
		requests[index] = resourceForkRequest{"OS", uint64(index + 1), "com.apple.ResourceFork", 77, 512 << 20, 0}
	}
	if total, err := validateResourceForkRequests(requests[:16]); err != nil || total != 8<<30 {
		t.Fatal("exact approved aggregate refused", err)
	}
	if _, err := validateResourceForkRequests(requests); err == nil {
		t.Fatal("next fork above aggregate budget accepted")
	}
	for _, request := range []resourceForkRequest{
		{"OS", 1, "com.apple.decmpfs", 77, 8, 0},
		{"OS", 1, "com.apple.ResourceFork", 77, (512 << 20) + 1, 0},
		{"OS", 1, "com.apple.ResourceFork", 77, 8, 1},
		{"foreign", 1, "com.apple.ResourceFork", 77, 8, 0},
		{"OS", 0, "com.apple.ResourceFork", 77, 8, 0},
	} {
		if _, err := validateResourceForkRequests([]resourceForkRequest{request}); err == nil {
			t.Fatal("invalid raw fork request accepted")
		}
	}
	if _, err := validateResourceForkRequests([]resourceForkRequest{requests[0], requests[0]}); err == nil {
		t.Fatal("duplicate source inode accepted")
	}
}
