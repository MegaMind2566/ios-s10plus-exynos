// Local adapter for the pinned go-apfs public physical Reader API.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"os"

	apfs "github.com/blacktop/go-apfs"
)

func runLocalInventory(args []string) (map[string]any, error) {
	flags := flag.NewFlagSet("local-apfs-inventory", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	input := flags.String("input", "", "Private verified raw APFS component")
	manifest := flags.String("manifest", "", "Fresh private JSONL inventory")
	component := flags.String("component", "", "OS, SystemOS or AppOS")
	if flags.Parse(args) != nil || flags.NArg() != 0 || *input == "" || *manifest == "" ||
		(*component != "OS" && *component != "SystemOS" && *component != "AppOS") {
		return nil, errors.New("inventory_arguments_refused")
	}
	info, err := os.Lstat(*input)
	if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 64<<30 {
		return nil, errors.New("inventory_input_refused")
	}
	incoming, err := os.Open(*input)
	if err != nil {
		return nil, errors.New("inventory_input_open_failed")
	}
	defer incoming.Close()
	reader, err := apfs.OpenReader(incoming, info.Size())
	if err != nil {
		return nil, errors.New("inventory_apfs_reader_refused")
	}
	output, err := os.OpenFile(*manifest, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("inventory_output_exists_or_unavailable")
	}
	defer output.Close()
	digest := sha256.New()
	written := int64(0)
	emit := func(record inventoryRecord) error {
		data, err := json.Marshal(record)
		if err != nil || int64(len(data)+1) > (128<<20)-written {
			return errors.New("inventory_output_budget_refused")
		}
		data = append(data, '\n')
		count, err := io.MultiWriter(output, digest).Write(data)
		written += int64(count)
		return err
	}
	source := inventorySource{
		readDir: func(id uint64) ([]inventoryEntry, error) {
			entries, err := reader.ReadDirID(id)
			if err != nil {
				return nil, err
			}
			result := make([]inventoryEntry, len(entries))
			for index, entry := range entries {
				result[index] = inventoryEntry{entry.Name, entry.ID, entry.Type}
			}
			return result, nil
		},
		openFile: func(id uint64) (inventoryFile, error) {
			file, err := reader.OpenFileID(id)
			if err != nil {
				return inventoryFile{}, err
			}
			return inventoryFile{file.Size, file.Mode}, nil
		},
		readlink: reader.Readlink,
	}
	summary, walkErr := walkInventory(2, source, defaultInventoryLimits(), emit)
	report := map[string]any{"component": *component, "summary": summary, "inventory_bytes": written,
		"status": "FAILED", "filesystem_mounted": false, "apple_program_executed": false,
		"phone_access": false, "populated_root_exists": false, "flash_clearance": "BLOCKED"}
	after, statErr := incoming.Stat()
	if statErr != nil || !os.SameFile(info, after) || info.Size() != after.Size() || !info.ModTime().Equal(after.ModTime()) {
		return report, errors.New("inventory_input_changed")
	}
	if walkErr != nil {
		return report, walkErr
	}
	if output.Sync() != nil || output.Close() != nil {
		return report, errors.New("inventory_output_flush_failed")
	}
	report["status"] = "LOCAL_APFS_INVENTORY_COMPLETE_METADATA_GAPS_REMAIN"
	report["inventory_sha256"] = hex.EncodeToString(digest.Sum(nil))
	return report, nil
}

func main() {
	report, err := runLocalInventory(os.Args[1:])
	if report == nil {
		report = map[string]any{"status": "FAILED"}
	}
	if err != nil {
		report["error"] = err.Error()
	}
	if json.NewEncoder(os.Stdout).Encode(report) != nil {
		os.Exit(1)
	}
	if err != nil {
		os.Exit(1)
	}
}
