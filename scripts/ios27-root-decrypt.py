#!/usr/bin/env python3
"""Bounded local WSL decryption with pinned ipsw and an exact public FCS key."""

import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("decrypt_acceptance", ROOT / "scripts/ios27-root-acceptance.py")
acceptance = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(acceptance)
inputs, check = acceptance.inputs, acceptance.check
TOOL_BYTES = 137090040
PREFIXES = {
    "OS": (2148, inputs.input_probe.PREFIX_SHA256),
    "SystemOS": (2172, "9348e73864d9f5970992a8750b8043ff8015de537d8dc04b5e903b9ca74a3e85"),
}


def linux_path(path):
    path = Path(path).absolute()
    check(len(path.drive) == 2 and path.drive[0].isalpha() and path.drive[1] == ":",
          "root_wsl_path_refused")
    return "/mnt/"+path.drive[0].lower()+path.as_posix()[2:]


def decoder_command(tool, ciphertext, pem, output):
    private = linux_path(output)
    return [
        "wsl", "--exec", "/usr/bin/env", "-i", "PATH=/usr/bin:/bin", "LC_ALL=C", "LANG=C",
        "NO_COLOR=1", "CLICOLOR=0", "TERM=dumb", "HOME="+private+"/home", "TMPDIR="+private+"/tmp/",
        "GOMAXPROCS=1", "GOMEMLIMIT=512MiB",
        "/usr/bin/timeout", "--signal=TERM", "--kill-after=5", "3600", "/usr/bin/python3", "-c",
        "import os,resource,sys; os.umask(0o077); resource.setrlimit(resource.RLIMIT_CORE,(0,0)); "
        "resource.setrlimit(resource.RLIMIT_FSIZE,(64*1024**3,64*1024**3)); "
        "os.execv(sys.argv[1],sys.argv[1:])",
        linux_path(tool), "--config", private+"/config.yml", "--config-quiet", "--no-color",
        "fw", "aea", linux_path(ciphertext), "--pem", linux_path(pem), "--output", private+"/plaintext",
    ]


def run_decoder(args, output):
    with (output / "decoder.stdout.log").open("xb") as stdout, (output / "decoder.stderr.log").open("xb") as stderr:
        try:
            return subprocess.run(args, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                  timeout=3630, check=False).returncode
        except subprocess.TimeoutExpired:
            raise inputs.input_probe.build.ProbeError("root_aea_decoder_timeout") from None


def decrypt_aea(member, ciphertext, expected_crc, tool, workspace, output):
    workspace = inputs.checked_workspace(workspace)
    ciphertext, tool, output = (acceptance.contained_path(path, workspace)
                                for path in (ciphertext, tool, output))
    check(os.name == "nt" and not output.exists(), "root_aea_output_or_host_refused")
    check(tool.is_file() and tool.stat().st_size == TOOL_BYTES, "root_aea_tool_refused")
    with tool.open("rb") as stream:
        check(hashlib.file_digest(stream, "sha256").hexdigest() == acceptance.DECODER_SHA256,
              "root_aea_tool_refused")
    check(member["component"] in PREFIXES
          and member.get("reference_domain") in ("authenticated_plaintext", "aea_domain_unverified"),
          "root_aea_component_refused")
    prefix_size, prefix_sha = PREFIXES[member["component"]]
    with ciphertext.open("rb") as stream:
        prefix = stream.read(prefix_size)
    check(len(prefix) == prefix_size and hashlib.sha256(prefix).hexdigest() == prefix_sha,
          "root_aea_prefix_refused")
    url = inputs.input_probe.fcs_url(prefix)
    at = 12
    while at < len(prefix):
        size = int.from_bytes(prefix[at:at+4], "little")
        check(prefix[at+4:at+size].split(b"\0", 1)[0] != b"encryption_key",
              "root_aea_embedded_key_refused")
        at += size
    cipher = acceptance.file_evidence(ciphertext, member["bytes"])
    check(cipher["bytes"] == member["bytes"] and cipher["crc32"] == expected_crc,
          "root_aea_ciphertext_crc_or_size_refused")
    output.mkdir(mode=0o700)
    report = {"status": "RUNNING", "component": member["component"],
              "ciphertext_sha384": cipher["sha384"], "decoder_version": acceptance.DECODER_VERSION,
              "decoder_source": acceptance.DECODER_SOURCE,
              "decoder_executable_sha256": acceptance.DECODER_SHA256}
    try:
        for name in ("home", "tmp", "keys", "plaintext"):
            (output / name).mkdir(mode=0o700)
        (output / "config.yml").write_text("{}\n", encoding="utf-8")
        key_sha = inputs.input_probe.fetch_public_restore_key(url, output / "keys")
        keys = json.loads((output / "keys/keys.json").read_text(encoding="utf-8"))
        name = url.rsplit("/", 1)[-1]
        check(set(keys) == {name}, "root_aea_explicit_pem_refused")
        pem = base64.b64decode(keys[name], validate=True)
        check(hashlib.sha256(pem).hexdigest() == key_sha, "root_aea_explicit_pem_refused")
        pem_path = output / "keys/public-restore.pem"
        with pem_path.open("xb") as stream:
            stream.write(pem)
        report["decoder_exit_status"] = run_decoder(decoder_command(tool, ciphertext, pem_path, output), output)
        check(report["decoder_exit_status"] == 0, "root_aea_decoder_failed")
        plain = acceptance.file_evidence(output / "plaintext" / ciphertext.stem,
                                         acceptance.PLAINTEXT_LIMIT, plaintext=True)
        check(plain["sha384"] == member["sha384"], "root_plaintext_manifest_digest_mismatch")
        report.update(status="AUTHENTICATED_DECODE_REFERENCE_MATCHED", plaintext_bytes=plain["bytes"],
                      plaintext_sha384=plain["sha384"], public_restore_key_sha256=key_sha,
                      explicit_private_PEM_used=True, embedded_or_online_key_fallback_used=False)
    except Exception:
        report["status"] = "FAILED"
        raise
    finally:
        (output / "decoder-proof.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return report
