// CLI refusals must occur before opening any filesystem image or output.
package main

import "testing"

func TestAttributeCLIRefusesInvalidArgumentsBeforeIO(t *testing.T) {
	for _, args := range [][]string{nil, {"missing"}, {"missing", "0", "test", "unused"},
		{"missing", "19", "", "unused"}, {"missing", "-1", "test", "unused"}} {
		if _, err := extractAttribute(args); err == nil {
			t.Fatal("invalid attribute arguments accepted")
		}
	}
}
