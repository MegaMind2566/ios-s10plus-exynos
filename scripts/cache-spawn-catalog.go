// Bounded setter metadata and one deliberately narrow whole-leaf proof.
package main

import (
	"bytes"
	"encoding/binary"
	"errors"
	"sort"
	"strings"
)

const spawnSetterPrefix = "_posix_spawnattr_set"

type spawnSetterEntry struct {
	Symbol string
	Offset uint64
}

func spawnSetterCatalog(data []byte) ([]spawnSetterEntry, error) {
	refused := errors.New("spawn_setter_catalog_refused")
	if len(data) == 0 || len(data) > 1<<20 {
		return nil, refused
	}
	type pending struct {
		Offset int
		Name   string
	}
	stack, visited := []pending{{0, ""}}, map[int]bool{}
	setters := []spawnSetterEntry{}
	for len(stack) > 0 {
		current := stack[len(stack)-1]
		stack = stack[:len(stack)-1]
		if current.Offset < 0 || current.Offset >= len(data) || visited[current.Offset] || len(visited) >= 8192 {
			return nil, refused
		}
		visited[current.Offset] = true
		position := current.Offset
		size, err := spawnUleb(data, &position)
		if err != nil || size > uint64(len(data)-position) {
			return nil, refused
		}
		if strings.HasPrefix(current.Name, spawnSetterPrefix) && size > 0 {
			if len(current.Name) <= len(spawnSetterPrefix) || len(setters) >= 96 {
				return nil, refused
			}
			for _, character := range current.Name {
				if !(character >= 'A' && character <= 'Z' || character >= 'a' && character <= 'z' ||
					character >= '0' && character <= '9' || character == '_') {
					return nil, refused
				}
			}
			offset, err := spawnSymbol(data, current.Name)
			if err != nil {
				return nil, err
			}
			setters = append(setters, spawnSetterEntry{current.Name, offset})
		}
		position += int(size)
		if position >= len(data) {
			return nil, refused
		}
		count := int(data[position])
		position++
		for child := 0; child < count; child++ {
			end := bytes.IndexByte(data[position:min(len(data), position+129)], 0)
			if end <= 0 {
				return nil, refused
			}
			name := current.Name + string(data[position:position+end])
			position += end + 1
			offset, err := spawnUleb(data, &position)
			if err != nil || offset >= uint64(len(data)) {
				return nil, refused
			}
			if strings.HasPrefix(name, spawnSetterPrefix) || strings.HasPrefix(spawnSetterPrefix, name) {
				if len(name) > 128 || len(stack) >= 8192 {
					return nil, refused
				}
				stack = append(stack, pending{int(offset), name})
			}
		}
	}
	if len(setters) == 0 {
		return nil, refused
	}
	sort.Slice(setters, func(i, j int) bool { return setters[i].Symbol < setters[j].Symbol })
	return setters, nil
}

type spawnArgumentStore struct {
	Argument uint32 `json:"argument"`
	Offset   int32  `json:"offset"`
	Width    uint32 `json:"width"`
}

func spawnLeafStores(data []byte) ([]spawnArgumentStore, bool) {
	if len(data) != 32 {
		return nil, false
	}
	// Both CBZ X0 / CBZ X8 go to the EINVAL return. The only other path
	// loads *arg0 into X8, sets W0=0, stores untouched arg1[/arg2], returns.
	expected := map[int]uint32{0: 0xb40000c0, 1: 0xf9400008, 2: 0xb4000088,
		3: 0x52800000, 5: 0xd65f03c0, 6: 0x528002c0, 7: 0xd65f03c0}
	for index, word := range expected {
		if binary.LittleEndian.Uint32(data[index*4:]) != word {
			return nil, false
		}
	}
	facts, err := spawnOperands(data[16:20])
	if err != nil || len(facts.Memory) == 0 || len(facts.Memory) > 2 || facts.OtherWords != 0 || len(facts.Constants) != 0 {
		return nil, false
	}
	stores := []spawnArgumentStore{}
	for index, fact := range facts.Memory {
		if fact.Load || fact.Base != 8 || fact.Register != uint32(index+1) ||
			fact.Offset < 0 || fact.Offset > 256-int32(fact.Width) {
			return nil, false
		}
		stores = append(stores, spawnArgumentStore{fact.Register, fact.Offset, fact.Width})
	}
	return stores, true
}
