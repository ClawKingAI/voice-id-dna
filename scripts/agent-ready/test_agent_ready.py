#!/usr/bin/env python3
"""Tests for the agent-ready checker, converter and installer."""
import contextlib, io, json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE=Path(os.environ["AGENT_READY_KIT"]).resolve() if os.environ.get("AGENT_READY_KIT") else Path(__file__).resolve().parent
KIT=HERE if (HERE/"template/agent-ready.json").exists() else None
SCRIPTS=(KIT/"template/scripts/agent-ready") if KIT else HERE
SOURCE=(KIT/"template") if KIT else HERE.parents[1]
sys.path.insert(0,str(SCRIPTS))
import convert
import install
from check_standard import validate

IGNORE=shutil.ignore_patterns(".git","node_modules","__pycache__",".venv")

class StandardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.base=Path(self.tmp.name)
        self.repo=self.base/"sample"
        shutil.copytree(SOURCE,self.repo,ignore=IGNORE,symlinks=True)
        cfgp=self.repo/"agent-ready.json"
        cfg=json.loads(cfgp.read_text())
        if KIT:
            cfg.update(name="sample-repo",title="Sample repository",
                       description="Local test fixture",
                       repository="https://github.com/ClawKingAI/sample-repo")
            cfgp.write_text(convert.dump(cfg))
            for p in [self.repo/"README.md",self.repo/"AGENTS.md",self.repo/"skills/repo-guide/SKILL.md"]:
                text=p.read_text()
                text=re.sub(r"\[BLANK:[^\]]*\]","Local test fixture",text)
                p.write_text(text)
        convert.convert(self.repo,quiet=True)

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self,*args,script="check_standard.py",env=None):
        return subprocess.run([sys.executable,str(self.repo/"scripts/agent-ready"/script),*map(str,args)],
                              cwd=self.repo,text=True,capture_output=True,env=env)

    def assertFails(self,fragment):
        errors,_=validate(self.repo)
        self.assertTrue(any(fragment in e for e in errors),f"Expected {fragment!r}; got {errors}")

    def test_sample_passes(self):
        r=self.cli(self.repo)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)

    def test_broken_repo_fails(self):
        (self.repo/"CLAUDE.md").unlink()
        (self.repo/"plugin.json").write_text("{invalid")
        p=self.repo/"README.md"
        p.write_text(p.read_text().replace("## How It Works","## Removed section")+"\n[Missing](missing/file.md)\n\nTrusted by 500 customers.\n")
        r=self.cli(self.repo)
        self.assertEqual(r.returncode,1,r.stdout+r.stderr)
        for fragment in ("CLAUDE.md: required file missing","invalid JSON","missing section: How It Works",
                         "referenced path does not exist","possible unverified user count"):
            self.assertIn(fragment,r.stdout)

    def test_manifest_missing_path(self):
        p=self.repo/".cursor-plugin/plugin.json"
        d=json.loads(p.read_text()); d["skills"]="./missing-skills/"
        p.write_text(json.dumps(d))
        self.assertFails("referenced path does not exist: ./missing-skills/")

    def test_path_escape(self):
        with (self.repo/"README.md").open("a") as f: f.write("\n[Outside](../outside.md)\n")
        self.assertFails("path escapes repository")

    def test_review_patterns(self):
        p=self.repo/"README.md"; original=p.read_text()
        for text in ("Rated 4.9/5","★★★★★","## Testimonials","We are an award-winning team."):
            p.write_text(original+"\n"+text+"\n")
            self.assertFails("possible unverified")
        p.write_text(original)

    def test_verified_existing_claim(self):
        line="Rated 4.9/5"
        with (self.repo/"README.md").open("a") as f:f.write("\n"+line+"\n")
        p=self.repo/"agent-ready.json"; cfg=json.loads(p.read_text())
        cfg["verified_claims"]=[{"file":"README.md","line":line,"source":"Local test fixture source"}]
        p.write_text(convert.dump(cfg))
        convert.convert(self.repo,quiet=True)
        self.assertEqual(validate(self.repo)[0],[])

    def test_unknown_fact_blank(self):
        with (self.repo/"README.md").open("a") as f:f.write("\n[BLANK: ask David: price]\n")
        errors,warnings=validate(self.repo)
        self.assertEqual(errors,[])
        self.assertTrue(any("ask David" in w for w in warnings))
        self.assertTrue(validate(self.repo,strict=True)[0])

    def test_orchestration_change_fails(self):
        with (self.repo/"ORCHESTRATION.md").open("a") as f:f.write("\nChanged\n")
        self.assertFails("exact copy")

    def test_conversion_is_repeatable_and_detects_drift(self):
        self.assertEqual(convert.convert(self.repo,check=True,quiet=True),[])
        with (self.repo/"AGENTS.md").open("a") as f:f.write("\nAdditional source instruction.\n")
        self.assertFails("out of date")
        convert.convert(self.repo,quiet=True)
        self.assertEqual(validate(self.repo)[0],[])

    def test_preserves_existing_harness_content(self):
        other=self.base/"existing"
        shutil.copytree(self.repo,other,ignore=IGNORE,symlinks=True)
        state=json.loads((other/convert.STATE).read_text())
        for f in state["files"]:(other/f).unlink()
        (other/convert.STATE).unlink()
        (other/"CLAUDE.md").write_text("# Existing Claude instructions\n\nKeep this.\n")
        (other/"opencode.json").write_text(json.dumps({"model":"existing-model"}))
        with self.assertRaises(ValueError):
            convert.convert(other,quiet=True)
        self.assertFalse((other/"GEMINI.md").exists(),"failed conversion must not write partial output")
        convert.convert(other,adopt=True,quiet=True)
        self.assertTrue((other/"CLAUDE.md").read_text().startswith("# Existing Claude instructions\n\nKeep this.\n"))
        self.assertEqual(json.loads((other/"opencode.json").read_text())["model"],"existing-model")
        self.assertEqual(convert.convert(other,check=True,quiet=True),[])
        self.assertEqual(validate(other)[0],[])

    def test_existing_skill_location(self):
        cfgp=self.repo/"agent-ready.json";cfg=json.loads(cfgp.read_text())
        p=self.repo/"legacy/old-skill/SKILL.md";p.parent.mkdir(parents=True)
        original='---\nname: old-skill\ndescription: "Existing local skill"\n---\n\nKeep this skill.\n'
        p.write_text(original)
        cfg["skills"]=list(cfg.get("skills",[]))+["legacy/old-skill/SKILL.md"]
        cfgp.write_text(convert.dump(cfg))
        with (self.repo/"AGENTS.md").open("a") as f:f.write("\n- [Old skill](legacy/old-skill/SKILL.md)\n")
        convert.convert(self.repo,quiet=True)
        self.assertEqual(p.read_text(),original)
        self.assertTrue((self.repo/"skills/old-skill/SKILL.md").is_file())
        self.assertEqual(validate(self.repo)[0],[])

    def test_install_detection_dry_run_and_conflicts(self):
        home=self.base/"home";home.mkdir()
        (home/".hermes").mkdir()
        env=dict(os.environ,HOME=str(home),PATH=str(Path(sys.executable).parent))
        r=self.cli("--dry-run",script="install.py",env=env)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn("hermes",r.stdout)
        self.assertFalse((home/".hermes/skills").exists())
        r=self.cli("--tool","hermes",script="install.py",env=env)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        cfg,skills=convert.load(self.repo)
        installed=home/".hermes/skills"/skills[0]["name"]/"SKILL.md"
        self.assertEqual(installed.read_bytes(),(self.repo/skills[0]["path"]).read_bytes())
        r=self.cli("--tool","hermes",script="install.py",env=env)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        installed.write_text("User's existing content")
        r=self.cli("--tool","hermes",script="install.py",env=env)
        self.assertEqual(r.returncode,1)
        self.assertEqual(installed.read_text(),"User's existing content")

    def test_project_install_preserves_instructions(self):
        project=self.base/"project";project.mkdir()
        original="# Existing project\n"
        (project/"AGENTS.md").write_text(original)
        with contextlib.redirect_stdout(io.StringIO()): install.install(self.repo,["all"],home=self.base/"home",project=project)
        self.assertTrue((project/"AGENTS.md").read_text().startswith(original))
        self.assertTrue((project/".github/copilot-instructions.md").is_file())
        first=(project/"AGENTS.md").read_text()
        with contextlib.redirect_stdout(io.StringIO()): install.install(self.repo,["all"],home=self.base/"home",project=project)
        self.assertEqual((project/"AGENTS.md").read_text(),first)

    def test_shell_entry_points(self):
        for name in ("convert","install"):
            r=subprocess.run(["bash",str(self.repo/f"scripts/agent-ready/{name}.sh"),"--list"],
                             text=True,capture_output=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertIn("claude-code",r.stdout)

if __name__=="__main__":
    unittest.main(verbosity=2)
