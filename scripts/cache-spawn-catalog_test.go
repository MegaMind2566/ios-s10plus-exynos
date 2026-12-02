// Original prefix-trie and guarded-leaf controls, not extracted Apple bodies.
package main

import (
	"bytes"
	"encoding/binary"
	"fmt"
	"testing"
)

func spawnNamedTrie(name string) []byte {
	data := append([]byte{0, 1}, []byte(name)...)
	data = append(data, 0, byte(len(data)+2))
	return append(data, 3, 0, 0x80, 0x10, 0)
}

func spawnSetterTrieFixture(count int) []byte {
	data := append([]byte{0, 1}, []byte(spawnSetterPrefix)...)
	data = append(data, 0, byte(len(data)+2))
	root := len(data)
	data = append(data, 0, byte(count))
	for index := 0; index < count; index++ {
		data = append(data, []byte(fmt.Sprintf("_%02d", index))...)
		offset := root + 2 + count*6 + index*5
		data = append(data, 0, byte(offset&127)|128, byte(offset>>7))
	}
	for index := 0; index < count; index++ {
		data = append(data, 3, 0, 0x80, 0x10, 0)
	}
	return data
}

func TestSpawnCatalogSetterCountIsBoundedBeforeAnyFunctionRead(t *testing.T) {
	if setters, err := spawnSetterCatalog(spawnSetterTrieFixture(96)); err != nil || len(setters) != 96 {
		t.Fatal("exact catalog ceiling refused", err)
	}
	if _, err := spawnSetterCatalog(spawnSetterTrieFixture(97)); err == nil {
		t.Fatal("over-budget setter catalog accepted")
	}
}

func TestSpawnCatalogAggregateBodyBudgetStopsBeforeAnotherRead(t *testing.T) {
	for _, prior := range []uint64{0, 4096} {
		reader := &familyTableReader{reader: bytes.NewReader(make([]byte, 8192))}
		view := &spawnView{Members: []spawnMember{{reader, 8192, []familyMapping{{0x1000, 8192, 0}}}}}
		image := &spawnMachImage{Base: 0x1000, CodeStart: 0x1800, CodeSize: 4096}
		_, err := probeSpawnSetters(view, image, []uint64{0x1800}, spawnSetterTrieFixture(96), prior, map[string]any{})
		if err == nil || err.Error() != "spawn_setter_read_budget_refused" || uint64(reader.bytes) != (128<<10)-prior {
			t.Fatal("aggregate setter budget did not stop before the next body read", err)
		}
	}
}

func TestSpawnCatalogOnlySelectsTheBoundedSetterPrefix(t *testing.T) {
	setters, err := spawnSetterCatalog(spawnNamedTrie("_posix_spawnattr_set_fixture"))
	if err != nil || len(setters) != 1 || setters[0].Symbol != "_posix_spawnattr_set_fixture" || setters[0].Offset != 0x800 {
		t.Fatal("fixed setter prefix lookup failed", err)
	}
	for _, data := range [][]byte{spawnNamedTrie("_unrelated_export"), {0, 1, '_', 0, 0}} {
		if _, err := spawnSetterCatalog(data); err == nil {
			t.Fatal("empty or cyclic setter catalog accepted")
		}
	}
}

func spawnLeafFixture() []byte {
	words := []uint32{0xb40000c0, 0xf9400008, 0xb4000088, 0x52800000,
		0x29168901, 0xd65f03c0, 0x528002c0, 0xd65f03c0}
	data := make([]byte, len(words)*4)
	for index, word := range words {
		binary.LittleEndian.PutUint32(data[index*4:], word)
	}
	return data
}

func TestSpawnLeafProofRequiresBothNullGuardsExactStoresAndErrorReturns(t *testing.T) {
	data := spawnLeafFixture()
	stores, verified := spawnLeafStores(data)
	if !verified || len(stores) != 2 || stores[0].Argument != 1 || stores[0].Offset != 180 ||
		stores[1].Argument != 2 || stores[1].Offset != 184 || stores[0].Width != 4 {
		t.Fatal("fully guarded original leaf was not proved")
	}
	for _, index := range []int{0, 1, 2, 3, 4, 5, 6, 7} {
		changed := append([]byte(nil), data...)
		changed[index*4] ^= 1
		if _, verified := spawnLeafStores(changed); verified {
			t.Fatal("changed branch/provenance/store/return accepted")
		}
	}
}
