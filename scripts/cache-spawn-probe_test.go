// End-to-end original split-cache fixture; no network, APFS or Apple code.
package main

import (
	"bytes"
	"encoding/binary"
	"testing"
)

func TestSpawnProbeExtractsOnlyTheExactBoundedFunctionAndNoRawBody(t *testing.T) {
	original := spawnTargets
	spawnTargets = []string{"_fixture"}
	t.Cleanup(func() { spawnTargets = original })
	view, text, offsets := spawnMachOFixture()
	linkedit := make([]byte, 4096)
	view.Members[1].Reader = bytes.NewReader(linkedit)
	copy(linkedit[32:48], []byte{0x80, 0x10, 16, 0})
	trie := spawnTrieFixture()
	copy(linkedit[128:], trie)
	binary.LittleEndian.PutUint32(text[offsets[3]+16+8:], 128)
	binary.LittleEndian.PutUint32(text[offsets[3]+16+12:], uint32(len(trie)))
	for index, word := range []uint32{0xf9400008, 0xb900b501, 0x52802001, 0xd65f03c0} {
		binary.LittleEndian.PutUint32(text[0x800+index*4:], word)
	}
	main := make([]byte, 4096)
	binary.LittleEndian.PutUint32(main[448:], 512)
	binary.LittleEndian.PutUint32(main[452:], 1)
	binary.LittleEndian.PutUint64(main[512:], 0x1000)
	binary.LittleEndian.PutUint32(main[536:], 1024)
	copy(main[1024:], spawnImagePath)
	observed := map[string]any{}
	report, err := probeSpawn(view, bytes.NewReader(main), int64(len(main)), observed)
	if err != nil || report["function_bytes_read"] != uint64(16) {
		t.Fatal("original bounded end-to-end probe failed", err)
	}
	functions := report["functions"].([]map[string]any)
	if len(functions) != 1 || functions[0]["symbol"] != "_fixture" || len(functions[0]) != 7 {
		t.Fatal("unexpected function metadata or raw body field")
	}
}
