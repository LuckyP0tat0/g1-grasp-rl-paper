"""Rebuild the three vector figures included by article.tex."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tectonic", default="tectonic")
    parser.add_argument("--only-cached", action="store_true")
    args = parser.parse_args()
    options = ["--only-cached"] if args.only_cached else []
    with tempfile.TemporaryDirectory() as output:
        for name in ("task", "strategies", "torso_drift"):
            source = rf"\def\figurefile{{figures/{name}.tex}}\input{{figures/render.tex}}"
            subprocess.run(
                [args.tectonic, *options, "-o", output, "-"],
                cwd=ROOT, input=source.encode(), check=True,
            )
            (rendered,) = Path(output).glob("*.pdf")
            shutil.copyfile(rendered, ROOT / "figures" / f"{name}.pdf")
            rendered.unlink()


if __name__ == "__main__":
    main()
