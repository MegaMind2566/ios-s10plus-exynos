// Original scalar fixtures; no disk image or Apple data.
package main

import (
	"encoding/json"
	"math"
	"strings"
	"testing"

	"github.com/blacktop/go-apfs/types"
)

func TestDeclaredVolumeCountersAreNotPathsUUIDsOrTraversalCounts(t *testing.T) {
	volume := &types.ApfsSuperblock{ApfsSuperblockT: types.ApfsSuperblockT{
		NumFiles: 310000, NumDirectories: 140000, NumSymlinks: 3000, NumOtherFsobjects: 5, NumSnapshots: 1}}
	result, err := checkedVolumeCounters(volume)
	if err != nil || result.Sum != 453005 || result.Snapshots != 1 {
		t.Fatal("declared counters were not retained exactly")
	}
	data, err := json.Marshal(result)
	if err != nil || strings.Contains(string(data), "uuid") || strings.Contains(string(data), "path") {
		t.Fatal("counter report exposed unrelated metadata")
	}
}

func TestDeclaredVolumeCountersRefuseMissingDirectoryCountAndOverflow(t *testing.T) {
	for _, volume := range []*types.ApfsSuperblock{nil, {},
		{ApfsSuperblockT: types.ApfsSuperblockT{NumFiles: math.MaxUint64, NumDirectories: 1}}} {
		if _, err := checkedVolumeCounters(volume); err == nil {
			t.Fatal("invalid declared counters accepted")
		}
	}
}
