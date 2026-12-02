// Targeted trie traversal and explicit function-start decoding; no code scanning.
package main

import (
	"bytes"
	"errors"
	"sort"
	"strings"
)

func spawnUleb(data []byte, position *int) (uint64, error) {
	var value uint64
	for index := 0; index < 10 && *position < len(data); index++ {
		current := data[*position]
		*position++
		if index == 9 && current > 1 {
			break
		}
		value |= uint64(current&127) << (7 * index)
		if current&128 == 0 {
			return value, nil
		}
	}
	return 0, errors.New("spawn_uleb_refused")
}

func spawnSymbol(data []byte, symbol string) (uint64, error) {
	refused := errors.New("spawn_export_trie_refused")
	if len(data) == 0 || len(data) > 1<<20 || len(symbol) == 0 || len(symbol) > 128 {
		return 0, refused
	}
	node, remaining := 0, symbol
	visited := map[int]bool{}
	for steps := 0; steps <= len(symbol); steps++ {
		if node < 0 || node >= len(data) || visited[node] {
			return 0, refused
		}
		visited[node] = true
		position := node
		size, err := spawnUleb(data, &position)
		if err != nil || size > uint64(len(data)-position) {
			return 0, refused
		}
		if remaining == "" {
			if size == 0 {
				break
			}
			terminal := data[position : position+int(size)]
			cursor := 0
			flags, err := spawnUleb(terminal, &cursor)
			if err != nil || flags & ^uint64(4) != 0 { // regular, optionally weak
				return 0, errors.New("spawn_export_flags_refused")
			}
			offset, err := spawnUleb(terminal, &cursor)
			if err != nil || cursor != len(terminal) {
				return 0, refused
			}
			return offset, nil
		}
		position += int(size)
		if position >= len(data) {
			return 0, refused
		}
		count := int(data[position])
		position++
		matches, next, consumed := 0, 0, 0
		for child := 0; child < count; child++ {
			end := bytes.IndexByte(data[position:min(len(data), position+129)], 0)
			if end <= 0 {
				return 0, refused
			}
			label := string(data[position : position+end])
			position += end + 1
			offset, err := spawnUleb(data, &position)
			if err != nil || offset >= uint64(len(data)) {
				return 0, refused
			}
			if strings.HasPrefix(remaining, label) {
				matches, next, consumed = matches+1, int(offset), len(label)
			}
		}
		if matches == 0 {
			break
		}
		if matches != 1 {
			return 0, refused
		}
		node, remaining = next, remaining[consumed:]
	}
	return 0, errors.New("spawn_export_missing")
}

func spawnStarts(data []byte, image *spawnMachImage) ([]uint64, error) {
	refused := errors.New("spawn_function_starts_refused")
	if len(data) == 0 || len(data) > 1<<20 {
		return nil, refused
	}
	position, address := 0, image.Base
	starts := []uint64{}
	for position < len(data) {
		delta, err := spawnUleb(data, &position)
		if err != nil {
			return nil, refused
		}
		if delta == 0 {
			for _, padding := range data[position:] {
				if padding != 0 {
					return nil, refused
				}
			}
			if len(starts) == 0 {
				return nil, refused
			}
			return starts, nil
		}
		if delta > ^uint64(0)-address {
			return nil, refused
		}
		address += delta
		if address < image.CodeStart || address-image.CodeStart >= image.CodeSize ||
			address%4 != 0 || len(starts) >= 262144 {
			return nil, refused
		}
		starts = append(starts, address)
	}
	return nil, refused // explicit terminator required, never a scan fallback
}

func spawnFunctionLength(starts []uint64, image *spawnMachImage, address uint64) (uint64, error) {
	index := sort.Search(len(starts), func(i int) bool { return starts[i] >= address })
	if index == len(starts) || starts[index] != address {
		return 0, errors.New("spawn_export_not_function_start")
	}
	end := image.CodeStart + image.CodeSize
	if index+1 < len(starts) {
		end = starts[index+1]
	}
	if end <= address || end-address > 4096 || (end-address)%4 != 0 {
		return 0, errors.New("spawn_function_budget_refused")
	}
	return end - address, nil
}
