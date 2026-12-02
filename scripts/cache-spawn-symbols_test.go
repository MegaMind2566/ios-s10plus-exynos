// Original export-trie and function-start fixtures.
package main

import (
	"bytes"
	"testing"
)

func spawnTrieFixture() []byte {
	data := []byte{0, 1}
	data = append(data, []byte("_fixture")...)
	data = append(data, 0, byte(len(data)+2))
	return append(data, 3, 0, 0x80, 0x10, 0) // regular export, image-relative 0x800
}

func TestSpawnExactExportLookupRejectsReexportsResolversAndInteriorNames(t *testing.T) {
	fixture := spawnTrieFixture()
	offset, err := spawnSymbol(fixture, "_fixture")
	if err != nil || offset != 0x800 {
		t.Fatal("exact regular export refused", err)
	}
	for _, symbol := range []string{"_fixtur", "_fixture_extra"} {
		if _, err := spawnSymbol(fixture, symbol); err == nil {
			t.Fatal("non-exact export lookup accepted")
		}
	}
	for _, flags := range []byte{1, 2, 8, 16, 0x40} {
		changed := append([]byte(nil), fixture...)
		changed[len(changed)-4] = flags
		if _, err := spawnSymbol(changed, "_fixture"); err == nil {
			t.Fatal("unsupported export flags accepted")
		}
	}
}

func TestSpawnTrieCyclesTruncationAmbiguityAndUlebOverflowRefuse(t *testing.T) {
	for _, fixture := range [][]byte{
		{0, 1, '_', 0, 0},                 // cycle
		{0, 1, '_', 0, 127},               // out-of-file child
		{0, 2, '_', 0, 0, '_', 'f', 0, 0}, // ambiguous matching prefixes
		bytes.Repeat([]byte{0xff}, 10),    // overflowing terminal length
		append([]byte{0, 1}, []byte("no-nul")...),
	} {
		if _, err := spawnSymbol(fixture, "_fixture"); err == nil {
			t.Fatal("invalid export trie accepted")
		}
	}
}

func TestSpawnFunctionBoundariesRequireExactStartsAndNoCodeScanFallback(t *testing.T) {
	image := &spawnMachImage{Base: 0x1000, CodeStart: 0x1800, CodeSize: 64}
	starts, err := spawnStarts([]byte{0x80, 0x10, 16, 16, 0, 0}, image)
	if err != nil || len(starts) != 3 {
		t.Fatal("bounded explicit function table refused", err)
	}
	length, err := spawnFunctionLength(starts, image, 0x1800)
	if err != nil || length != 16 {
		t.Fatal("function was not delimited by the next start")
	}
	if _, err := spawnFunctionLength(starts, image, 0x1804); err == nil {
		t.Fatal("export into the middle of a function accepted")
	}
	for _, data := range [][]byte{nil, {0}, {0x80}, {0x80, 0x10, 1, 0}, {0x80, 0x10, 0, 1}, bytes.Repeat([]byte{0xff}, 10)} {
		if _, err := spawnStarts(data, image); err == nil {
			t.Fatal("missing or malformed function metadata accepted")
		}
	}
	image.CodeSize = 8192
	if _, err := spawnFunctionLength([]uint64{0x1800}, image, 0x1800); err == nil {
		t.Fatal("over-budget function accepted")
	}
}
