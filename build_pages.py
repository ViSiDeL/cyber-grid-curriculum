import io, re, shutil, subprocess, sys, tarfile, tempfile, zipfile
from pathlib import Path

DOCS = Path(__file__).parent / "docs"
WEEKS, FILES = DOCS / "weeks", DOCS / "files"

COURSE_DOCS = [
    ("CAU_CyberGrid_Curriculum_2026.docx", "Full curriculum document"),
    ("BTM_DER_CyberGrid_Canvas_Curriculum_2026.pptx", "Course overview and Canvas structure"),
    ("example_syllabus/CAU_Syllabus_CEGR_499.docx", "Sample syllabus (CAU format)"),
    ("example_syllabus/CEGR_499_Special_Topics_Cybersecurity_for_Behind_the_Meter.docx", "Sample syllabus (Special Topics)"),
    ("example_exams/midterm_exam.docx", "Sample midterm exam"),
    ("example_exams/final_exam.docx", "Sample final exam"),
]


def fetch_main(dest):
    subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
    tar = subprocess.run(["git", "archive", "FETCH_HEAD"], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(dest)


def button(label, href, filename, primary=False):
    style = " .md-button--primary" if primary else ""
    return f'[{label}]({href}){{ .md-button{style} download="{filename}" }}'


def table(rows, prefix):
    out = ["| File | Download |", "|---|---|"]
    for path, description in rows:
        kind = path.suffix[1:].upper()
        size = f"{path.stat().st_size / 1024:,.0f} KB"
        out.append(f"| {description} | {button(f'{kind}, {size}', prefix + path.name, path.name)} |")
    return "\n".join(out)


def make_zip(target, files, root):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(root).as_posix())


def build(src):
    for d in (WEEKS, FILES):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    everything = [src / "LICENSE"]

    folders = sorted((src / "weekly_content").glob("week_*"))
    for i, folder in enumerate(folders):
        num = int(folder.name.split("_")[1])
        readme = (folder / "README.md").read_text(encoding="utf-8")
        title = re.search(r"^# (.+)$", readme, re.M)[1]
        objective = re.search(r"^\*\*Objective:\*\* (.+)$", readme, re.M)[1]
        listed = re.findall(r"^\| \[[^\]]+\]\(([^)]+)\) \| (.+?) \|$", readme, re.M)

        out = FILES / f"week-{num:02}"
        out.mkdir()
        rows = [(Path(shutil.copy(folder / name, out / name)), desc) for name, desc in listed]
        week_files = [folder / name for name, _ in listed]
        everything += week_files
        zip_name = f"week_{num:02}_files.zip"
        make_zip(out / zip_name, week_files + [src / "LICENSE"], src)

        nav = []
        if i:
            nav.append(f"[← Week {num - 1}](week-{num - 1:02}.md)")
        nav.append("[All weeks](../weeks.md)")
        if i < len(folders) - 1:
            nav.append(f"[Week {num + 1} →](week-{num + 1:02}.md)")

        prefix = f"../files/week-{num:02}/"
        (WEEKS / f"week-{num:02}.md").write_text(
            f"# {title}\n\n**Objective:** {objective}\n\n"
            f"{button('Download all week ' + str(num) + ' files (ZIP)', prefix + zip_name, zip_name, True)}\n\n"
            f"{table(rows, prefix)}\n\n{' · '.join(nav)}\n", encoding="utf-8")

    course = FILES / "course"
    course.mkdir()
    rows = [(Path(shutil.copy(src / p, course / Path(p).name)), d) for p, d in COURSE_DOCS]
    everything += [src / p for p, _ in COURSE_DOCS]
    all_zip = "cyber_grid_curriculum.zip"
    make_zip(FILES / all_zip, everything, src)
    (DOCS / "documents.md").write_text(
        "# Course documents\n\n"
        f"{button('Download the whole course (ZIP)', 'files/' + all_zip, all_zip, True)}\n\n"
        f"{table(rows, 'files/course/')}\n", encoding="utf-8")
    print(f"Generated {len(folders)} week pages")


if len(sys.argv) > 1:
    build(Path(sys.argv[1]))
else:
    with tempfile.TemporaryDirectory() as tmp:
        fetch_main(tmp)
        build(Path(tmp))
