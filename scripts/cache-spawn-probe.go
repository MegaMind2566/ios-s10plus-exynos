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
	catalog, err := probeSpawnSetters(view, image, starts, exports, total, observed)
	if err != nil {
		return nil, err
	}
	return map[string]any{
		"image_count": count, "mach_o_commands_sha256": hex.EncodeToString(image.CommandsSHA256[:]),
		"function_starts_sha256": hex.EncodeToString(startHash[:]), "exports_sha256": hex.EncodeToString(exportHash[:]),
		"function_starts_count": len(starts), "function_bytes_read": total, "functions": functions,
		"control_flow_verified": false, "new_field_semantics_verified": false,
		"kernel_abi_modified": false, "apple_code_executed": false,
		"setter_catalog": catalog,
	}, nil
}

func probeSpawnSetters(view *spawnView, image *spawnMachImage, starts []uint64, exports []byte, alreadyRead uint64, observed map[string]any) (map[string]any, error) {
	entries, err := spawnSetterCatalog(exports)
	if err != nil {
		return nil, err
	}
	setters, total, verifiedCount := []map[string]any{}, uint64(0), 0
	observed["setter_export_count"] = len(entries)
	for index, entry := range entries {
		observed["setter_index"], observed["setter_bytes_read"] = index, total
		if entry.Offset > ^uint64(0)-image.Base {
			return nil, errors.New("spawn_export_not_function_start")
		}
		length, err := spawnFunctionLength(starts, image, image.Base+entry.Offset)
		if err != nil {
			return nil, err
		}
		if alreadyRead > 128<<10 || total > (128<<10)-alreadyRead || length > (128<<10)-alreadyRead-total {
			return nil, errors.New("spawn_setter_read_budget_refused")
		}
		body, err := view.readVM(image.Base+entry.Offset, length)
		if err != nil {
			return nil, err
		}
		total += length
		stores, verified := spawnLeafStores(body)
		if !verified {
			stores = []spawnArgumentStore{}
		} else {
			verifiedCount++
		}
		digest := sha256.Sum256(body)
		setters = append(setters, map[string]any{
			"symbol": entry.Symbol, "bytes": length, "sha256": hex.EncodeToString(digest[:]),
			"leaf_pattern_verified": verified, "argument_stores": stores,
		})
	}
	return map[string]any{
		"selected_prefix": spawnSetterPrefix, "setter_count": len(setters), "function_bytes_read": total,
		"leaf_patterns_verified": verifiedCount, "setters": setters, "new_field_semantics_verified": false,
	}, nil
}
