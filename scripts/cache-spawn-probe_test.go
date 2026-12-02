// End-to-end original split-cache fixture; no network, APFS or Apple code.
package main

import (
	"bytes"
	"encoding/binary"
	"testing"
)

func TestSpawnProbeExtractsOnlyTheExactBoundedFunctionAndNoRawBody(t *testing.T) {
	original := spawnTargets
	symbol := "_posix_spawnattr_set_fixture"
	spawnTargets = []string{symbol}
	t.Cleanup(func() { spawnTargets = original })
	view, text, offsets := spawnMachOFixture()
	linkedit := make([]byte, 4096)
	view.Members[1].Reader = bytes.NewReader(linkedit)
	copy(linkedit[32:48], []byte{0x80, 0x10, 32, 0})
	trie := spawnNamedTrie(symbol)
	copy(linkedit[128:], trie)
	binary.LittleEndian.PutUint32(text[offsets[3]+16+8:], 128)
	binary.LittleEndian.PutUint32(text[offsets[3]+16+12:], uint32(len(trie)))
	copy(text[0x800:], spawnLeafFixture())
	main := make([]byte, 4096)
	binary.LittleEndian.PutUint32(main[448:], 512)
	binary.LittleEndian.PutUint32(main[452:], 1)
	binary.LittleEndian.PutUint64(main[512:], 0x1000)
	binary.LittleEndian.PutUint32(main[536:], 1024)
	copy(main[1024:], spawnImagePath)
	observed := map[string]any{}
	report, err := probeSpawn(view, bytes.NewReader(main), int64(len(main)), observed)
	if err != nil || report["function_bytes_read"] != uint64(32) {
		t.Fatal("original bounded end-to-end probe failed", err)
	}
	functions := report["functions"].([]map[string]any)
	if len(functions) != 1 || functions[0]["symbol"] != symbol || len(functions[0]) != 7 {
		t.Fatal("unexpected function metadata or raw body field")
	}
	catalog, ok := report["setter_catalog"].(map[string]any)
	if !ok || catalog["setter_count"] != 1 || catalog["leaf_patterns_verified"] != 1 ||
		catalog["function_bytes_read"] != uint64(32) {
		t.Fatal("complete original leaf provenance was not recorded")
	}
}
