// Export ordinary file data by inventory ID, never by a firmware-supplied host path.
package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"os"

	apfs "github.com/blacktop/go-apfs"
)

func runContentPack(args []string) (map[string]any, error) {
	if len(args) != 7 {
		return nil, errors.New("content_arguments_refused")
	}
	expected, err := hex.DecodeString(args[4])
	if err != nil || len(expected) != sha256.Size {
		return nil, errors.New("content_plan_reference_refused")
	}
	for _, path := range args[5:] {
		if _, err := os.Lstat(path); !os.IsNotExist(err) {
			return nil, errors.New("content_output_exists_or_unavailable")
		}
	}
	planInfo, err := os.Lstat(args[3])
	if err != nil || !planInfo.Mode().IsRegular() || planInfo.Size() <= 0 || planInfo.Size() > 128<<20 {
		return nil, errors.New("content_plan_refused")
	}
	plan, err := os.Open(args[3])
	if err != nil {
		return nil, errors.New("content_plan_open_failed")
	}
	defer plan.Close()
	digest := sha256.New()
	if count, err := io.Copy(digest, io.LimitReader(plan, (128<<20)+1)); err != nil ||
		count != planInfo.Size() || hex.EncodeToString(digest.Sum(nil)) != args[4] {
		return nil, errors.New("content_plan_digest_mismatch")
	}
	if _, err := plan.Seek(0, io.SeekStart); err != nil {
		return nil, errors.New("content_plan_seek_failed")
	}
	scanner := bufio.NewScanner(plan)
	scanner.Buffer(make([]byte, 4096), 65536)
	var requests []contentRequest
	lines, parsedHash := 0, sha256.New()
	for scanner.Scan() {
		lines++
		if lines > 750000 {
			return nil, errors.New("content_plan_entries_refused")
		}
		var row struct {
			Component string `json:"component"`
			Inode     uint64 `json:"inode"`
			Kind      uint16 `json:"kind"`
			Size      int64  `json:"size_bytes"`
			Alias     string `json:"alias_of"`
		}
		if json.Unmarshal(scanner.Bytes(), &row) != nil {
			return nil, errors.New("content_plan_record_refused")
		}
		parsedHash.Write(scanner.Bytes())
		parsedHash.Write([]byte{'\n'})
		if row.Kind == 8 && row.Alias == "" {
			requests = append(requests, contentRequest{row.Component, row.Inode, row.Size})
		}
	}
	afterPlan, statErr := plan.Stat()
	if scanner.Err() != nil || statErr != nil || !os.SameFile(planInfo, afterPlan) ||
		planInfo.Size() != afterPlan.Size() || !planInfo.ModTime().Equal(afterPlan.ModTime()) ||
		hex.EncodeToString(parsedHash.Sum(nil)) != args[4] {
		return nil, errors.New("content_plan_changed_or_scan_failed")
	}

	files, readers, originals := map[string]*os.File{}, map[string]*apfs.Reader{}, map[string]os.FileInfo{}
	for index, component := range []string{"OS", "SystemOS", "AppOS"} {
		info, err := os.Lstat(args[index])
		if err != nil || !info.Mode().IsRegular() || info.Size() <= 0 || info.Size() > 64<<30 {
			return nil, errors.New("content_image_refused")
		}
		file, err := os.Open(args[index])
		if err != nil {
			return nil, errors.New("content_image_open_failed")
		}
		defer file.Close()
		opened, statErr := file.Stat()
		if statErr != nil || !os.SameFile(info, opened) || info.Size() != opened.Size() ||
			!info.ModTime().Equal(opened.ModTime()) {
			return nil, errors.New("content_image_changed")
		}
		reader, err := apfs.OpenReader(file, info.Size())
		if err != nil {
			return nil, errors.New("content_image_reader_refused")
		}
		files[component], readers[component], originals[component] = file, reader, info
	}
	blob, err := os.OpenFile(args[5], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("content_blob_exists_or_unavailable")
	}
	defer blob.Close()
	index, err := os.OpenFile(args[6], os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return nil, errors.New("content_index_exists_or_unavailable")
	}
	defer index.Close()
	indexHash, indexBytes := sha256.New(), int64(0)
	open := func(component string, id uint64) (contentFile, error) {
		reader, ok := readers[component]
		if !ok {
			return contentFile{}, errors.New("content_component_refused")
		}
		file, err := reader.OpenFileID(id)
		if err != nil {
			return contentFile{}, errors.New("content_inode_open_failed")
		}
		return contentFile{file, file.Size, file.Mode}, nil
	}
	summary, err := packContents(requests, open, blob, func(record contentRecord) error {
		data, err := json.Marshal(record)
		if err != nil || int64(len(data)+1) > (128<<20)-indexBytes {
			return errors.New("content_index_budget_refused")
		}
		data = append(data, '\n')
		count, err := io.MultiWriter(index, indexHash).Write(data)
		indexBytes += int64(count)
		return err
	}, 64<<30)
	report := map[string]any{"status": "FAILED", "summary": summary,
		"copy_fidelity_verified": false, "metadata_applied": false, "populated_root_exists": false,
		"filesystem_mounted": false, "phone_access": false, "flash_clearance": "BLOCKED"}
	if err != nil {
		return report, err
	}
	for index, component := range []string{"OS", "SystemOS", "AppOS"} {
		after, statErr := files[component].Stat()
		pathInfo, pathErr := os.Lstat(args[index])
		before := originals[component]
		if statErr != nil || pathErr != nil || !os.SameFile(before, after) ||
			!os.SameFile(before, pathInfo) || before.Size() != after.Size() ||
			!before.ModTime().Equal(after.ModTime()) {
			return report, errors.New("content_image_changed")
		}
	}
	if blob.Sync() != nil || index.Sync() != nil || blob.Close() != nil || index.Close() != nil {
		return report, errors.New("content_output_flush_failed")
	}
	report["status"] = "ORDINARY_CONTENT_PACKED_PENDING_INDEPENDENT_READBACK"
	report["index_bytes"], report["index_sha256"] = indexBytes, hex.EncodeToString(indexHash.Sum(nil))
	return report, nil
}

func main() {
	report, err := runContentPack(os.Args[1:])
	if report == nil {
		report = map[string]any{"status": "FAILED"}
	}
	if err != nil {
		report["error"] = err.Error()
	}
	if json.NewEncoder(os.Stdout).Encode(report) != nil || err != nil {
		os.Exit(1)
	}
}
