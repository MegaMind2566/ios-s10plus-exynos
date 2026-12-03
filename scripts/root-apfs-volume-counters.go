// Read-only declared APFS volume counters; not a traversal or limit override.
package main

import (
	"encoding/json"
	"errors"
	"math"
	"os"

	apfs "github.com/blacktop/go-apfs"
	"github.com/blacktop/go-apfs/types"
)

type volumeCounters struct {
	Files       uint64 `json:"declared_files"`
	Directories uint64 `json:"declared_directories"`
	Symlinks    uint64 `json:"declared_symlinks"`
	Other       uint64 `json:"declared_other_objects"`
	Snapshots   uint64 `json:"declared_snapshots"`
	Sum         uint64 `json:"declared_object_sum"`
}

func checkedVolumeCounters(volume *types.ApfsSuperblock) (volumeCounters, error) {
	if volume == nil || volume.NumDirectories == 0 {
		return volumeCounters{}, errors.New("volume_counters_unavailable")
	}
	result := volumeCounters{Files: volume.NumFiles, Directories: volume.NumDirectories,
		Symlinks: volume.NumSymlinks, Other: volume.NumOtherFsobjects, Snapshots: volume.NumSnapshots}
	for _, count := range []uint64{result.Files, result.Directories, result.Symlinks, result.Other} {
		if count > math.MaxUint64-result.Sum {
			return volumeCounters{}, errors.New("volume_counter_sum_overflow")
		}
		result.Sum += count
	}
	return result, nil
}

func main() {
	report := map[string]any{"status": "FAILED", "filesystem_mounted": false,
		"traversal_performed": false, "entry_limit_changed": false, "phone_access": false,
		"populated_root_exists": false, "flash_clearance": "BLOCKED"}
	err := func() error {
		if len(os.Args) != 2 {
			return errors.New("volume_arguments_refused")
		}
		info, err := os.Lstat(os.Args[1])
		if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 64<<30 {
			return errors.New("volume_input_refused")
		}
		image, err := apfs.Open(os.Args[1])
		if err != nil {
			return errors.New("volume_reader_refused")
		}
		defer image.Close()
		counters, err := checkedVolumeCounters(image.Volume)
		if err != nil {
			return err
		}
		report["counters"] = counters
		report["status"] = "DECLARED_APFS_VOLUME_COUNTERS_OBSERVED"
		return nil
	}()
	if err != nil {
		report["error"] = err.Error()
	}
	encoder := json.NewEncoder(os.Stdout)
	if encoder.Encode(report) != nil {
		os.Exit(1)
	}
	if err != nil {
		os.Exit(1)
	}
}
