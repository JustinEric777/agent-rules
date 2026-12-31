package architecture_test

import (
	"go/parser"
	"go/token"
	"io/fs"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
	"testing"
)

// Adapt modulePrefix, appName, edges, domainRoots and singleOwnerExternal to the project.
const (
	modulePrefix = "example.com/sample/"
	appName      = "sample"
)

var edges = map[string][]string{
	"cmd/" + appName: {"cli"},
	"cli":            {"bootstrap", "config", "logging"},
	"bootstrap":      {"api", "app", "config", "db", "logging", "storage", "workflow"},
	"app":            {"logging"},
	"api":            {"api/handler", "api/middleware", "api/request", "api/response", "workflow"},
	"api/handler":    {"api/request", "api/response", "workflow"},
	"api/middleware": {"api/response", "logging"},
	"api/request":    {"api/response"},
	"api/response":   {},
	"workflow":       {"domain", "logging"},
	"domain":         {},
	"db":             {"config", "domain"},
	"storage":        {"config"},
	"config":         {},
	"logging":        {"config"},
}

// singleOwnerExternal restricts specific third-party or stdlib packages to designated owners.
var singleOwnerExternal = map[string][]string{
	"database/sql": {"db"},
}

// forbiddenExternalInPkg prevents pure domain packages from pulling in transport or I/O runtimes.
var forbiddenExternalInPkg = map[string][]string{
	"domain": {"net/http", "database/sql", "os/exec"},
}

func repoRoot(t *testing.T) string {
	t.Helper()
	dir, err := os.Getwd()
	if err != nil {
		t.Fatal(err)
	}
	for {
		if _, err := os.Stat(filepath.Join(dir, "go.mod")); err == nil {
			return dir
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			t.Fatal("go.mod not found")
		}
		dir = parent
	}
}

func onlyRegularGoFile(dir, expected string) bool {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return false
	}
	var prod []string
	for _, entry := range entries {
		name := entry.Name()
		if !strings.HasSuffix(name, ".go") || strings.HasSuffix(name, "_test.go") {
			continue
		}
		if !entry.Type().IsRegular() {
			return false
		}
		prod = append(prod, name)
	}
	return len(prod) == 1 && prod[0] == expected
}

func permitted(from, to string) bool {
	return slices.Contains(edges[from], to)
}

func acyclic(graph map[string][]string) bool {
	state := map[string]int{}
	var visit func(string) bool
	visit = func(node string) bool {
		if state[node] != 0 {
			return state[node] == 2
		}
		deps, ok := graph[node]
		if !ok {
			return false
		}
		state[node] = 1
		for _, next := range deps {
			if !visit(next) {
				return false
			}
		}
		state[node] = 2
		return true
	}
	for node := range graph {
		if !visit(node) {
			return false
		}
	}
	return true
}

func topGroup(pkg string) string {
	if strings.HasPrefix(pkg, "cmd/") {
		return "cmd"
	}
	head, _, _ := strings.Cut(pkg, "/")
	return head
}

func TestAssembly(t *testing.T) {
	root := repoRoot(t)
	checks := [][2]string{
		{filepath.Join(root, "cmd", appName), "main.go"},
		{filepath.Join(root, "internal", "cli"), "command.go"},
		{filepath.Join(root, "internal", "bootstrap"), "bootstrap.go"},
		{filepath.Join(root, "internal", "app"), "app.go"},
	}
	for _, item := range checks {
		if !onlyRegularGoFile(item[0], item[1]) {
			t.Fatalf("expected single production file %s in %s", item[1], item[0])
		}
	}
}

func TestImports(t *testing.T) {
	root := repoRoot(t)
	seen := map[string]bool{}
	groupEdges := map[string][]string{}
	addGroupEdge := func(a, b string) {
		if a == b {
			return
		}
		if _, ok := groupEdges[a]; !ok {
			groupEdges[a] = nil
		}
		if _, ok := groupEdges[b]; !ok {
			groupEdges[b] = nil
		}
		if !slices.Contains(groupEdges[a], b) {
			groupEdges[a] = append(groupEdges[a], b)
		}
	}

	for _, base := range []string{"cmd", "internal"} {
		start := filepath.Join(root, base)
		if _, err := os.Stat(start); os.IsNotExist(err) {
			continue
		}
		err := filepath.WalkDir(start, func(path string, d fs.DirEntry, e error) error {
			if e != nil {
				return e
			}
			if d.IsDir() {
				if strings.HasPrefix(d.Name(), ".") || d.Name() == "vendor" {
					return filepath.SkipDir
				}
				return nil
			}
			// Idiomatic Go unit tests (*_test.go) stay next to their package and are skipped here.
			if !strings.HasSuffix(path, ".go") || strings.HasSuffix(path, "_test.go") {
				return nil
			}
			rel, err := filepath.Rel(root, filepath.Dir(path))
			if err != nil {
				return err
			}
			source := strings.TrimPrefix(filepath.ToSlash(rel), "internal/")
			seen[source] = true
			if _, ok := edges[source]; !ok {
				t.Errorf("unregistered production package: %s", source)
				return nil
			}
			if _, ok := groupEdges[topGroup(source)]; !ok {
				groupEdges[topGroup(source)] = nil
			}
			file, err := parser.ParseFile(token.NewFileSet(), path, nil, parser.ImportsOnly)
			if err != nil {
				return err
			}
			for _, imp := range file.Imports {
				target, _ := strconv.Unquote(imp.Path.Value)
				if strings.HasPrefix(target, modulePrefix) {
					local := strings.TrimPrefix(strings.TrimPrefix(target, modulePrefix), "internal/")
					if !permitted(source, local) {
						t.Errorf("%s imports forbidden package %s", path, local)
					}
					addGroupEdge(topGroup(source), topGroup(local))
					continue
				}
				if owners, restricted := singleOwnerExternal[target]; restricted && !slices.Contains(owners, source) {
					t.Errorf("%s imports %s, which is restricted to %v", path, target, owners)
				}
				for prefix, blocked := range forbiddenExternalInPkg {
					if (source == prefix || strings.HasPrefix(source, prefix+"/")) && slices.Contains(blocked, target) {
						t.Errorf("%s imports forbidden external package %s", path, target)
					}
				}
			}
			return nil
		})
		if err != nil {
			t.Fatal(err)
		}
	}

	for name := range edges {
		if !seen[name] {
			t.Errorf("obsolete package registered in edges: %s", name)
		}
	}
	if !acyclic(edges) {
		t.Fatal("package-level dependency cycle or undeclared edge")
	}
	if !acyclic(groupEdges) {
		t.Fatal("top-level domain/group dependency cycle (e.g. media <-> domain)")
	}
}

func TestLayerTolerance(t *testing.T) {
	forbidden := [][2]string{
		{"api/handler", "db"},
		{"api/handler", "storage"},
		{"api/request", "api/handler"},
		{"workflow", "api/handler"},
		{"domain", "db"},
		{"domain", "workflow"},
		{"db", "storage"},
		{"storage", "db"},
	}
	for _, pair := range forbidden {
		if permitted(pair[0], pair[1]) {
			t.Fatalf("forbidden edge permitted: %s -> %s", pair[0], pair[1])
		}
	}
}
