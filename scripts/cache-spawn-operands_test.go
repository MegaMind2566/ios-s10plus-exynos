// Scalar operand encodings from the pinned LLVM formats, checked by native assembly too.
package main

import (
	"encoding/binary"
	"testing"
)

func TestSpawnOperandFactsDoNotConfusePairOffsetsWidthsOrVectorInstructions(t *testing.T) {
	words := []uint32{0xf9400008, 0xb900b501, 0x29168901, 0x79015501, 0x3902c102,
		0x52802001, 0xd2a00243, 0x3d800501, 0xd65f03c0}
	data := make([]byte, len(words)*4)
	for index, word := range words {
		binary.LittleEndian.PutUint32(data[index*4:], word)
	}
	facts, err := spawnOperands(data)
	if err != nil || len(facts.Memory) != 6 || len(facts.Constants) != 2 || facts.OtherWords != 2 {
		t.Fatal("operand facts have wrong bounded shape", err)
	}
	if !facts.Memory[0].Load || facts.Memory[0].Base != 0 || facts.Memory[0].Register != 8 || facts.Memory[0].Width != 8 ||
		facts.Memory[1].Offset != 180 || facts.Memory[1].Width != 4 ||
		facts.Memory[2].Offset != 180 || facts.Memory[3].Offset != 184 ||
		facts.Memory[4].Offset != 170 || facts.Memory[4].Width != 2 ||
		facts.Memory[5].Offset != 176 || facts.Memory[5].Width != 1 {
		t.Fatal("scalar memory operands decoded incorrectly")
	}
	if facts.Constants[0].Value != 256 || facts.Constants[0].Width != 4 ||
		facts.Constants[1].Value != 0x120000 || facts.Constants[1].Width != 8 {
		t.Fatal("move-wide constants decoded incorrectly")
	}
}

func TestSpawnOperandBudgetsRefuseRatherThanDropObservations(t *testing.T) {
	for _, length := range []int{0, 3, 4100} {
		if _, err := spawnOperands(make([]byte, length)); err == nil {
			t.Fatal("invalid function extent accepted")
		}
	}
	data := make([]byte, 129*4)
	for index := 0; index < 129; index++ {
		binary.LittleEndian.PutUint32(data[index*4:], 0xf9400008)
	}
	if _, err := spawnOperands(data); err == nil {
		t.Fatal("memory facts silently truncated or over budget")
	}
}
