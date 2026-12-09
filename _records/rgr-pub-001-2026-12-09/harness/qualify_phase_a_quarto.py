"""Actual C14 private-copy renders; snapshot each PDF before the next site clean."""
import os
import re
import shutil
from pubharness.core import ROOT, file_hash, write_json
from pubharness.production import render


def main():
    directory = ROOT / "work/quarto-qualification"
    project = directory / "site"
    executable, = (ROOT / "work/quarto-1.7.32").rglob("quarto.exe")
    cache = directory / "cache"
    cache.mkdir(exist_ok=True)
    for key in ("TEMP", "TMP", "DENO_DIR", "XDG_CACHE_HOME", "TYPST_PACKAGE_CACHE_PATH"):
        os.environ[key] = str(cache)
    os.environ["QUARTO_DENO_NO_UPDATE_CHECK"] = "1"
    for slug in ("assuring-the-reading", "which-saturday"):
        source = project / "notes" / slug / "index.qmd"
        before = file_hash(source)
        result = render(project, source.relative_to(project).as_posix(), quarto=executable)
        assert result["check"]["status"] == "pass" and before == file_hash(source)
        pdf_name = re.search(r"^\s+output-file:\s*([^\r\n]+\.pdf)\s*$", source.read_text(encoding="utf-8"), re.M).group(1)
        output = project / "_site/notes" / slug
        archive = directory / "retained-artifacts" / slug
        archive.mkdir(parents=True, exist_ok=True)
        artifacts = []
        for path in (output / "index.html", output / pdf_name):
            target = archive / path.name
            if target.exists():
                raise RuntimeError("Do not overwrite retained qualification artifacts")
            shutil.copyfile(path, target)
            artifacts.append({"path": str(target), "sha256": file_hash(target), "bytes": target.stat().st_size})
        result.update(note=source.relative_to(project).as_posix(), source_before=before, source_after=file_hash(source),
            kind="REAL_PRIVATE_RUN0_RENDER_NOT_V03_SOURCE_ACCEPTANCE", artifacts=artifacts,
            retention="Copied immediately after this render; later full-site HTML clean may remove earlier _site PDF")
        write_json(directory / (slug + "-render-retained.json"), result, exclusive=True)
        print(slug, result["check"]["status"], result["check"]["inputs"]["warnings"], flush=True)


if __name__ == "__main__":
    main()
