// Original content-pack fixtures; no firmware, APFS mount, or HFS writer.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"io/fs"
	"testing"
)

func contentFixture(_ string, _ uint64) (contentFile, error) {
	return contentFile{bytes.NewReader([]byte("original")), 8, 0644}, nil
}

func TestContentPackHashesOffsetsAndComponentScopedIDs(t *testing.T) {
	var blob bytes.Buffer
	var index []contentRecord
	requests := []contentRequest{{"OS", 3, 8}, {"SystemOS", 3, 8}}
	summary, err := packContents(requests, contentFixture, &blob, func(r contentRecord) error {
		index = append(index, r)
		return nil
	}, 16)
	if err != nil || summary.Files != 2 || summary.Bytes != 16 || blob.String() != "originaloriginal" ||
		len(index) != 2 || index[0].Offset != 0 || index[1].Offset != 8 {
		t.Fatal("pack or index mismatch", err)
	}
	digest := sha256.Sum256([]byte("original"))
	if index[0].SHA256 != hex.EncodeToString(digest[:]) || index[1].SHA256 != index[0].SHA256 {
		t.Fatal("individual content hash mismatch")
	}
	digest = sha256.Sum256(blob.Bytes())
	if summary.SHA256 != hex.EncodeToString(digest[:]) {
		t.Fatal("aggregate hash mismatch")
	}
}

func TestContentPackPreflightRefusesDuplicatesAndBudgetsBeforeOpenOrWrite(t *testing.T) {
	for _, requests := range [][]contentRequest{
		{{"OS", 3, 8}, {"OS", 3, 8}},
		{{"OS", 3, 8}, {"SystemOS", 3, 8}},
		{{"unknown", 3, 8}}, {{"OS", 0, 8}}, {{"OS", 3, -1}},
		{{"OS", 3, 16<<30 + 1}},
	} {
		var blob bytes.Buffer
		called := false
		_, err := packContents(requests, func(string, uint64) (contentFile, error) {
			called = true
			return contentFixture("", 0)
		}, &blob, func(contentRecord) error { return nil }, 8)
		if err == nil || called || blob.Len() != 0 {
			t.Fatal("invalid request crossed preflight")
		}
	}
}

type contentReaderFunc func([]byte, int64) (int, error)

func (f contentReaderFunc) ReadAt(p []byte, off int64) (int, error) { return f(p, off) }

func TestContentPackRefusesShortOrFailedReadsAndUnboundedSource(t *testing.T) {
	for _, reader := range []io.ReaderAt{
		bytes.NewReader([]byte("short")),
		bytes.NewReader([]byte("extra-data")),
		contentReaderFunc(func(p []byte, off int64) (int, error) {
			if off == 8 {
				return 0, io.EOF
			}
			return 0, errors.New("original-inert-read-error")
		}),
	} {
		_, err := packContents([]contentRequest{{"OS", 3, 8}}, func(string, uint64) (contentFile, error) {
			return contentFile{reader, 8, 0644}, nil
		}, io.Discard, func(contentRecord) error { return nil }, 8)
		if err == nil {
			t.Fatal("invalid source accepted")
		}
	}
}

func TestContentPackRefusesChangedSizeOrNonRegularFile(t *testing.T) {
	for _, file := range []contentFile{
		{bytes.NewReader([]byte("original")), 9, 0644},
		{bytes.NewReader([]byte("original")), 8, fs.ModeDir | 0755},
		{nil, 8, 0644},
	} {
		_, err := packContents([]contentRequest{{"OS", 3, 8}}, func(string, uint64) (contentFile, error) {
			return file, nil
		}, io.Discard, func(contentRecord) error { return nil }, 8)
		if err == nil {
			t.Fatal("changed file metadata accepted")
		}
	}
}

type contentShortWriter struct{}

func (contentShortWriter) Write(p []byte) (int, error) { return len(p) - 1, nil }

func TestContentPackWriteAndIndexFailuresStayFailures(t *testing.T) {
	for _, indexFailure := range []bool{false, true} {
		var output io.Writer = contentShortWriter{}
		if indexFailure {
			output = io.Discard
		}
		_, err := packContents([]contentRequest{{"OS", 3, 8}}, contentFixture, output,
			func(contentRecord) error { return errors.New("original-inert-index-error") }, 8)
		if err == nil {
			t.Fatal("failed sink accepted")
		}
	}
}

func TestContentPackEmptyFileIsHashedWithoutPayloadReads(t *testing.T) {
	summary, err := packContents([]contentRequest{{"AppOS", 3, 0}}, func(string, uint64) (contentFile, error) {
		return contentFile{bytes.NewReader(nil), 0, 0644}, nil
	}, io.Discard, func(record contentRecord) error {
		digest := sha256.Sum256(nil)
		if record.Size != 0 || record.SHA256 != hex.EncodeToString(digest[:]) {
			t.Fatal("empty file hash mismatch")
		}
		return nil
	}, 1)
	if err != nil || summary.Files != 1 || summary.Bytes != 0 {
		t.Fatal("empty file failed", err)
	}
}
