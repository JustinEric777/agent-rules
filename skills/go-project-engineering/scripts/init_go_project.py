"""Initialize a minimal Go repository aligned with go-project-engineering."""

import argparse
import json
import os
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def safe(path):
    if ".." in path.parts or path.absolute() != path.resolve():
        raise ValueError(f"unsafe path: {path}")
    return path.absolute()


def render_dag_test(module, app_name):
    raw = (BASE / "assets/dag_test.go").read_text(encoding="utf-8")
    raw = raw.replace(
        'modulePrefix = "example.com/sample/"', f'modulePrefix = "{module}/"'
    )
    raw = raw.replace('appName      = "sample"', f'appName      = "{app_name}"')
    return raw


def build_files(module, app_name, go_version, with_http):
    mod = module.rstrip("/")
    files = {
        "go.mod": f"module {mod}\n\ngo {go_version}\n",
        ".gitignore": "/bin/\n/dist/\n/plan/\n/.agents/\n/.codex/\n*.out\n",
        ".golangci.yml": (BASE / "assets/golangci.yaml").read_text(encoding="utf-8"),
        "Makefile": (BASE / "assets/Makefile.in").read_text(encoding="utf-8"),
        f"cmd/{app_name}/main.go": (
            f'package main\n\nimport (\n\t"os"\n\n\t"{mod}/internal/cli"\n)\n\n'
            "func main() {\n\tos.Exit(cli.Run(os.Args[1:]))\n}\n"
        ),
        "internal/cli/command.go": (
            f'package cli\n\nimport (\n\t"fmt"\n\t"strings"\n\n'
            f'\t"{mod}/internal/bootstrap"\n\t"{mod}/internal/config"\n'
            f'\t"{mod}/internal/logging"\n)\n\n'
            "// Run is the single CLI entry point delegated from cmd/<app>/main.go.\n"
            "func Run(args []string) int {\n"
            "\tcfg := config.Default()\n"
            "\tlog := logging.New(cfg)\n"
            "\truntime := bootstrap.New(cfg, log)\n"
            '\tinput := strings.Join(args, " ")\n'
            '\tif strings.TrimSpace(input) == "" {\n'
            '\t\tinput = "demo"\n'
            "\t}\n"
            "\tout, err := runtime.Normalize(input)\n"
            "\tif err != nil {\n"
            "\t\tlog.Error(err.Error())\n"
            "\t\treturn 2\n"
            "\t}\n"
            "\tfmt.Println(out)\n"
            "\treturn 0\n"
            "}\n"
        ),
        "internal/bootstrap/bootstrap.go": (
            f"package bootstrap\n\nimport (\n"
            f'\t"{mod}/internal/api"\n'
            f'\t"{mod}/internal/app"\n'
            f'\t"{mod}/internal/config"\n'
            f'\t"{mod}/internal/db"\n'
            f'\t"{mod}/internal/logging"\n'
            f'\t"{mod}/internal/storage"\n'
            f'\t"{mod}/internal/workflow"\n)\n\n'
            "// Container wires concrete adapters once at startup.\n"
            "type Container struct {\n"
            "\tApp      *app.App\n"
            "\tRouter   *api.Router\n"
            "\tWorkflow *workflow.Service\n"
            "}\n\n"
            "func New(cfg config.Config, log *logging.Logger) *Container {\n"
            "\trepo := db.NewStore(cfg)\n"
            "\t_ = storage.New(cfg)\n"
            "\tsvc := workflow.NewService(repo, log)\n"
            "\treturn &Container{\n"
            "\t\tApp:      app.New(log),\n"
            "\t\tRouter:   api.NewRouter(svc),\n"
            "\t\tWorkflow: svc,\n"
            "\t}\n"
            "}\n\n"
            "func (c *Container) Normalize(raw string) (string, error) {\n"
            "\treturn c.Workflow.Normalize(raw)\n"
            "}\n"
        ),
        "internal/app/app.go": (
            f'package app\n\nimport "{mod}/internal/logging"\n\n'
            "// App owns runtime lifecycle and graceful shutdown hooks.\n"
            "type App struct {\n\tlog *logging.Logger\n}\n\n"
            "func New(log *logging.Logger) *App {\n\treturn &App{log: log}\n}\n"
        ),
        "internal/api/router.go": (
            f"package api\n\nimport (\n"
            f'\t"{mod}/internal/api/handler"\n'
            f'\t"{mod}/internal/api/middleware"\n'
            f'\t"{mod}/internal/api/request"\n'
            f'\t"{mod}/internal/api/response"\n'
            f'\t"{mod}/internal/workflow"\n)\n\n'
            "type Router struct {\n"
            "\thandler *handler.LabelHandler\n"
            "}\n\n"
            "func NewRouter(svc *workflow.Service) *Router {\n"
            "\t_ = middleware.RequestIDHeader\n"
            "\treturn &Router{handler: handler.NewLabelHandler(svc)}\n"
            "}\n\n"
            "func (r *Router) HandleLabel(\n"
            "\treq request.LabelRequest,\n"
            ") response.LabelResponse {\n"
            "\treturn r.handler.Normalize(req)\n"
            "}\n"
        ),
        "internal/api/handler/handler.go": (
            f"package handler\n\nimport (\n"
            f'\t"{mod}/internal/api/request"\n'
            f'\t"{mod}/internal/api/response"\n'
            f'\t"{mod}/internal/workflow"\n)\n\n'
            "type LabelHandler struct {\n\tsvc *workflow.Service\n}\n\n"
            "func NewLabelHandler(svc *workflow.Service) *LabelHandler {\n"
            "\treturn &LabelHandler{svc: svc}\n}\n\n"
            "func (h *LabelHandler) Normalize(\n"
            "\treq request.LabelRequest,\n"
            ") response.LabelResponse {\n"
            "\tif err := req.Validate(); err != nil {\n"
            "\t\treturn response.LabelResponse{Error: err.Error()}\n"
            "\t}\n"
            "\tout, err := h.svc.Normalize(req.Label)\n"
            "\tif err != nil {\n"
            "\t\treturn response.LabelResponse{Error: err.Error()}\n"
            "\t}\n"
            "\treturn response.LabelResponse{Label: out}\n"
            "}\n"
        ),
        "internal/api/middleware/middleware.go": (
            f"package middleware\n\nimport (\n"
            f'\t"{mod}/internal/api/response"\n'
            f'\t"{mod}/internal/logging"\n)\n\n'
            'const RequestIDHeader = "X-Request-ID"\n\n'
            "func Health(log *logging.Logger) response.HealthResponse {\n"
            '\tif log != nil {\n\t\tlog.Info("healthz ok")\n\t}\n'
            '\treturn response.HealthResponse{Status: "ok"}\n'
            "}\n"
        ),
        "internal/api/request/request.go": (
            f'package request\n\nimport (\n\t"errors"\n\t"strings"\n\n'
            f'\t"{mod}/internal/api/response"\n)\n\n'
            "type LabelRequest struct {\n\tLabel string\n}\n\n"
            "func (r LabelRequest) Validate() error {\n"
            '\tif strings.TrimSpace(r.Label) == "" {\n'
            "\t\treturn errors.New(response.ErrEmptyLabel)\n"
            "\t}\n"
            "\treturn nil\n"
            "}\n"
        ),
        "internal/api/response/response.go": (
            "package response\n\n"
            'const ErrEmptyLabel = "empty label"\n\n'
            "type LabelResponse struct {\n"
            "\tLabel string\n"
            "\tError string\n"
            "}\n\n"
            "type HealthResponse struct {\n"
            "\tStatus string\n"
            "}\n"
        ),
        "internal/workflow/workflow.go": (
            f"package workflow\n\nimport (\n"
            f'\t"{mod}/internal/domain"\n'
            f'\t"{mod}/internal/logging"\n)\n\n'
            "// LabelStore is a consumer-side port implemented by internal/db.\n"
            "type LabelStore interface {\n"
            "\tSave(label domain.Label) error\n"
            "}\n\n"
            "type Service struct {\n"
            "\tstore LabelStore\n"
            "\tlog   *logging.Logger\n"
            "}\n\n"
            "func NewService(store LabelStore, log *logging.Logger) *Service {\n"
            "\treturn &Service{store: store, log: log}\n"
            "}\n\n"
            "func (s *Service) Normalize(raw string) (string, error) {\n"
            "\tlbl, err := domain.NewLabel(raw)\n"
            "\tif err != nil {\n"
            '\t\treturn "", err\n'
            "\t}\n"
            "\tif err := s.store.Save(lbl); err != nil {\n"
            '\t\treturn "", err\n'
            "\t}\n"
            "\tif s.log != nil {\n"
            '\t\ts.log.Info("label normalized")\n'
            "\t}\n"
            "\treturn lbl.Value(), nil\n"
            "}\n"
        ),
        "internal/domain/model.go": (
            'package domain\n\nimport (\n\t"errors"\n\t"strings"\n)\n\n'
            "type Label struct {\n\tvalue string\n}\n\n"
            "func NewLabel(raw string) (Label, error) {\n"
            "\ttrimmed := strings.TrimSpace(raw)\n"
            '\tif trimmed == "" {\n'
            '\t\treturn Label{}, errors.New("empty label")\n'
            "\t}\n"
            "\treturn Label{value: trimmed}, nil\n"
            "}\n\n"
            "func (l Label) Value() string {\n\treturn l.value\n}\n"
        ),
        "internal/domain/model_test.go": (
            'package domain\n\nimport "testing"\n\n'
            "func TestNewLabel(t *testing.T) {\n"
            '\tlbl, err := NewLabel(" demo ")\n'
            '\tif err != nil || lbl.Value() != "demo" {\n'
            '\t\tt.Fatalf("unexpected label: %q, err=%v", lbl.Value(), err)\n'
            "\t}\n"
            '\tif _, err := NewLabel("   "); err == nil {\n'
            '\t\tt.Fatal("expected error for blank label")\n'
            "\t}\n"
            "}\n"
        ),
        "internal/db/db.go": (
            f'package db\n\nimport (\n\t"database/sql"\n\t"sync"\n\n'
            f'\t"{mod}/internal/config"\n\t"{mod}/internal/domain"\n)\n\n'
            "// Ensure database/sql remains exclusively owned by internal/db.\n"
            "var _ *sql.DB\n\n"
            "type Store struct {\n"
            "\tmu    sync.Mutex\n"
            "\titems []domain.Label\n"
            "}\n\n"
            "func NewStore(_ config.Config) *Store {\n\treturn &Store{}\n}\n\n"
            "func (s *Store) Save(label domain.Label) error {\n"
            "\ts.mu.Lock()\n\tdefer s.mu.Unlock()\n"
            "\ts.items = append(s.items, label)\n"
            "\treturn nil\n"
            "}\n"
        ),
        "internal/storage/storage.go": (
            f'package storage\n\nimport "{mod}/internal/config"\n\n'
            "type Store struct {\n\troot string\n}\n\n"
            "func New(cfg config.Config) *Store {\n"
            "\treturn &Store{root: cfg.DataDir}\n}\n"
        ),
        "internal/config/config.go": (
            "package config\n\n"
            "type Config struct {\n\tDataDir string\n}\n\n"
            'func Default() Config {\n\treturn Config{DataDir: "."}\n}\n'
        ),
        "internal/logging/logging.go": (
            f'package logging\n\nimport (\n\t"log"\n\n\t"{mod}/internal/config"\n)\n\n'
            "type Logger struct{}\n\n"
            "func New(_ config.Config) *Logger {\n\treturn &Logger{}\n}\n\n"
            "func (*Logger) Info(_ string)  {}\n"
            "func (*Logger) Error(m string) { log.Print(m) }\n"
        ),
        "verification/tests/architecture/dag_test.go": render_dag_test(mod, app_name),
        "README.md": (
            f"# {app_name}\n\n"
            "Go 最小分层骨架（示例链为标签去空白，按实际业务替换）。\n\n"
            "```bash\n"
            f'go run ./cmd/{app_name} " demo "\n'
            "make verify\n"
            "```\n"
        ),
        "AGENTS.md": (
            f"# {app_name} 工程约束\n\n"
            f"- 入口收敛：`cmd/{app_name}/main.go`、`internal/cli/command.go`、"
            "`internal/bootstrap/bootstrap.go`、`internal/app/app.go` "
            "各保留唯一生产 `.go` 文件。\n"
            "- 分层与门禁：新增包须同步登记 "
            "`verification/tests/architecture/dag_test.go`，"
            "数据库驱动仅限 `internal/db` 单点导入，"
            "`internal/domain` 零网络/DB 依赖。\n"
            "- 交付前执行 `make verify`（含 `gofmt`、`go vet`、"
            "`go test ./...` 与架构 DAG 门禁）。\n"
            "- 接入本地 Plan/Session 协作时使用 "
            "`engineering-workspace/scripts/init_workspace.py --profile general`。\n"
        ),
    }
    if with_http:
        files["internal/api/server.go"] = (
            f'package api\n\nimport (\n\t"encoding/json"\n\t"net/http"\n\n'
            f'\t"{mod}/internal/api/request"\n)\n\n'
            "func (r *Router) HTTPHandler() http.Handler {\n"
            "\tmux := http.NewServeMux()\n"
            '\tmux.HandleFunc("/healthz", '
            "func(w http.ResponseWriter, _ *http.Request) {\n"
            '\t\tw.Header().Set("Content-Type", "application/json")\n'
            '\t\t_, _ = w.Write([]byte(`{"status":"ok"}`))\n'
            "\t})\n"
            '\tmux.HandleFunc("/label", '
            "func(w http.ResponseWriter, req *http.Request) {\n"
            '\t\tlabel := req.URL.Query().Get("label")\n'
            "\t\tresp := r.HandleLabel(request.LabelRequest{Label: label})\n"
            '\t\tw.Header().Set("Content-Type", "application/json")\n'
            '\t\tif resp.Error != "" {\n'
            "\t\t\tw.WriteHeader(http.StatusBadRequest)\n"
            "\t\t}\n"
            "\t\t_ = json.NewEncoder(w).Encode(resp)\n"
            "\t})\n"
            "\treturn mux\n"
            "}\n"
        )
    return files


