"""Plan, build and optionally verify a batch of synthetic dielectric spheres."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys

LIMITS = {
    "radius_um": (0.5, 1.5),
    "relative_permittivity": (1, 20),
    "centre_x_um": (-1, 1),
    "field_MV_m": (0.01, 10),
}
TOLERANCE = 0.01


def plan(config):
    if not isinstance(config, dict) or set(config) != set(LIMITS):
        raise ValueError("Expected exactly: " + ", ".join(LIMITS))
    axes = []
    for key, (low, high) in LIMITS.items():
        values = config[key]
        if not isinstance(values, list) or not values:
            raise ValueError(f"{key} must be a nonempty array")
        if any(type(x) not in (float, int) or not low <= x <= high for x in values):
            raise ValueError(f"{key} must be in [{low}, {high}]")
        if len(set(values)) != len(values):
            raise ValueError(f"Repeated value in {key}")
        axes.append(values)
    if math.prod(map(len, axes)) > 256:
        raise ValueError("Split the sweep into batches of at most 256 cases")
    rows = []
    for i, values in enumerate(itertools.product(*axes), 1):
        radius, eps, offset, field = values
        rows.append(dict(case=i, **dict(zip(LIMITS, values)),
                         expected_V_m=field * 1e6 * 3 / (eps + 2),
                         model=f"blank/sphere_{i:03d}.mph", status="planned",
                         measured_V_m="", relative_error="", sha256=""))
    return rows


def manifest(out, rows):
    tmp = out / "manifest.tmp"
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(out / "manifest.csv")


def compile_builder(bin_dir, work):
    source = Path(__file__).resolve().with_name("SphereFactory.java")
    root = bin_dir.parent.parent
    compiler = next((root / "plugins").glob("org.eclipse.jdt.core_*.jar"), None)
    java = root / "java/win64/jre/bin/java.exe"
    if compiler and java.exists() and (root / "plugins/com.comsol.model_1.0.0.jar").exists():
        libs = [str(root / "plugins" / ("com.comsol." + key + "_1.0.0.jar"))
                for key in ("api", "model", "util")]
        cmd = [java, "-cp", compiler, "org.eclipse.jdt.internal.compiler.batch.Main",
               "-1.7", "-classpath", ";".join(libs), "-d", work, source]
    else:
        copy = work / source.name
        copy.write_bytes(source.read_bytes())
        cmd = [bin_dir / "comsolcompile.exe", copy]
    subprocess.run(cmd, cwd=work, check=True)
    if not (work / "SphereFactory.class").is_file():
        raise RuntimeError("Java compilation failed")


def execute(bin_dir, work, rows, verify):
    compile_builder(bin_dir, work)
    lines = [",".join(str(row[k]) for k in LIMITS) for row in rows]
    (work / "jobs.txt").write_text("\n".join(lines), encoding="ascii")
    if verify:
        (work / "verify.flag").touch()
    subprocess.run([bin_dir / "comsolbatch.exe", "-np", "1", "-inputfile",
                    work / "SphereFactory.class", "-batchlog", work / "batch.log"],
                   cwd=work, check=True)


def collect(out, rows, verify):
    for row in rows:
        item = out / "work" / f"case_{row['case']}"
        model = item.with_suffix(".mph")
        check = item.with_suffix(".check")
        row["status"] = "review"
        if not check.is_file() or not model.is_file() or not model.stat().st_size:
            continue
        result = check.read_text(encoding="ascii").strip()
        if verify:
            try:
                measured = float(result)
            except ValueError:
                continue
            if not math.isfinite(measured):
                continue
            error = abs(measured / row["expected_V_m"] - 1)
            row.update(measured_V_m=measured, relative_error=error)
            if error > TOLERANCE:
                continue
        elif result != "OK":
            continue
        dest = out / row["model"]
        if dest.exists():
            raise FileExistsError(dest)
        with model.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        model.rename(dest)
        row.update(status="verified" if verify else "generated", sha256=digest)
        manifest(out, rows)
    manifest(out, rows)
    if any(r["status"] == "review" for r in rows):
        raise RuntimeError("Incomplete batch. See manifest.csv and work/batch.log")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "build", "verify"])
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("sweep.json"))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--bin", type=Path, help="Trusted COMSOL Windows bin/win64 directory")
    args = parser.parse_args()
    if args.mode != "plan" and not args.bin:
        parser.error("build and verify require --bin")
    rows = plan(json.loads(args.config.read_text(encoding="utf-8-sig")))
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    manifest(out, rows)
    print(f"{len(rows)} cases | {out / 'manifest.csv'}", flush=True)
    if args.mode == "plan":
        return
    work = out / "work"
    work.mkdir()
    (out / "blank").mkdir()
    verify = args.mode == "verify"
    try:
        execute(args.bin.resolve(), work, rows, verify)
    except (OSError, RuntimeError, subprocess.SubprocessError):
        for row in rows:
            row["status"] = "review"
        manifest(out, rows)
        raise
    collect(out, rows, verify)
    print(f"{len(rows)} {rows[0]['status']} unsolved models")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
