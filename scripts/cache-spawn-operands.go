// Numeric facts only, not a disassembler or symbolic/control-flow interpreter.
// Only scalar unsigned-offset LDR/STR, offset LDP/STP and MOVZ are recognized.
// Encoding reference: LLVM 21.1.0 AArch64InstrFormats.td (SOURCES.md).
package main

import (
	"encoding/binary"
	"errors"
)

type spawnMemoryFact struct {
	Word     int    `json:"word"`
	Load     bool   `json:"load"`
	Base     uint32 `json:"base"`
	Register uint32 `json:"register"`
	Width    uint32 `json:"width"`
	Offset   int32  `json:"offset"`
}

type spawnConstantFact struct {
	Word     int    `json:"word"`
	Register uint32 `json:"register"`
	Width    uint32 `json:"width"`
	Value    uint64 `json:"value"`
}

type spawnOperandFacts struct {
	Memory     []spawnMemoryFact   `json:"memory"`
	Constants  []spawnConstantFact `json:"constants"`
	OtherWords int                 `json:"other_instruction_words"`
}

func spawnOperands(data []byte) (spawnOperandFacts, error) {
	facts := spawnOperandFacts{Memory: []spawnMemoryFact{}, Constants: []spawnConstantFact{}}
	refused := errors.New("spawn_operand_budget_refused")
	if len(data) == 0 || len(data) > 4096 || len(data)%4 != 0 {
		return facts, refused
	}
	for position := 0; position < len(data); position += 4 {
		word := binary.LittleEndian.Uint32(data[position:])
		index, register, base := position/4, word&31, (word>>5)&31
		switch {
		case word&0x3f000000 == 0x39000000 && (word>>22)&3 <= 1:
			width := uint32(1) << (word >> 30)
			facts.Memory = append(facts.Memory, spawnMemoryFact{
				index, word&(1<<22) != 0, base, register, width, int32((word>>10)&4095) * int32(width),
			})
		case word&0x3f800000 == 0x29000000 && (word>>30 == 0 || word>>30 == 2):
			width := uint32(4) << (word >> 31)
			offset := int32(word<<10) >> 25 // sign-extend imm7
			offset *= int32(width)
			facts.Memory = append(facts.Memory,
				spawnMemoryFact{index, word&(1<<22) != 0, base, register, width, offset},
				spawnMemoryFact{index, word&(1<<22) != 0, base, (word >> 10) & 31, width, offset + int32(width)})
		case word&0x7f800000 == 0x52800000 && (word>>31 != 0 || (word>>21)&3 <= 1):
			width := uint32(4) << (word >> 31)
			value := uint64((word>>5)&65535) << (16 * ((word >> 21) & 3))
			facts.Constants = append(facts.Constants, spawnConstantFact{index, register, width, value})
		default:
			facts.OtherWords++
		}
		if len(facts.Memory) > 128 || len(facts.Constants) > 64 {
			return facts, refused
		}
	}
	return facts, nil
}