def write_files(root, files, dry_run):
    summary = {"target": str(root), "add": [], "keep": [], "conflict": []}
    for rel, content in sorted(files.items()):
        path = root / rel
        data = content.encode("utf-8")
        if not path.exists():
            summary["add"].append(rel)
        elif path.is_file() and path.read_bytes() == data:
            summary["keep"].append(rel)
        else:
            summary["conflict"].append(rel)
    print(json.dumps(summary, ensure_ascii=False))
    if summary["conflict"]:
        raise SystemExit("conflict: inspect existing files before initializing")
    if dry_run:
        return
    root.mkdir(parents=True, exist_ok=True)
    for rel in summary["add"]:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "wb") as handle:
            handle.write(files[rel].encode("utf-8"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", required=True, type=Path)
    p.add_argument("--module", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--go", dest="go_version", default="1.24.0")
    p.add_argument("--with-http", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,40}", args.name):
        p.error("invalid --name")
    if not re.fullmatch(r"[a-zA-Z0-9._/-]+", args.module) or ".." in args.module:
        p.error("invalid --module")
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", args.go_version):
        p.error("invalid --go version")
    root = safe(args.target)
    if root.is_relative_to(BASE) or BASE.is_relative_to(root):
        p.error("target overlaps skill")
    if root.exists() and any(root.iterdir()) and not (root / "go.mod").is_file():
        p.error("target directory must be empty for initial Go scaffold")
    files = build_files(args.module, args.name, args.go_version, args.with_http)
    write_files(root, files, args.dry_run)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
