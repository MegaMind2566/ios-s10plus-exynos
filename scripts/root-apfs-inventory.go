// Original physical-entry inventory. No mounts, file copying or Apple execution.
package main

import (
	"cmp"
	"errors"
	"io/fs"
	"path"
	"slices"
	"strings"
	"unicode/utf8"
)

type inventoryEntry struct {
	Name string
	ID   uint64
	Kind uint16
}

type inventoryFile struct {
	Size int64
	Mode fs.FileMode
}

type inventorySource struct {
	readDir  func(uint64) ([]inventoryEntry, error)
	openFile func(uint64) (inventoryFile, error)
	readlink func(uint64) (string, error)
}

type inventoryLimits struct {
	Entries, Depth, PathBytes, NameBytes, LinkBytes int
	FileBytes, UniqueBytes                          int64
}

func defaultInventoryLimits() inventoryLimits {
	return inventoryLimits{Entries: 250000, Depth: 64, PathBytes: 4096, NameBytes: 255,
		LinkBytes: 4096, FileBytes: 16 << 30, UniqueBytes: 64 << 30}
}

type inventoryRecord struct {
	Path              string `json:"path"`
	Inode             uint64 `json:"inode"`
	Kind              uint16 `json:"kind"`
	Size              int64  `json:"size_bytes,omitempty"`
	GoMode            uint32 `json:"go_file_mode,omitempty"`
	FileMetadataKnown bool   `json:"regular_file_metadata_known"`
	LinkTarget        string `json:"link_target,omitempty"`
}

type inventorySummary struct {
	Entries              int   `json:"entries"`
	Directories          int   `json:"directories"`
	RegularPaths         int   `json:"regular_paths"`
	UniqueRegularFiles   int   `json:"unique_regular_files"`
	HardlinkAliases      int   `json:"hardlink_aliases"`
	Symlinks             int   `json:"symlinks"`
	UniqueRegularBytes   int64 `json:"unique_regular_logical_bytes"`
	RegularBytesByPath   int64 `json:"regular_logical_bytes_by_path"`
	OwnershipAvailable   bool  `json:"ownership_metadata_available"`
	XattrsAvailable      bool  `json:"complete_xattr_metadata_available"`
	FileContentsHashed   bool  `json:"all_file_contents_hashed"`
	CopyFidelityVerified bool  `json:"copy_fidelity_verified"`
}

func walkInventory(root uint64, source inventorySource, limits inventoryLimits, emit func(inventoryRecord) error) (inventorySummary, error) {
	var summary inventorySummary
	if root == 0 || limits.Entries <= 0 || limits.Depth <= 0 || limits.PathBytes <= 0 ||
		limits.NameBytes <= 0 || limits.LinkBytes <= 0 || limits.FileBytes <= 0 || limits.UniqueBytes <= 0 {
		return summary, errors.New("inventory_limits_refused")
	}
	kinds, directories, files := make(map[uint64]uint16), make(map[uint64]bool), make(map[uint64]inventoryFile)
	var visit func(inventoryEntry, string, int) error
	visit = func(entry inventoryEntry, full string, depth int) error {
		if entry.ID == 0 || summary.Entries >= limits.Entries || depth > limits.Depth || len(full) > limits.PathBytes {
			return errors.New("inventory_entry_budget_refused")
		}
		if previous, found := kinds[entry.ID]; found && previous != entry.Kind {
			return errors.New("inventory_inode_kind_conflict")
		}
		kinds[entry.ID] = entry.Kind
		record := inventoryRecord{Path: full, Inode: entry.ID, Kind: entry.Kind}
		switch entry.Kind {
		case 4:
			if directories[entry.ID] {
				return errors.New("inventory_directory_cycle_or_alias")
			}
			directories[entry.ID] = true
			summary.Directories++
		case 8:
			file, found := files[entry.ID]
			if !found {
				var err error
				file, err = source.openFile(entry.ID)
				if err != nil {
					return errors.New("inventory_file_read_failed")
				}
				if file.Size < 0 || file.Size > limits.FileBytes || !file.Mode.IsRegular() ||
					file.Size > limits.UniqueBytes-summary.UniqueRegularBytes {
					return errors.New("inventory_file_metadata_or_budget_refused")
				}
				files[entry.ID] = file
				summary.UniqueRegularFiles++
				summary.UniqueRegularBytes += file.Size
			} else {
				summary.HardlinkAliases++
			}
			record.Size, record.GoMode, record.FileMetadataKnown = file.Size, uint32(file.Mode), true
			summary.RegularPaths++
			summary.RegularBytesByPath += file.Size
		case 10:
			target, err := source.readlink(entry.ID)
			if err != nil || len(target) == 0 || len(target) > limits.LinkBytes ||
				strings.ContainsRune(target, 0) || !utf8.ValidString(target) {
				return errors.New("inventory_symlink_refused")
			}
			record.LinkTarget = target
			summary.Symlinks++
		default:
			return errors.New("inventory_node_kind_unsupported")
		}
		summary.Entries++
		if err := emit(record); err != nil {
			return errors.New("inventory_output_failed")
		}
		if entry.Kind != 4 {
			return nil
		}
		children, err := source.readDir(entry.ID)
		if err != nil {
			return errors.New("inventory_directory_read_failed")
		}
		if len(children) > limits.Entries-summary.Entries {
			return errors.New("inventory_entry_budget_refused")
		}
		children = append([]inventoryEntry(nil), children...)
		slices.SortFunc(children, func(a, b inventoryEntry) int { return cmp.Compare(a.Name, b.Name) })
		for index, child := range children {
			if len(child.Name) == 0 || len(child.Name) > limits.NameBytes || !utf8.ValidString(child.Name) ||
				child.Name == "." || child.Name == ".." || strings.ContainsAny(child.Name, "/\x00") ||
				(index > 0 && children[index-1].Name == child.Name) {
				return errors.New("inventory_child_name_refused")
			}
			if err := visit(child, path.Join(full, child.Name), depth+1); err != nil {
				return err
			}
		}
		return nil
	}
	err := visit(inventoryEntry{ID: root, Kind: 4}, "/", 0)
	return summary, err
}
