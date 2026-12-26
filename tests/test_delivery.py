"""Exercise the shipped installer and verifier in disposable consumer repositories."""

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


KIT = Path(__file__).resolve().parents[1]
SKILL = Path(".agents/skills/sdm")


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = dict(os.environ, GIT_AUTHOR_NAME="Tester", GIT_AUTHOR_EMAIL="test@example.invalid",
                        GIT_COMMITTER_NAME="Tester", GIT_COMMITTER_EMAIL="test@example.invalid")
        for key in ("SDM_BASE_SHA", "CI", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            self.env.pop(key, None)
        self.cmd("git", "init", "-q", "-b", "main")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "-qm", "baseline", "--allow-empty")
        self.base = self.cmd("git", "rev-parse", "HEAD").strip()
        self.cmd("git", "switch", "-qc", "feature/example")
        (self.root / "AGENTS.md").write_text("Project-owned instructions.\n")
        self.install()

    def cmd(self, *args, env=None, ok=True):
        run = subprocess.run(args, cwd=self.root, env=dict(self.env, **(env or {})),
                             text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if (run.returncode == 0) != ok:
            self.fail(f"{args} returned {run.returncode}:\n{run.stdout}")
        return run.stdout

    def install(self, *args):
        self.cmd("bash", str(KIT / "install.sh"), str(self.root), *args)

    def verify(self, ok=True, **env):
        return self.cmd("bash", str(SKILL / "scripts/verify.sh"), env=dict(CI="true", **env), ok=ok)

    def write(self, name, content, mode=0o644):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        path.chmod(mode)
        return path

    def commit_candidate(self, test="exit 0\n"):
        self.write("docs/work/example/plan.md", "# Example\n")
        self.write("test.sh", "#!/bin/sh\n" + test, 0o755)
        self.cmd("git", "add", ".")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "-qm", "fixture", "-m", "Next: check export")
        return self.cmd("git", "rev-parse", "HEAD").strip()

    def test_preflight_resume_preserves_unrelated_work_and_checks_guards(self):
        script = str(SKILL / "scripts/preflight.sh")
        sha = self.commit_candidate()
        self.write("notes", "local edits\n")
        self.cmd("git", "add", "notes")
        staged = self.cmd("git", "diff", "--cached")
        out = self.cmd("bash", script)
        self.assertIn(sha, out)
        self.assertIn("Next:    check export", out)
        self.assertIn("preserve", out)
        self.assertEqual(self.cmd("git", "diff", "--cached"), staged)
        (self.root / ".git/hooks/pre-commit").chmod(0o644)
        self.assertIn("guard hook 'pre-commit'", self.cmd("bash", script, ok=False))

    def test_local_verification_and_review_identify_the_same_candidate(self):
        # A second session fetched an upstream change, but local main is still behind.
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "upstream")
        upstream = self.cmd("git", "rev-parse", "HEAD").strip()
        self.cmd("git", "update-ref", "refs/remotes/origin/main", upstream)
        sha = self.commit_candidate()
        preflight = self.cmd("bash", str(SKILL / "scripts/preflight.sh"))
        evidence = self.cmd("bash", str(SKILL / "scripts/verify.sh"))
        target = self.cmd("bash", str(SKILL / "scripts/review-target.sh"))
        self.assertIn("(base: refs/remotes/origin/main)", preflight)
        self.assertIn("BASE_REF=refs/remotes/origin/main\n", target)
        self.assertIn(f"Commit:  {sha} on feature/example", evidence)
        self.assertIn(f"Diff scan: compared {upstream}..{sha}", evidence)
        self.assertIn(f"SHA={sha}\n", target)
        self.assertIn(f"BASE={upstream}\n", target)
        self.assertIn("SDM-VERIFY: PASS", evidence)

    def test_local_verification_rejects_untracked_output_and_ci_rejects_tracked_changes(self):
        self.commit_candidate("echo run > receipt\n")
        script = str(SKILL / "scripts/verify.sh")
        self.assertIn("working tree changed", self.cmd("bash", script, ok=False))
        self.assertIn("uncommitted changes", self.cmd("bash", script, ok=False))
        self.assertIn("SDM-VERIFY: PASS", self.verify())
        self.write("AGENTS.md", "local edits\n")
        self.assertIn("uncommitted changes", self.verify(ok=False))

    def test_review_does_not_invent_a_missing_plan(self):
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "no plan")
        self.write("docs/work/example/plan.md", "# Uncommitted\n")
        out = self.cmd("bash", str(SKILL / "scripts/review-target.sh"), ok=False)
        self.assertIn("committed plan", out)
        self.assertNotIn("SHA=", out)

    def test_small_change_from_branch_to_review_without_a_plan(self):
        scripts = SKILL / "scripts"
        # Put the installation and a real check on the base before starting the item.
        self.cmd("git", "switch", "-q", "main")
        self.write("test.sh", "#!/bin/sh\ngrep -q Login label\n", 0o755)
        self.write("label", "Submit\n")
        self.cmd("git", "add", ".")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "--no-verify", "-qm", "install")
        pre = str(scripts / "preflight.sh")
        verify = str(scripts / "verify.sh")
        review = str(scripts / "review-target.sh")
        self.assertIn("NOT READY", self.cmd("bash", pre, ok=False))
        self.cmd("git", "switch", "-qc", "fix/label")
        self.assertIn("plan.md", self.cmd("bash", pre, ok=False))
        self.cmd("git", "switch", "-qc", "small/label")
        self.assertIn("PREFLIGHT: OK", self.cmd("bash", pre))
        self.assertIn("no candidate", self.cmd("bash", verify, ok=False))
        self.write("label", "Login\n")
        self.assertIn("uncommitted changes", self.cmd("bash", verify, ok=False))
        self.cmd("git", "add", "label")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "-qm", "fix: clarify login label")
        sha = self.cmd("git", "rev-parse", "HEAD").strip()
        self.assertIn("fix: clarify login label", self.cmd("bash", pre))
        self.assertIn("SDM-VERIFY: PASS", self.cmd("bash", verify))
        self.assertFalse((self.root / "docs/work/label/plan.md").exists())
        self.cmd("git", "switch", "-q", "main")
        for args in ((), ("small/label",), (sha,)):
            target = self.cmd("bash", review, *args)
            self.assertIn(f"SHA={sha}\n", target)
            self.assertIn("PLAN=@commit\n", target)
            self.assertIn("TITLE=fix: clarify login label\n", target)
        self.assertEqual(self.cmd("git", "status", "--porcelain"), "")
        # If the item grows, the new plan takes precedence on the same branch.
        self.cmd("git", "switch", "-q", "small/label")
        self.write("docs/work/label/plan.md", "# Expand sign-in flow\n")
        self.cmd("git", "add", "docs/work/label/plan.md")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "-qm", "expand scope")
        self.assertIn("docs/work/label/plan.md", self.cmd("bash", pre))
        self.assertIn("PLAN=docs/work/label/plan.md", self.cmd("bash", review))

    def test_trusted_review_resolver_ignores_candidate_scripts(self):
        sha = self.commit_candidate()
        for name in ("review-target.sh", "base-ref.sh"):
            self.write(SKILL / "scripts" / name, "echo ran > unexpected\nexit 1\n")
        before = self.cmd("git", "status", "--porcelain")
        out = self.cmd("bash", str(KIT / SKILL / "scripts/review-target.sh"))
        self.assertIn(f"SHA={sha}\n", out)
        self.assertEqual(self.cmd("git", "status", "--porcelain"), before)
        self.assertFalse((self.root / "unexpected").exists())

    def test_tags_never_select_the_base_or_work_branch(self):
        sha = self.commit_candidate()
        self.cmd("git", "tag", "main", sha)
        self.cmd("git", "tag", "feature/example", self.base)
        preflight = self.cmd("bash", str(SKILL / "scripts/preflight.sh"))
        self.assertIn("feature/example   (base: refs/heads/main)", preflight)
        evidence = self.cmd("bash", str(SKILL / "scripts/verify.sh"))
        self.assertIn(f"Diff scan: compared {self.base}..{sha}", evidence)
        for args in ((), ("feature/example",), (sha,)):
            out = self.cmd("bash", str(SKILL / "scripts/review-target.sh"), *args)
            self.assertIn("BASE_REF=refs/heads/main\n", out)
            self.assertIn(f"BASE_TIP={self.base}\n", out)
            self.assertIn(f"SHA={sha}\n", out)
            self.assertNotIn("ambiguous", out)

    def test_main_guard_with_same_named_tag(self):
        sha = self.commit_candidate()
        self.cmd("git", "switch", "-q", "main")
        self.cmd("git", "tag", "main", sha)
        blocked = self.cmd("git", "-c", "commit.gpgsign=false", "commit", "-qm", "blocked",
                           "--allow-empty", ok=False)
        self.assertIn("no direct commits on main", blocked)
        self.assertEqual(self.cmd("git", "rev-parse", "HEAD").strip(), self.base)

    def test_remote_only_work_branch_wins_over_local_tag(self):
        old = self.commit_candidate()
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "new candidate")
        sha = self.cmd("git", "rev-parse", "HEAD").strip()
        self.cmd("git", "update-ref", "refs/remotes/origin/feature/example", sha)
        self.cmd("git", "branch", "-m", "feature/local")
        self.cmd("git", "tag", "feature/example", old)
        self.cmd("git", "tag", "tag-only", old)
        script = str(SKILL / "scripts/review-target.sh")
        for name in ("feature/example", "origin/feature/example", "refs/remotes/origin/feature/example",
                     sha, sha[:12], "HEAD"):
            self.assertIn(f"SHA={sha}\n", self.cmd("bash", script, name))
        self.assertIn("unknown branch or commit", self.cmd("bash", script, "tag-only", ok=False))

    def test_ignored_submodule_edits_before_and_during_checks(self):
        # Build a real local submodule without a network clone or changing Git transport settings.
        self.cmd("git", "init", "-q", "-b", "main", "lib")
        tracked = self.write("lib/value", "original\n")
        self.cmd("git", "-C", "lib", "add", "value")
        self.cmd("git", "-C", "lib", "-c", "commit.gpgsign=false", "commit", "-qm", "library")
        self.write(".gitmodules", '[submodule "lib"]\n\tpath = lib\n\turl = ./lib\n\tignore = dirty\n')
        self.commit_candidate("echo changed >> lib/value\n")
        script = str(SKILL / "scripts/verify.sh")
        for ci, ignore in (("", "dirty"), ("true", "all")):
            self.cmd("git", "config", "--local", "submodule.lib.ignore", ignore)
            tracked.write_text("existing edit\n")
            self.assertEqual(self.cmd("git", "status", "--porcelain"), "")
            self.assertIn("uncommitted changes", self.cmd("bash", script, env={"CI": ci}, ok=False))
            self.assertEqual(tracked.read_text(), "existing edit\n")
            tracked.write_text("original\n")
            out = self.cmd("bash", script, env={"CI": ci}, ok=False)
            self.assertIn("PASS  test", out)
            self.assertIn("working tree changed", out)
            self.assertIn("SDM-VERIFY: FAIL", out)

    def test_local_verification_rejects_worktree_edits_during_checks(self):
        sha = self.commit_candidate("echo changed >> AGENTS.md\n")
        evidence = self.cmd("bash", str(SKILL / "scripts/verify.sh"), ok=False)
        self.assertIn("PASS  test", evidence)
        self.assertIn("working tree", evidence)
        self.assertIn("SDM-VERIFY: FAIL", evidence)
        self.assertEqual(self.cmd("git", "rev-parse", "HEAD").strip(), sha)
        self.assertTrue((self.root / "AGENTS.md").read_text().endswith("changed\n"))

    def test_index_flags_cannot_hide_changes_from_verification(self):
        script = str(SKILL / "scripts/verify.sh")
        self.commit_candidate("git update-index --assume-unchanged AGENTS.md\necho changed >> AGENTS.md\n")
        out = self.cmd("bash", script, ok=False)
        self.assertIn("PASS  test", out)
        self.assertIn("assume-unchanged", out)
        self.assertIn("SDM-VERIFY: FAIL", out)
        self.assertEqual(self.cmd("git", "status", "--porcelain"), "")
        before = (self.root / "AGENTS.md").read_bytes()
        resume = self.cmd("bash", str(SKILL / "scripts/preflight.sh"), ok=False)
        self.assertIn("Tree:    unknown", resume)
        self.assertIn("assume-unchanged", resume)
        self.assertNotIn("PREFLIGHT: OK", resume)
        self.assertIn("assume-unchanged", self.verify(ok=False))
        self.assertTrue(self.cmd("git", "ls-files", "-v", "AGENTS.md").startswith("h "))
        self.cmd("git", "update-index", "--no-assume-unchanged", "AGENTS.md")
        self.cmd("git", "update-index", "--skip-worktree", "AGENTS.md")
        self.assertIn("skip-worktree", self.cmd("bash", script, ok=False))
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), before)

    def test_verification_rejects_commit_drift_even_in_ci(self):
        sha = self.commit_candidate("git -c commit.gpgsign=false commit -qm concurrent --allow-empty\n")
        evidence = self.verify(ok=False, SDM_BASE_SHA=self.base)
        self.assertNotEqual(self.cmd("git", "rev-parse", "HEAD").strip(), sha)
        self.assertIn(f"Commit:  {sha} on feature/example", evidence)
        self.assertIn(f"Diff scan: compared {self.base}..{sha}", evidence)
        self.assertIn("HEAD changed", evidence)
        self.assertIn("SDM-VERIFY: FAIL", evidence)

    def test_sparse_checkout_limits_evidence_without_blocking_visible_work(self):
        self.write("omitted/other.txt", "outside this item\n")
        self.commit_candidate()
        self.cmd("git", "sparse-checkout", "set", "--cone", ".agents", ".claude", ".codex", "docs")
        self.assertFalse((self.root / "omitted/other.txt").exists())
        pre = self.cmd("bash", str(SKILL / "scripts/preflight.sh"))
        self.assertIn("sparse", pre)
        self.assertIn("PREFLIGHT: OK", pre)
        check = str(SKILL / "scripts/verify.sh")
        result = self.cmd("bash", check, ok=False)
        self.assertIn("PASS  test", result)
        self.assertIn("sparse", result)
        self.assertIn("SDM-VERIFY: GAP", result)
        self.cmd("git", "update-index", "--assume-unchanged", "AGENTS.md")
        self.assertIn("assume-unchanged", self.cmd("bash", check, ok=False))
        self.assertFalse((self.root / "omitted/other.txt").exists())

    def test_verification_rejects_branch_switch_at_same_commit(self):
        sha = self.commit_candidate("git switch -qc feature/other\n")
        evidence = self.cmd("bash", str(SKILL / "scripts/verify.sh"), ok=False)
        self.assertEqual(self.cmd("git", "rev-parse", "HEAD").strip(), sha)
        self.assertIn("branch changed", evidence)
        self.assertIn("SDM-VERIFY: FAIL", evidence)

    def test_shell_suite_precedence_then_individual_scripts(self):
        self.write("tests/test_smoke test.sh", "#!/bin/sh\nexit 1\n", 0o755)
        self.write("scripts/test.sh", "#!/bin/sh\nprintf ran > receipt\n", 0o755)
        self.assertIn("SDM-VERIFY: PASS", self.verify())
        self.assertEqual((self.root / "receipt").read_text(), "ran")
        (self.root / "scripts/test.sh").unlink()
        self.assertIn("SDM-VERIFY: FAIL", self.verify(ok=False))
        self.write("tests/test_smoke test.sh", "#!/bin/sh\nexit 0\n", 0o755)
        self.assertIn("SDM-VERIFY: PASS", self.verify())

    @unittest.skipUnless(shutil.which("bats"), "Bats not installed")
    def test_bats_suite(self):
        for actual, ok in ((3, True), (4, False)):
            self.write("test/sums.bats", f'@test "sum" {{ [ "$((1+2))" -eq {actual} ]; }}\n')
            self.assertIn("bats test", self.verify(ok=ok))

    def test_missing_required_runner_fails_even_when_another_suite_passes(self):
        bin_dir = self.root / "available"
        bin_dir.mkdir()
        for tool in ("bash", "git", "mktemp", "grep", "tail", "date"):
            (bin_dir / tool).symlink_to(shutil.which(tool))
        self.write("tests/test_ok.sh", "#!/bin/sh\nexit 0\n", 0o755)
        self.write("tests/required.bats", '@test "required" { true; }\n')
        result = self.verify(ok=False, PATH=str(bin_dir))
        self.assertIn("PASS  test   ./tests/test_ok.sh", result)
        self.assertIn("FAIL  test   bats tests", result)

    def test_stdlib_suite_without_manifest_and_empty_collection(self):
        name = "tests/test_sum.py"
        for expected, ok in ((3, True), (4, False)):
            self.write(name, f"import unittest\nclass Totals(unittest.TestCase):\n"
                             f"    def test_sum(self): self.assertEqual(1 + 2, {expected})\n")
            self.assertIn("unittest-discover.py", self.verify(ok=ok, PYTHONDONTWRITEBYTECODE="1"))
        self.write(name, "def helper(): pass\n")
        self.assertIn("unittest collected no tests", self.verify(ok=False, PYTHONDONTWRITEBYTECODE="1"))
        (self.root / name).unlink()
        self.write("tests/__init__.py", "")
        self.write("tests/unit/__init__.py", "")
        self.write("tests/unit/values.py", "EXPECTED = 3\n")
        self.write("tests/unit/test_sum.py", "import unittest\nfrom .values import EXPECTED\n"
                   "class Totals(unittest.TestCase):\n    def test_sum(self): self.assertEqual(1 + 2, EXPECTED)\n")
        self.assertIn("SDM-VERIFY: PASS", self.verify(PYTHONDONTWRITEBYTECODE="1"))

    @unittest.skipUnless(importlib.util.find_spec("pytest"), "pytest not installed")
    def test_configured_pytest_without_packaging_manifest(self):
        self.write("pytest.ini", "[pytest]\n")
        for expected, ok in ((3, True), (4, False)):
            self.write("tests/test_sum.py", f"def test_sum(): assert 1 + 2 == {expected}\n")
            self.assertIn("-m pytest", self.verify(ok=ok, PYTHONDONTWRITEBYTECODE="1",
                                                   PYTEST_DISABLE_PLUGIN_AUTOLOAD="1"))

    @unittest.skipUnless(shutil.which("cargo"), "Cargo not installed")
    def test_cargo_suite(self):
        self.write("Cargo.toml", '[package]\nname = "sum"\nversion = "0.1.0"\nedition = "2021"\n')
        for expected, ok in ((3, True), (4, False)):
            self.write("src/lib.rs", f"#[test]\nfn sum() {{ assert_eq!(1 + 2, {expected}); }}\n")
            result = self.verify(ok=ok, CARGO_NET_OFFLINE="true")
            self.assertIn("cargo test", result)
            self.assertIn("cargo build", result)

    @unittest.skipUnless(shutil.which("go"), "Go not installed")
    def test_go_module_and_workspace_include_second_member(self):
        env = dict(GOTOOLCHAIN="local", GOPROXY="off", GOSUMDB="off",
                   GOCACHE=self.env.get("GOCACHE") or str(self.root / ".gocache"))
        self.write("go.mod", "module example.test/root\n\ngo 1.20\n")
        def suite(name, expected):
            self.write(name, 'package sum\nimport "testing"\nfunc TestSum(t *testing.T) {\n'
                             f'    if 1 + 2 != {expected} {{ t.Fatal("wrong sum") }}\n}}\n')
        suite("root_test.go", 3)
        self.assertIn("go test ./...", self.verify(GOWORK="off", **env))
        suite("root_test.go", 4)
        self.assertIn("wrong sum", self.verify(ok=False, GOWORK="off", **env))
        suite("root_test.go", 3)
        self.write("second member/go.mod", "module example.test/second\n\ngo 1.20\n")
        self.write("go.work", 'go 1.20\n\nuse (\n    .\n    "./second member"\n)\n')
        suite("second member/sum_test.go", 3)
        self.assertIn("go-workspace.sh test", self.verify(GOWORK="", **env))
        suite("second member/sum_test.go", 4)
        self.assertIn("wrong sum", self.verify(ok=False, GOWORK="", **env))
        (self.root / "go.mod").unlink()
        self.write("go.work", 'go 1.20\nuse "./second member"\n')
        suite("second member/sum_test.go", 3)
        self.assertIn("SDM-VERIFY: PASS", self.verify(GOWORK="", **env))
        with tempfile.TemporaryDirectory() as other:
            (Path(other) / "go.mod").write_text("module example.test/external\n\ngo 1.20\n")
            self.write("go.work", f'go 1.20\nuse "{Path(other).resolve()}"\n')
            self.assertIn("outside this checkout", self.verify(ok=False, GOWORK="", **env))

    def assert_codex_copy(self, root):
        entry = root / ".codex/agents/sdm-reviewer.toml"
        source = root / SKILL / "agents/sdm-reviewer.toml"
        self.assertFalse(entry.is_symlink())
        self.assertTrue(entry.is_file())
        self.assertEqual(entry.read_bytes().split(b"\n", 1)[1], source.read_bytes())

    def test_codex_reviewer_migration_refresh_and_local_edits(self):
        self.assert_codex_copy(KIT)
        entry = self.root / ".codex/agents/sdm-reviewer.toml"
        entry.unlink()
        entry.symlink_to("../../.agents/skills/sdm/agents/sdm-reviewer.toml")
        self.install("--update")
        self.assert_codex_copy(self.root)
        source = self.root / SKILL / "agents/sdm-reviewer.toml"
        source.write_text(source.read_text() + "\n# Next revision\n")
        self.cmd("bash", str(SKILL / "scripts/setup.sh"))
        self.assert_codex_copy(self.root)
        self.install("--update")
        self.assert_codex_copy(self.root)
        local = entry.read_text() + "\n# Project customization\n"
        entry.write_text(local)
        self.cmd("bash", str(KIT / "install.sh"), str(self.root), "--update", ok=False)
        self.assertEqual(entry.read_text(), local)
        entry.unlink()
        other = self.write("project-agent.toml", "project owned\n")
        entry.symlink_to(other)
        self.cmd("bash", str(KIT / "install.sh"), str(self.root), "--update", ok=False)
        self.assertEqual(entry.resolve(), other)
        self.assertEqual(other.read_text(), "project owned\n")

    def test_install_and_upgrade_preserve_consumer_settings(self):
        self.assertEqual((self.root / ".claude/skills/sdm").resolve(), self.root / SKILL)
        self.assertEqual((self.root / ".claude/agents/sdm-reviewer.md").resolve(),
                         self.root / SKILL / "agents/sdm-reviewer.md")
        self.assert_codex_copy(self.root)
        custom_agent = self.write(".claude/agents/helper.md", "---\nname: helper\ndescription: project agent\n---\n")
        custom_codex = self.write(".codex/agents/helper.toml",
                                  'name = "helper"\ndescription = "project agent"\ndeveloper_instructions = "help"\n')
        skill = self.root / SKILL / "SKILL.md"
        skill.write_text("old installed skill\n")
        reviewer = self.root / SKILL / "agents/sdm-reviewer.md"
        reviewer.write_text("old reviewer prompt\n")
        codex_reviewer = self.root / SKILL / "agents/sdm-reviewer.toml"
        codex_reviewer.write_text("old codex reviewer\n")
        # Simulate upgrading an older installation that had no reviewer symlinks yet and stale AGENTS.md rules.
        (self.root / ".claude/agents/sdm-reviewer.md").unlink()
        (self.root / ".codex/agents/sdm-reviewer.toml").unlink()
        (self.root / "AGENTS.md").write_text("Project-owned instructions.\n\n<!-- SDM:BEGIN -->\nold rules\n<!-- SDM:END -->\n")
        ci = self.root / ".github/workflows/sdm-verify.yml"
        ci.write_text("# project-owned workflow\n")
        for _ in range(2):
            self.install("--update")
        self.assertEqual(skill.read_bytes(), (KIT / SKILL / "SKILL.md").read_bytes())
        self.assertEqual(reviewer.read_bytes(), (KIT / SKILL / "agents/sdm-reviewer.md").read_bytes())
        self.assertEqual(codex_reviewer.read_bytes(), (KIT / SKILL / "agents/sdm-reviewer.toml").read_bytes())
        self.assertEqual((self.root / ".claude/agents/sdm-reviewer.md").resolve(), reviewer)
        self.assert_codex_copy(self.root)
        self.assertEqual(custom_agent.read_text(), "---\nname: helper\ndescription: project agent\n---\n")
        self.assertIn('name = "helper"', custom_codex.read_text())
        self.assertEqual(ci.read_text(), "# project-owned workflow\n")
        instructions = (self.root / "AGENTS.md").read_text()
        self.assertTrue(instructions.startswith("Project-owned instructions.\n"))
        self.assertEqual(instructions.count("<!-- SDM:BEGIN"), 1)
        self.assertIn("sdm-reviewer", instructions)
        self.assertIn("small/<id>", instructions)
        self.assertIn('fork_turns="none"', skill.read_text())
        self.assertIn("/clear", skill.read_text())
        self.assertEqual(instructions.split("<!-- SDM:BEGIN")[1],
                         (KIT / "template/AGENTS.md").read_text().split("<!-- SDM:BEGIN")[1])
        for rel in ("references/templates.md", "references/verification.md", "scripts/review-target.sh",
                    "scripts/check-index.sh"):
            self.assertEqual((self.root / SKILL / rel).read_bytes(), (KIT / SKILL / rel).read_bytes())
        self.assertEqual(self.cmd("git", "diff", "--cached", "--name-only"), "")

    def test_installed_reviewers_share_one_report_only_contract(self):
        codex = (self.root / ".codex/agents/sdm-reviewer.toml").read_text()
        shared = (self.root / ".claude/agents/sdm-reviewer.md").read_text()
        self.assertIn('sandbox_mode = "read-only"', codex)
        self.assertIn("tools: [Read, Bash]", shared.split("---")[1])
        prompt = shared.split("---", 2)[2].strip()
        self.assertEqual(codex.split("'''")[1].strip(), prompt)
        self.assertIn("PLAN=@commit", prompt)
        self.assertIn("in chat only", prompt)
        self.assertIn("references/verification.md", prompt)
        checklist = (self.root / SKILL / "references/verification.md").read_text().split("## Review\n")[1]
        for write_command in ("git worktree add", "git worktree remove", "gh pr comment"):
            self.assertNotIn(write_command, prompt + checklist)

    def test_empty_repo_install_commits_all_links_and_protects_existing_reviewer(self):
        with tempfile.TemporaryDirectory() as empty_dir:
            excludes = Path(empty_dir).resolve() / "global-ignore"
            excludes.write_text(".claude/\n.codex/\n")
            no_gpg = dict(
                GIT_CONFIG_COUNT="2",
                GIT_CONFIG_KEY_0="commit.gpgsign",
                GIT_CONFIG_VALUE_0="false",
                GIT_CONFIG_KEY_1="core.excludesFile",
                GIT_CONFIG_VALUE_1=str(excludes),
            )
            target = Path(empty_dir).resolve() / "fresh-app"
            out = self.cmd("bash", str(KIT / "install.sh"), str(target), env=no_gpg)
            self.assertIn("first commit created on main", out)
            self.assertEqual(
                subprocess.run(("git", "status", "--porcelain"), cwd=target, env=self.env,
                               text=True, check=True, stdout=subprocess.PIPE).stdout,
                "",
            )
            self.assertTrue((target / ".claude/skills/sdm").is_symlink())
            self.assertEqual((target / ".claude/agents/sdm-reviewer.md").resolve(),
                             target / SKILL / "agents/sdm-reviewer.md")
            self.assert_codex_copy(target)
            preflight = subprocess.run(("bash", str(SKILL / "scripts/preflight.sh")), cwd=target, env=self.env,
                                       text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertIn("no product code yet", preflight.stdout)
            self.assertIn("references/templates.md#bootstrap", preflight.stdout)

        # Refuse to clobber project-owned regular files at either reviewer path.
        no_gpg = dict(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="commit.gpgsign", GIT_CONFIG_VALUE_0="false")
        for rel in (".claude/agents/sdm-reviewer.md", ".codex/agents/sdm-reviewer.toml"):
            with tempfile.TemporaryDirectory() as custom_dir:
                target = Path(custom_dir).resolve()
                subprocess.run(("git", "init", "-q", "-b", "main"), cwd=target, env=self.env, check=True)
                conflict = target / rel
                conflict.parent.mkdir(parents=True)
                conflict.write_text("project-owned reviewer\n")
                failed = self.cmd("bash", str(KIT / "install.sh"), str(target), env=no_gpg, ok=False)
                self.assertIn(f"{rel} already exists", failed)
                self.assertEqual(conflict.read_text(), "project-owned reviewer\n")
                self.assertFalse(conflict.is_symlink())

    @unittest.skipUnless(shutil.which("codex"), "Codex CLI not installed")
    def test_codex_discovers_installed_reviewer_role(self):
        with tempfile.TemporaryDirectory() as codex_home:
            home = Path(codex_home).resolve()
            (home / "config.toml").write_text(f'[projects."{self.root}"]\ntrust_level = "trusted"\n')
            prompt_input = self.cmd("codex", "debug", "prompt-input", env=dict(CODEX_HOME=str(home)))
            self.assertIn("sdm-reviewer:", prompt_input)
            self.assertNotIn("Ignoring malformed agent role", prompt_input)

    def test_nested_swift_path_and_failure_propagation(self):
        # The stand-in validates the exact argv, including spaces and shell metacharacters.
        pkg = self.root / "Packages" / "Demo Kit; demo"
        pkg.mkdir(parents=True)
        (pkg / "Package.swift").touch()
        (self.root / "Demo.xcodeproj").mkdir()
        binary = self.root / "bin" / "swift"
        binary.parent.mkdir()
        binary.write_text('#!/bin/sh\n[ "$#" = 3 ] && [ "$1" = test ] && [ "$2" = --package-path ] && '
                          '[ "$3" = "Packages/Demo Kit; demo" ] && test -f "$3/pass"\n')
        binary.chmod(0o755)
        path = str(binary.parent) + os.pathsep + self.env["PATH"]
        self.assertIn("SDM-VERIFY: FAIL", self.verify(ok=False, PATH=path))
        (pkg / "pass").touch()
        evidence = self.verify(PATH=path)
        self.assertIn("SDM-VERIFY: PASS", evidence)
        self.assertIn("Xcode project detected", evidence)

    def test_ci_comparison_and_existing_makefile(self):
        (self.root / "Makefile").write_text("test:\n\t@test -f checked\n")
        self.assertIn("SDM-VERIFY: FAIL", self.verify(ok=False))
        (self.root / "checked").touch()
        self.cmd("git", "add", ".")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "-qm", "test entry and rules")
        self.assertIn("Diff scan: NOT RUN", self.verify())
        compared = self.verify(SDM_BASE_SHA=self.base)
        self.assertIn(f"Diff scan: compared {self.base}", compared)
        self.assertIn("referee/check config changed", compared)
        self.assertIn("SDM-VERIFY: PASS", compared)
        self.assertIn("SDM_BASE_SHA", self.verify(ok=False, SDM_BASE_SHA="0" * 40))

    def test_existing_unknown_runner_is_not_silently_accepted(self):
        (self.root / "custom-test.sh").write_text("exit 0\n")
        result = self.verify(ok=False, SDM_BASE_SHA=self.base)
        self.assertIn("no supported test entry point", result)
        self.assertIn("Diff scan: compared", result)
        self.assertIn("SDM-VERIFY: GAP", result)
        self.assertNotIn("SDM-VERIFY: PASS", result)
        self.write("Makefile", "lint:\n\t@exit 1\n")
        self.assertIn("SDM-VERIFY: FAIL", self.verify(ok=False))

    def test_makefile_without_test_keeps_project_checks_and_discovers_suite(self):
        self.write("Makefile", "lint:\n\t@true\n")
        self.write("test.sh", "#!/bin/sh\nexit 1\n", 0o755)
        result = self.verify(ok=False)
        self.assertIn("PASS  lint   make lint", result)
        self.assertIn("FAIL  test   ./test.sh", result)
        self.write("test.sh", "#!/bin/sh\nexit 0\n", 0o755)
        self.assertIn("SDM-VERIFY: PASS", self.verify())

    def test_make_variable_and_test_directory_do_not_hide_a_failing_suite(self):
        self.write("Makefile", "test := test/test_smoke.sh\nlint:\n\t@true\n")
        suite = self.write("test/test_smoke.sh", "#!/bin/sh\nexit 1\n", 0o755)
        result = self.verify(ok=False)
        self.assertIn("PASS  lint   make lint", result)
        self.assertIn("FAIL  test   ./test/test_smoke.sh", result)
        self.assertIn("SDM-VERIFY: FAIL", result)
        suite.unlink()
        self.assertIn("SDM-VERIFY: GAP", self.verify(ok=False))

    def test_review_target_resolves_sole_unmerged_branch_and_rejects_ambiguity(self):
        script = str(SKILL / "scripts/review-target.sh")
        # Commit the installed skill on main first, matching a real project after install.
        self.cmd("git", "switch", "-q", "main")
        self.cmd("git", "add", ".")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "--no-verify", "-qm", "chore: install sdm")
        base = self.cmd("git", "rev-parse", "HEAD").strip()
        self.cmd("git", "branch", "-qf", "feature/example", "main")
        self.cmd("git", "switch", "-q", "feature/example")

        self.assertIn("no unmerged work branch", self.cmd("bash", script, ok=False))

        self.write("docs/work/example/plan.md", "# 登录页改造\n")
        self.cmd("git", "add", ".")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "-qm", "docs: plan for example")
        example_sha = self.cmd("git", "rev-parse", "HEAD").strip()

        # Works both on the work branch and when HEAD is back on main.
        for checkout in ("feature/example", "main"):
            self.cmd("git", "switch", "-q", checkout)
            resolved = self.cmd("bash", script)
            self.assertIn("BRANCH=feature/example\n", resolved)
            self.assertIn(f"SHA={example_sha}\n", resolved)
            self.assertIn(f"BASE={base}\n", resolved)
            self.assertIn("PLAN=docs/work/example/plan.md\n", resolved)
            self.assertIn("TITLE=登录页改造\n", resolved)

        # Once merged into main, the old branch is ignored when a new work branch opens.
        self.cmd("git", "merge", "--no-ff", "-qm", "Merge feature/example", "feature/example")
        merged_main = self.cmd("git", "rev-parse", "HEAD").strip()
        self.cmd("git", "switch", "-qc", "fix/export")
        self.write("docs/work/export/plan.md", "# 修复导出表格\n")
        self.cmd("git", "add", ".")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "-qm", "docs: plan for export")
        export_sha = self.cmd("git", "rev-parse", "HEAD").strip()
        resolved = self.cmd("bash", script)
        self.assertIn("BRANCH=fix/export\n", resolved)
        self.assertIn(f"SHA={export_sha}\n", resolved)
        self.assertIn(f"BASE={merged_main}\n", resolved)

        # With two unmerged branches, bare review refuses to guess and surfaces plan titles.
        self.cmd("git", "switch", "-q", "main")
        self.cmd("git", "switch", "-qc", "feature/search")
        self.write("docs/work/search/plan.md", "# 搜索筛选\n")
        self.cmd("git", "add", ".")
        self.cmd("git", "-c", "commit.gpgsign=false", "commit", "-qm", "docs: plan for search")
        ambiguous = self.cmd("bash", script, ok=False)
        self.assertIn("multiple unmerged work branches", ambiguous)
        self.assertIn("fix/export — 修复导出表格", ambiguous)
        self.assertIn("feature/search — 搜索筛选 (checked out)", ambiguous)
        self.assertIn("BRANCH=fix/export\n", self.cmd("bash", script, "fix/export"))

