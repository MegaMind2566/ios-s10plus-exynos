// Fixed symbol bodies stay in memory; only hashes and numeric observations leave.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
)

var spawnTargets = []string{
	"_posix_spawnattr_init", "_posix_spawn", "_posix_spawnattr_set_use_sec_transition_shims_np",
	"_posix_spawnattr_set_crash_count_np", "_posix_spawnattr_set_kqworklooplimit_ext",
	"_posix_spawnattr_set_conclavememlimit_ext", "_posix_spawnattr_set_launch_type_np",
}

func probeSpawn(view *spawnView, main io.ReaderAt, size int64, observed map[string]any) (map[string]any, error) {
	prefix, err := spawnRead(main, size, 0, 456)
	if err != nil {
		return nil, err
	}
	base, count, err := spawnImage(main, size, prefix)
	observed["image_count"] = count
	if err != nil {
		return nil, err
	}
	image, err := spawnMachO(view, base)
	if err != nil {
		return nil, err
	}
	observed["function_starts_bytes"], observed["exports_bytes"] = image.Starts.Size, image.Exports.Size
	startData, err := image.linkedit(view, image.Starts.Offset, image.Starts.Size)
	if err != nil {
		return nil, err
	}
	starts, err := spawnStarts(startData, image)
	if err != nil {
		return nil, err
	}
	exports, err := image.linkedit(view, image.Exports.Offset, image.Exports.Size)
	if err != nil {
		return nil, err
	}
	startHash, exportHash := sha256.Sum256(startData), sha256.Sum256(exports)
	functions, total := []map[string]any{}, uint64(0)
	for index, symbol := range spawnTargets {
		observed["target_index"] = index
		offset, err := spawnSymbol(exports, symbol)
		if err != nil {
			return nil, err
		}
		if offset > ^uint64(0)-base {
			return nil, errors.New("spawn_export_not_function_start")
		}
		length, err := spawnFunctionLength(starts, image, base+offset)
		if err != nil {
			return nil, err
		}
		body, err := view.readVM(base+offset, length)
		if err != nil {
			return nil, err
		}
		facts, err := spawnOperands(body)
		if err != nil {
			return nil, err
		}
		digest := sha256.Sum256(body)
		functions = append(functions, map[string]any{
			"symbol": symbol, "bytes": length, "sha256": hex.EncodeToString(digest[:]),
			"vm_offset_from_image": offset, "memory": facts.Memory, "constants": facts.Constants,
			"other_instruction_words": facts.OtherWords,
		})
		total += length
	}
	return map[string]any{
		"image_count": count, "mach_o_commands_sha256": hex.EncodeToString(image.CommandsSHA256[:]),
		"function_starts_sha256": hex.EncodeToString(startHash[:]), "exports_sha256": hex.EncodeToString(exportHash[:]),
		"function_starts_count": len(starts), "function_bytes_read": total, "functions": functions,
		"control_flow_verified": false, "new_field_semantics_verified": false,
		"kernel_abi_modified": false, "apple_code_executed": false,
	}, nil
}
