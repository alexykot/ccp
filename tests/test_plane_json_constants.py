"""ADR-0043 D9, SPEC §29.3: the tuning keys a product would not change are constants in code (a value a product
still sets applies, with a warning, until it deletes the key), and four defaults changed so a product works
without setting them: estimates start by themselves, ADRs are shaped from the adoption point, the product's
`docs/delivery/WORKERS.md` is the prompt fragment, and the lead's expected model follows `models.lead`."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from typing import Any
from unittest import mock

from ccp import architect, board, config, drill, estimate, forecast, health, init, prompt, tasklog, usage, wt
from tests.helpers import PLANE_ROOT, Product
from tests.ledger_helpers import advice_row as row
from tests.board_seats_fixture import SeatsBase, req
from tests.toolkit_fixture import ToolkitFixture
from tests.upgrade_fixture import UpgradeFixture

SCHEMA = json.loads((PLANE_ROOT / "contracts/plane_config.schema.json").read_text())

# Every key that became a constant, by block: the keys a product would not change.
CONSTANTS = {
    "task_log": ("required", "refs_any"),
    "worktrees": ("dir",),
}
# The constants no bound product set, which ended as removed keys (0361): each keeps its constant in its block's dict.
ENDED = {
    "task_log": ("dir", "sections", "kinds", "reviews_dir", "max_checks", "soft_words", "index"),
    "package_docs": ("doc_name", "size_ratio", "banned_headings", "path_ref_suffixes", "no_delivery_ids"),
    "workers": ("small_estimate_minutes",),
    "adr": ("statuses", "transitions"),
    "review_points": ("file",),
    "estimate": ("k", "path_suffixes", "calibration"),
    # 0362
    "env": ("timeout_seconds",),
    "auth_check": ("timeout_seconds",),
    "gate": ("shell_limit_seconds", "cut_line_seconds"),
    "health": ("small_task_lines", "slowest_modules", "suite_trend_runs"),
    "suite.summary": ("ran_re", "cached_re", "cached_tests_re", "tail_lines", "max_chars"),
    "suite": ("log_keep_days", "roles"),
    "mutate": ("timeout_seconds",),
    "notify": ("timeout_seconds",),
    # 0363
    "telemetry": ("session_park_pct", "session_wake_arm_pct", "session_wake_margin_s"),
    "parallel": ("session_ceiling_pct",),
    "usage.advice": ("cache_5m_share", "context_tokens", "coordination_share"),
    # 0364
    "architect": ("max_days", "drift_ratio", "grace_tasks", "triage_grace_tasks", "refactor_in_scope",
                  "call_timeout_minutes"),
    "board": ("refresh_minutes",),
}
# Removed keys with no constant left in a dict: nothing reads them.
PLAIN_REMOVED = ("prompts.keep_body", "prompts.audit_keep_days", "telemetry.windows", "telemetry.design_seat",
                 "usage.advice.window_hours")
# The default each of these keys had before it became a constant (read from the code at the merge base): a constant
# moves the value into code and must not change it.
WAS = {
    "task_log.dir": "docs/delivery",
    # 0338: a feature task cites spec_refs or adr_refs, so neither key is required (operator, 2026-11-24)
    "task_log.required": ["task_id", "title", "status", "depends_on", "created", "updated"],
    "task_log.refs_any": ["spec_refs", "adr_refs"],  # 0338: was ["spec_refs"] (operator, 2026-11-24)
    "task_log.sections": ["Intent", "Context (not checked)", "Scope", "dod_checks", "Implementation notes",
                          "Verification notes"],
    "task_log.kinds": {"feature": {}, "refactor": {"refs_any": ["rule_refs", "review_refs"],
                                                   "forbid": ["spec_refs", "adr_refs"]}},
    "task_log.reviews_dir": "reviews", "task_log.max_checks": 6,
    "task_log.soft_words": ["should", "may", "might", "as appropriate", "gracefully", "robust", "robustly"],
    "task_log.index": True,
    "package_docs.doc_name": ".claude.md", "package_docs.size_ratio": 0.5,
    "package_docs.banned_headings": ["future", "planned", "next steps", "roadmap", "todo"],
    "package_docs.path_ref_suffixes": [".py", ".sql", ".json", ".md", ".sh"], "package_docs.no_delivery_ids": True,
    "architect.max_days": 14, "architect.drift_ratio": 1.5, "architect.grace_tasks": 1,
    "architect.triage_grace_tasks": 2, "architect.refactor_in_scope": "deps", "architect.call_timeout_minutes": 45,
    "worktrees.dir": ".plane-runtime",  # was null: ADR-0043 D9 names this default, and init wrote it
    "env.timeout_seconds": 600, "auth_check.timeout_seconds": 60, "board.refresh_minutes": 5,
    "gate.shell_limit_seconds": 600, "gate.cut_line_seconds": None,
    "health.small_task_lines": 100, "health.slowest_modules": 5, "health.suite_trend_runs": 10,
    "usage.advice.cache_5m_share": 0.5, "usage.advice.context_tokens": 300000,
    "usage.advice.coordination_share": 0.4,
    "telemetry.session_park_pct": 95, "telemetry.session_wake_arm_pct": 50, "telemetry.session_wake_margin_s": 180,
    "parallel.session_ceiling_pct": 60,
    "workers.small_estimate_minutes": 30,
    "suite.summary.ran_re": [], "suite.summary.cached_re": [], "suite.summary.cached_tests_re": [],
    "suite.summary.tail_lines": 40, "suite.summary.max_chars": 40000,
    "suite.log_keep_days": 14, "suite.roles": {"full": "full", "gate": "gate", "part": "part"},
    "adr.statuses": ["proposed", "accepted", "in-progress", "implemented", "rejected", "superseded", "withdrawn",
                     "retired"],
    "adr.transitions": {"proposed": ["accepted", "rejected", "withdrawn"], "accepted": ["superseded", "retired"],
                        "in-progress": ["accepted", "superseded", "retired"],
                        "implemented": ["superseded", "retired"]},
    "review_points.file": "docs/delivery/review-points.yaml",
    "estimate.k": 6, "estimate.path_suffixes": None, "estimate.calibration": {"half_life": 40, "min_pairs": 8, "k": None},
    "mutate.timeout_seconds": 600, "notify.timeout_seconds": 30,
}
KEPT = (("adr", "strict"), ("verify", "skip_review_after_clean"), ("estimate", "auto"), ("architect", "shape_adrs"),
        ("prompts", "fragment"), ("suite", "lanes"), ("architect", "rules_max_lines"), ("architect", "notes_due"),
        ("architect", "max_new_tasks"), ("task_log", "dry_run"), ("docs", "workers"))


def load(plane: dict[str, Any], files: dict[str, str] | None = None) -> tuple[config.Config, str]:
    """The config of a temp product whose plane.json is `plane`, and what loading it wrote to stderr."""
    p = Product({"project_id": "demo", "language": "none", **plane}, bare=True)
    try:
        for rel, text in (files or {}).items():
            p.write(rel, text)
        err = io.StringIO()
        with redirect_stderr(err):
            config._WARNED.clear()
            return config.load(p.root), err.getvalue()
    finally:
        p.cleanup()


def defaults_of(block: str) -> dict[str, Any]:
    """The defaults dict that holds a block's keys: a nested block's (`suite.summary`, `usage.advice`) is its own."""
    if block == "suite.summary":
        return config.SUITE_SUMMARY_DEFAULTS
    node: Any = config.BLOCK_DEFAULTS
    for part in block.split("."):
        node = node[part]
    return node


def schema_prop(key: str) -> dict[str, Any]:
    node: Any = {"properties": SCHEMA["properties"]}
    for part in key.split("."):
        node = node["properties"][part]
    return node


class TheConstants(unittest.TestCase):
    def keys(self):
        return [f"{block}.{key}" for block, ks in CONSTANTS.items() for key in ks]

    def test_each_key_is_a_constant_in_the_registry_and_deprecated_in_the_schema(self):
        for key in self.keys():
            with self.subTest(key=key):
                self.assertEqual(config.KEY_OUTCOMES[key].kind, config.CONSTANT)
                prop = schema_prop(key)
                self.assertIs(prop.get("deprecated"), True)
                self.assertTrue(prop["description"].startswith("Constant"), prop["description"])

    def test_no_other_key_is_a_constant(self):
        got = {k for k, o in config.KEY_OUTCOMES.items() if o.kind == config.CONSTANT}
        self.assertEqual(got, set(self.keys()))

    def test_the_settings_a_product_keeps_are_no_constants(self):
        for block, key in KEPT:
            with self.subTest(key=f"{block}.{key}"):
                self.assertNotIn(f"{block}.{key}", config.KEY_OUTCOMES)
                self.assertIsNot(schema_prop(f"{block}.{key}").get("deprecated"), True)

    def test_a_constant_is_the_default_the_key_had(self):
        ended = [f"{block}.{key}" for block, ks in ENDED.items() for key in ks]
        self.assertEqual(set(WAS), set(self.keys()) | set(ended))
        for key in self.keys():
            with self.subTest(key=key):
                self.assertEqual(config.KEY_OUTCOMES[key].value, WAS[key])
        for key in self.keys():
            o = config.KEY_OUTCOMES[key]
            *path, name = key.split(".")
            node: Any = config.BLOCK_DEFAULTS
            for part in path:
                node = node[part]
            with self.subTest(key=key):
                self.assertEqual(o.value, node[name])

    def test_unset_a_product_hears_nothing_and_the_blocks_hold_the_constants(self):
        cfg, err = load({})
        self.assertEqual((err, cfg.key_notes), ("", ()))
        self.assertEqual((cfg.gate["shell_limit_seconds"], cfg.docs["workers"], cfg.architect["max_days"]),
                         (600, None, 14))
        self.assertEqual(cfg.task_log["dir"], "docs/delivery")

    def test_a_value_other_than_the_constant_applies_with_one_warning_naming_the_key_and_the_constant(self):
        cfg, err = load({"worktrees": {"dir": "/elsewhere"}})
        self.assertEqual(cfg.worktrees["dir"], "/elsewhere")
        self.assertEqual(err.count("worktrees.dir"), 1, err)
        self.assertIn("is a constant in code ('.plane-runtime')", err)
        self.assertIn("the value '/elsewhere' set here still applies", err)

    def test_a_value_equal_to_the_constant_warns_that_the_key_can_go(self):
        cfg, err = load({"task_log": {"refs_any": ["spec_refs", "adr_refs"]}})
        self.assertEqual(cfg.task_log["refs_any"], ["spec_refs", "adr_refs"])
        self.assertIn("task_log.refs_any is a constant in code (['spec_refs', 'adr_refs']) and is set to that value: "
                      "delete it", err)

    def test_an_invalid_value_is_still_refused(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(config.ConfigError) as cm:
            load({"worktrees": {"dir": ""}})
        self.assertIn("worktrees.dir", str(cm.exception))


class EndedKeys(unittest.TestCase):
    """SPEC §29.3: a constant no bound product sets is ended as a removed key that names its constant; the block
    holds the constant its readers go on reading."""

    def ended(self):
        return [f"{block}.{key}" for block, ks in ENDED.items() for key in ks]

    def test_each_ended_key_is_removed_naming_its_constant_and_keeps_it_in_its_block(self):
        self.assertEqual(set(config.ENDED), set(self.ended()))
        in_constants = {f"{block}.{key}" for block, _, keys in config._CONSTANT_KEYS for key in keys}
        for key in [*self.ended(), *PLAIN_REMOVED]:
            with self.subTest(key=key):
                self.assertEqual(config.KEY_OUTCOMES[key].kind, config.REMOVED)
                self.assertNotIn(key, in_constants)
        for key in self.ended():
            block, name = key.rsplit(".", 1)
            defaults = defaults_of(block)
            with self.subTest(key=key):
                self.assertEqual(defaults[name], WAS[key])
                self.assertEqual(config.KEY_OUTCOMES[key].why, f"a constant in code, {WAS[key]!r}")
        for key in PLAIN_REMOVED:
            block, name = key.rsplit(".", 1)
            with self.subTest(key=key):
                self.assertNotIn(key, config.ENDED)
                self.assertNotIn(name, defaults_of(block))
                self.assertTrue(config.KEY_OUTCOMES[key].why)

    def test_an_ended_keys_schema_holds_only_default_deprecated_and_description(self):
        for key in [*config.ENDED, *PLAIN_REMOVED]:
            prop = schema_prop(key)
            with self.subTest(key=key):
                self.assertLessEqual(set(prop), {"default", "deprecated", "description"})
                self.assertIs(prop["deprecated"], True)
                self.assertTrue(prop["description"].startswith("Removed (SPEC §29.3)"), prop["description"])
        for key in config.ENDED:
            self.assertIn("default", schema_prop(key), key)
            self.assertEqual(schema_prop(key)["default"], WAS[key], key)
            self.assertIn("A constant in code", schema_prop(key)["description"], key)
        for key in PLAIN_REMOVED:
            self.assertNotIn("default", schema_prop(key), key)

    SUITE_GATE_HEALTH_TIMEOUT = ("suite.roles", "suite.log_keep_days", "suite.summary.ran_re", "suite.summary.cached_re",
                                 "suite.summary.cached_tests_re", "suite.summary.tail_lines",
                                 "suite.summary.max_chars", "gate.shell_limit_seconds", "gate.cut_line_seconds",
                                 "health.small_task_lines", "health.slowest_modules", "health.suite_trend_runs",
                                 "env.timeout_seconds", "auth_check.timeout_seconds", "mutate.timeout_seconds",
                                 "notify.timeout_seconds")

    def test_the_suite_gate_health_and_timeout_keys_are_ended(self):
        self.assertEqual(len(self.SUITE_GATE_HEALTH_TIMEOUT), 16)
        for key in self.SUITE_GATE_HEALTH_TIMEOUT:
            with self.subTest(key=key):
                self.assertEqual(config.KEY_OUTCOMES[key].kind, config.REMOVED)
                self.assertIn(key, config.ENDED)
                self.assertNotEqual(config.KEY_OUTCOMES[key].kind, config.CONSTANT)

    ARCHITECT_BOARD = ("architect.max_days", "architect.drift_ratio", "architect.grace_tasks",
                       "architect.triage_grace_tasks", "architect.refactor_in_scope",
                       "architect.call_timeout_minutes", "board.refresh_minutes")

    def test_the_architect_and_board_keys_are_ended(self):
        self.assertEqual(len(self.ARCHITECT_BOARD), 7)
        for key in self.ARCHITECT_BOARD:
            with self.subTest(key=key):
                self.assertEqual(config.KEY_OUTCOMES[key].kind, config.REMOVED)
                self.assertIn(key, config.ENDED)
                self.assertNotEqual(config.KEY_OUTCOMES[key].kind, config.CONSTANT)

    def test_a_value_set_for_one_of_the_architect_and_board_keys_is_ignored_and_the_blocks_keep_the_constants(self):
        cfg, err = load({"architect": {"max_days": 3, "drift_ratio": 9, "grace_tasks": 0, "triage_grace_tasks": 0,
                                       "refactor_in_scope": True, "call_timeout_minutes": 1},
                         "board": {"refresh_minutes": 9}})
        self.assertEqual((cfg.architect["max_days"], cfg.architect["drift_ratio"], cfg.architect["grace_tasks"],
                          cfg.architect["triage_grace_tasks"], cfg.architect["refactor_in_scope"],
                          cfg.architect["call_timeout_minutes"], cfg.board["refresh_minutes"]),
                         (14, 1.5, 1, 2, "deps", 45, 5))
        for key in self.ARCHITECT_BOARD:
            self.assertIn(f"{key} is removed and ignored: a constant in code", err)
        self.assertNotIn("unknown key", err)

    def test_a_value_the_checks_once_refused_is_ignored_with_the_same_warning(self):
        cfg, err = load({"architect": {"max_days": 0, "drift_ratio": -1, "refactor_in_scope": "never",
                                       "call_timeout_minutes": "x"}, "board": {"refresh_minutes": 0}})
        self.assertEqual((cfg.architect["max_days"], cfg.architect["drift_ratio"],
                          cfg.architect["refactor_in_scope"], cfg.board["refresh_minutes"]), (14, 1.5, "deps", 5))
        self.assertIn("architect.max_days is removed and ignored", err)

    ALLOWANCE_PARALLEL_ADVICE = ("telemetry.session_park_pct", "telemetry.session_wake_arm_pct",
                                 "telemetry.session_wake_margin_s", "telemetry.windows", "telemetry.design_seat",
                                 "parallel.session_ceiling_pct", "usage.advice.cache_5m_share",
                                 "usage.advice.context_tokens", "usage.advice.coordination_share",
                                 "usage.advice.window_hours")

    def test_the_allowance_parallel_and_advice_keys_are_ended(self):
        self.assertEqual(len(self.ALLOWANCE_PARALLEL_ADVICE), 10)
        for key in self.ALLOWANCE_PARALLEL_ADVICE:
            with self.subTest(key=key):
                self.assertEqual(config.KEY_OUTCOMES[key].kind, config.REMOVED)
                self.assertNotEqual(config.KEY_OUTCOMES[key].kind, config.CONSTANT)

    def test_a_value_set_for_one_of_those_is_ignored_with_a_warning_and_the_blocks_keep_the_constants(self):
        cfg, err = load({"telemetry": {"session_park_pct": 80, "session_wake_arm_pct": 10,
                                       "session_wake_margin_s": 5, "windows": {"hour": {"kind": "session"}},
                                       "design_seat": {"model": "sonnet"}},
                         "parallel": {"session_ceiling_pct": 30},
                         "usage": {"advice": {"cache_5m_share": 0.1, "context_tokens": 5, "coordination_share": 0.9,
                                              "window_hours": 6}}})
        self.assertEqual((cfg.telemetry["session_park_pct"], cfg.telemetry["session_wake_arm_pct"],
                          cfg.telemetry["session_wake_margin_s"], cfg.parallel["session_ceiling_pct"]),
                         (95, 50, 180, 60))
        self.assertEqual(cfg.usage["advice"], {"cache_5m_share": 0.5, "context_tokens": 300000,
                                               "coordination_share": 0.4})
        self.assertNotIn("windows", cfg.telemetry)
        self.assertNotIn("design_seat", cfg.telemetry)
        for key in self.ALLOWANCE_PARALLEL_ADVICE:
            self.assertIn(f"{key} is removed and ignored", err)
        self.assertIn("a constant in code, 95", err)
        self.assertIn("the advice reads every request, or those since `--since` (§24.6)", err)
        self.assertNotIn("unknown key", err)
        self.assertEqual(usage.account(cfg)["park_pct"], 95.0)
        self.assertEqual(sorted(usage.account(cfg)["windows"]), ["five_hour", "seven_day"])

    def test_a_value_set_for_one_of_them_is_ignored_with_a_warning_and_the_block_keeps_the_constant(self):
        cfg, err = load({"gate": {"shell_limit_seconds": 99}, "suite": {"roles": {"gate": "g", "bogus": 1}, "log_keep_days": 1,
                                                                        "summary": {"tail_lines": 5}},
                         "health": {"small_task_lines": 7}, "notify": {"timeout_seconds": 3}})
        self.assertEqual((cfg.gate["shell_limit_seconds"], cfg.suite["roles"]["gate"], cfg.suite["log_keep_days"],
                          cfg.health["small_task_lines"], cfg.notify["timeout_seconds"]), (600, "gate", 14, 100, 30))
        self.assertNotIn("tail_lines", cfg.suite["summary"])
        for key in ("gate.shell_limit_seconds", "suite.roles", "suite.log_keep_days", "suite.summary.tail_lines",
                    "health.small_task_lines", "notify.timeout_seconds"):
            self.assertIn(f"{key} is removed and ignored: a constant in code", err)
        self.assertNotIn("unknown key", err)

    def test_a_summary_that_is_not_an_object_names_only_the_keys_a_product_may_set(self):
        with self.assertRaises(config.ConfigError) as raised:
            load({"suite": {"summary": "x"}})
        msg = str(raised.exception)
        self.assertIn("suite.summary must be an object of failed_re", msg)
        for ended in ("ran_re", "cached_re", "cached_tests_re", "tail_lines", "max_chars"):
            self.assertNotIn(ended, msg)


class TheSettingsAgain(unittest.TestCase):
    """The five keys a product sets as ordinary settings again (operator, 2026-11-24): each keeps the default it had
    as a constant, and a value set applies with no warning."""

    # each key's default, as it had it while a constant (WAS at the merge base)
    DEFAULTS = {"architect.rules_max_lines": 150, "architect.notes_due": 3, "architect.max_new_tasks": 5,
                "task_log.dry_run": False, "docs.workers": None}
    SET = {"architect.rules_max_lines": 200, "architect.notes_due": 2, "architect.max_new_tasks": 3,
           "task_log.dry_run": True, "docs.workers": 2}

    def test_the_five_keys_are_settings_with_their_old_defaults(self):
        for key, was in self.DEFAULTS.items():
            block, name = key.split(".")
            with self.subTest(key=key):
                self.assertNotIn(key, config.KEY_OUTCOMES)
                prop = schema_prop(key)
                self.assertIsNot(prop.get("deprecated"), True)
                self.assertFalse(prop["description"].startswith("Constant"), prop["description"])
                self.assertEqual(config.BLOCK_DEFAULTS[block][name], was)
                self.assertEqual(prop["default"], was)

    def test_a_value_set_loads_with_no_warning_and_applies(self):
        plane: dict[str, Any] = {}
        for key, value in self.SET.items():
            block, name = key.split(".")
            plane.setdefault(block, {})[name] = value
        cfg, err = load(plane)
        self.assertEqual((err, cfg.key_notes), ("", ()))
        self.assertEqual(config.key_outcomes_set(plane), [])
        for key, value in self.SET.items():
            block, name = key.split(".")
            with self.subTest(key=key):
                self.assertEqual(getattr(cfg, block)[name], value)


class TheUpgradeStatus(UpgradeFixture, unittest.TestCase):
    def test_a_constant_set_to_another_value_is_listed_and_one_set_to_the_constant_is_not(self):
        self.product_json(language="none", worktrees={"dir": "/elsewhere"},
                          task_log={"refs_any": ["spec_refs", "adr_refs"], "required": ["task_id"]})
        code, body, err = self.ccp("upgrade", "status")
        self.assertEqual(code, 0, err)
        step = next(s for s in body["steps"] if s["task"] == "plane.json keys")
        listed = {k["key"]: k for k in step["keys"]}
        self.assertEqual(set(listed), {"worktrees.dir", "task_log.required"})
        self.assertEqual((listed["worktrees.dir"]["constant"], listed["worktrees.dir"]["set"]),
                         (".plane-runtime", "/elsewhere"))
        self.assertEqual(listed["worktrees.dir"]["outcome"], "constant")
        self.assertIn("delete `worktrees.dir`", step["change"])


class TheNewDefaults(unittest.TestCase):
    ADR = {"adr": {}}

    def test_the_four_defaults_hold_for_a_product_that_sets_none_of_them(self):
        cfg, err = load({**self.ADR, "models": {"lead": "opus"}}, {"docs/delivery/WORKERS.md": "rules\n"})
        self.assertEqual(err, "")
        self.assertEqual((cfg.estimate["auto"], cfg.prompts["fragment"], cfg.architect["shape_adrs"],
                          config.design_seat(cfg)["model"]),
                         (True, "docs/delivery/WORKERS.md", True, "opus"))

    def test_estimates_start_by_themselves_and_a_product_may_turn_that_off(self):
        self.assertIs(load({})[0].estimate["auto"], True)
        self.assertIs(load({"estimate": {"auto": False}})[0].estimate["auto"], False)
        self.assertIs(config.ESTIMATE_DEFAULTS["auto"], True)
        self.assertIs(schema_prop("estimate.auto")["default"], True)

    def test_adrs_are_shaped_whenever_the_product_has_an_adr_block(self):
        self.assertIs(load(self.ADR)[0].architect["shape_adrs"], True)
        self.assertIs(load({"adr": {"dir": "docs/adr"}, "architect": {"shape_from_task": "0001"}})[0]
                      .architect["shape_adrs"], True)
        self.assertIs(load({})[0].architect["shape_adrs"], False)

    def test_a_product_that_sets_shape_adrs_keeps_its_value(self):
        self.assertIs(load({**self.ADR, "architect": {"shape_adrs": False}})[0].architect["shape_adrs"], False)
        self.assertIs(load({"architect": {"shape_adrs": True}})[0].architect["shape_adrs"], True)

    def test_shape_adrs_with_no_adoption_point_loads_and_does_not_shape(self):
        for plane in (self.ADR, {**self.ADR, "architect": {"shape_adrs": True}}):
            with self.subTest(plane=plane):
                p = Product({"project_id": "demo", "language": "none", "suite": {"lanes": {"gate": ["true"]}}, **plane},
                            bare=True)
                self.addCleanup(p.cleanup)
                p.write("docs/delivery/tasks/0001-a.md", p.task("0001-a").read_text().replace(
                    'spec_refs: ["S1"]', 'spec_refs: ["S1"]\nadr_refs: ["0001 D1"]'))
                cfg = p.cfg
                self.assertIs(cfg.architect["shape_adrs"], True)
                self.assertIsNone(config.adoption_point(cfg))
                self.assertEqual(architect.shape_due(cfg, tasklog.load(cfg)), [])
                self.assertEqual([e for e in tasklog.check(cfg) if "shaping" in e], [])

    def test_from_the_adoption_point_an_unshaped_adr_is_still_refused(self):
        p = Product({"project_id": "demo", "language": "none", "adr": {}, "architect": {"shape_from_task": "0001"}},
                    bare=True)
        self.addCleanup(p.cleanup)
        p.write("docs/delivery/tasks/0001-a.md", p.task("0001-a").read_text().replace(
            'spec_refs: ["S1"]', 'spec_refs: ["S1"]\nadr_refs: ["0001 D1"]'))
        errs = tasklog.check(p.cfg)
        self.assertTrue(any("has no shaping record" in e for e in errs), errs)

    def test_the_products_workers_file_is_the_fragment_when_it_exists(self):
        p = Product({"project_id": "demo", "language": "none"}, bare=True)
        self.addCleanup(p.cleanup)
        p.write("docs/delivery/WORKERS.md", "the rules\n")
        self.assertEqual(p.cfg.prompts["fragment"], "docs/delivery/WORKERS.md")
        self.assertEqual(prompt.fragment(p.cfg), ("docs/delivery/WORKERS.md", "the rules"))
        self.assertIsNone(load({})[0].prompts["fragment"])
        self.assertEqual(prompt.fragment(load({})[0]), ("", ""))

    def test_a_fragment_the_product_names_wins_over_the_workers_file(self):
        cfg, _ = load({"prompts": {"fragment": "docs/RULES.md"}}, {"docs/delivery/WORKERS.md": "w\n"})
        self.assertEqual(cfg.prompts["fragment"], "docs/RULES.md")

    def test_the_leads_expected_model_follows_models_lead(self):
        for lead, want in ((None, "opus"), ("sonnet", "sonnet"), ("fable", "fable")):
            with self.subTest(lead=lead):
                cfg, _ = load({"models": {"lead": lead}} if lead else {})
                self.assertEqual(config.design_seat(cfg), {"model": want, "effort": None})

    def test_a_design_seat_the_product_still_sets_is_ignored_with_a_warning(self):
        cfg, err = load({"telemetry": {"design_seat": {"model": "sonnet", "effort": "high"}},
                         "models": {"lead": "opus"}})
        self.assertEqual(config.design_seat(cfg), {"model": "opus", "effort": None})
        self.assertIn("telemetry.design_seat is removed and ignored", err)

    def test_the_advice_compares_the_lead_with_models_lead(self):
        with tempfile.TemporaryDirectory() as d:
            q = Path(d)
            (q / "board").mkdir()
            req, span = row("l1", "lead", model="claude-opus-5-5")
            (q / "board" / "usage-requests.jsonl").write_text(json.dumps(req) + "\n")
            (q / "board" / "usage-spans.jsonl").write_text(json.dumps(span) + "\n")
            for lead, ran_on_it in (("opus", True), ("sonnet", False)):
                with self.subTest(lead=lead):
                    cfg, _ = load({"models": {"lead": lead}})
                    advice = usage.fold(q, None, config.design_seat(cfg))["advice"]
                    self.assertEqual(any("the design seat ran on" in x for x in advice), not ran_on_it, advice)


class TheWorktreesDirectory(unittest.TestCase):
    """`worktrees.dir` is a constant in code, `config.WORKTREES_DIR` (ADR-0043 D9): a product that names nothing has its
    worktrees there, and `ccp init` writes no key for it."""

    def product(self, **plane):
        p = Product({"project_id": "demo", "language": "none", **plane}, bare=True)
        self.addCleanup(p.cleanup)
        return p

    def test_unset_the_worktrees_go_under_the_constant_with_no_warning(self):
        cfg, err = load({})
        self.assertEqual((cfg.worktrees["dir"], err), (config.WORKTREES_DIR, ""))
        cfg = self.product().cfg
        self.assertEqual(wt.base_dir(cfg), (cfg.root / config.WORKTREES_DIR).resolve())

    def test_a_product_that_still_sets_the_constant_value_loads_with_no_warning(self):
        cfg, err = load({"worktrees": {"dir": config.WORKTREES_DIR}})
        self.assertEqual((cfg.worktrees["dir"], err), (config.WORKTREES_DIR, ""))
        self.assertEqual(config.key_outcomes_set({"worktrees": {"dir": config.WORKTREES_DIR}}), [])
        cfg, err = load({"worktrees": {"dir": ".other"}})
        self.assertEqual(cfg.worktrees["dir"], ".other")
        self.assertIn(f"worktrees.dir is a constant in code ('{config.WORKTREES_DIR}'); the value '.other' set here still applies", err)

    def test_only_that_key_is_quiet_at_its_own_value(self):
        self.assertEqual([k for k, o in config.KEY_OUTCOMES.items() if o.quiet_equal], ["worktrees.dir"])

    def test_a_different_value_applies_with_a_warning_and_null_is_no_worktrees(self):
        cfg, err = load({"worktrees": {"dir": "../trees"}})
        self.assertEqual(cfg.worktrees["dir"], "../trees")
        self.assertIn(f"worktrees.dir is a constant in code ('{config.WORKTREES_DIR}'); the value '../trees' set here still applies", err)
        cfg, err = load({"worktrees": {"dir": None}})
        self.assertIsNone(cfg.worktrees["dir"])
        self.assertIn("worktrees.dir is a constant in code", err)
        self.assertIsNone(wt.base_dir(self.product(worktrees={"dir": None}).cfg))

    def test_init_writes_no_key_for_it_and_ignores_the_constants_directory(self):
        self.assertNotIn("worktrees", json.loads(init.plane_json_text("demo", "scripts/gate.sh", True, "python", "0001")))
        self.assertEqual(init.WORKTREES_DIR, config.WORKTREES_DIR)
        self.assertEqual(config.WORKTREES_DIR, ".plane-runtime")
        self.assertEqual(schema_prop("worktrees.dir")["default"], config.WORKTREES_DIR)


class TheLeadsExpectedModelReaders(SeatsBase, ToolkitFixture, unittest.TestCase):
    """A product with `models.lead` on an alias other than the default, whose lead ran on opus: each reader of the
    lead's expected model reads `models.lead` (`config.design_seat`)."""

    PLANE_JSON = {**ToolkitFixture.PLANE_JSON, "models": {"lead": "sonnet"}}

    def setUp(self):
        super().setUp()
        self.requests(req("r1", 1, "claude-opus-5-5", "high"), spans=[{"request_id": "r1"}])

    def spy(self, *call):
        """What each `usage.fold` the call makes was given as the design seat."""
        with mock.patch.object(usage, "fold", wraps=usage.fold) as fold:
            call[0](*call[1:])
        self.assertTrue(fold.call_args_list)
        return [c.args[2] for c in fold.call_args_list]

    def test_the_seats_row_expects_models_lead_and_says_where_from(self):
        lead = self.rows(self.build())["design seat"]
        self.assertEqual(lead["expected"]["model"], "sonnet")
        self.assertEqual(lead["expected"]["source"], "docs/delivery/plane.json models.lead (advisory, §24.5)")
        self.assertEqual(lead["observed"]["model"], "claude-opus-5-5")
        self.assertTrue(any(m.startswith("model ") for m in lead["mismatch"]), lead["mismatch"])

    def test_the_board_advises_that_the_operator_expects_models_lead(self):
        advice = self.build()["usage"]["advice"]
        self.assertTrue(any("the design seat ran on claude-opus-5-5; the operator expects sonnet" in x for x in advice),
                        advice)

    def test_ccp_usage_advises_that_the_operator_expects_models_lead(self):
        code, body, out, err = self.ccp("usage", "--json", root=self.main)
        self.assertEqual(code, 0, out + err)
        self.assertTrue(any("the design seat ran on claude-opus-5-5; the operator expects sonnet" in x
                            for x in body["advice"]), body["advice"])

    def test_the_task_view_the_estimator_and_the_forecast_fold_the_usage_against_models_lead(self):
        cfg = config.load(self.main)
        want = {"model": "sonnet", "effort": None}
        self.assertEqual(self.spy(board.task_text, cfg, self.q, "0001"), [want])
        with mock.patch.object(health, "collect", return_value={"tasks": [{"task_id": "0001-first"}]}), \
                mock.patch.object(drill, "collect", return_value={}):  # a merged task to fold the usage for
            self.assertEqual(self.spy(estimate._live, cfg, self.q), [want])
        self.assertEqual(self.spy(forecast.run, cfg, self.q), [want])


if __name__ == "__main__":
    unittest.main()
