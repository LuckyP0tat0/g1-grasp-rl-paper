"""Check references, measured counts and known training budgets without Isaac."""
from pathlib import Path
import csv
import re
from summarize_results import render_outputs
from summarize_transfer import cohort_table, diagnostic_table, torso_plot
from corrected_transfer import load_pairs, render as corrected_transfer_table
from atomic_table import render as atomic_table

root = Path(__file__).resolve().parents[1]
text = (root / 'article.tex').read_text(encoding='utf-8-sig')
source = re.sub(r'(?<!\\)%[^\n]*', '', text)
main_text, bibliography = source.split(r'\begin{document}', 1)[1].split(r'\begin{thebibliography}', 1)
keys = re.findall(r'\\bibitem\{([^}]+)\}', bibliography)
assert len(keys) == len(set(keys)), 'Duplicate bibliography keys'
first_citations = dict.fromkeys(
    key.strip() for group in re.findall(r'\\cite\{([^}]+)\}', main_text) for key in group.split(',')
)
citations = set(first_citations)
assert citations == set(keys), 'Missing or unused bibliography entries'
assert keys == list(first_citations), 'Bibliography order differs from first citation order'
required_reading = {'ppo', 'dapg', 'h2o', 'kiselev', 'saveliev', 'robobenchmart'}
assert required_reading <= citations, 'Missing a source from the supplied literature list'
labels = re.findall(r'\\label\{([^}]+)\}', source)
assert len(labels) == len(set(labels)), 'Duplicate labels'
assert set(re.findall(r'\\(?:eqref|ref)\{([^}]+)\}', source)) <= set(labels), 'Undefined labels'
floats = re.compile(r'\\begin\{(figure\*?|table\*?)\}(.*?)\\end\{\1\}', re.DOTALL)
prose = floats.sub('', main_text)
prose_refs = set(re.findall(r'\\ref\{([^}]+)\}', prose))
for kind, contents in floats.findall(main_text):
    float_labels = re.findall(r'\\label\{([^}]+)\}', contents)
    assert float_labels, f'Missing label in {kind}'
    assert prose_refs.intersection(float_labels), f'No reference in main text to {kind} {float_labels}'
for include in re.findall(r'\\input\{([^}]+)\}', text):
    assert (root / include).is_file(), include
tables = render_outputs()
tables.update({
    root / "results/transfer_rows.tex": cohort_table(),
    root / "results/corrected_transfer_rows.tex": corrected_transfer_table(load_pairs()),
    root / "results/dynamics_rows.tex": diagnostic_table(),
    root / "figures/torso_drift.tex": torso_plot(),
    root / "results/atomic_rows.tex": atomic_table(),
})
for path, expected in tables.items():
    assert path.read_text(encoding='utf-8') == expected, f'Stale generated file: {path.name}'
rows = list(csv.DictReader((root / 'results/evaluations.csv').open(encoding='utf-8')))
assert len(rows) == 10 and len({r['evaluation_id'] for r in rows}) == 10
for row in rows:
    assert 0 <= int(row['successes']) <= int(row['episodes'])
    assert int(row['episodes']) > 0
    assert re.fullmatch('[0-9a-f]{64}', row['source_sha256'])
    if row['strategy'].startswith('goal_curriculum'):
        assert int(row['stage_transitions']) == 2000 * 96 * int(row['stage_updates'])
by_id = {r['evaluation_id']: r for r in rows}
assert by_id['separate_grasp_175']['checkpoint'] == '175'
assert by_id['separate_grasp_175']['successes'] == '62'
assert by_id['separate_approach_249']['stage_transitions'] == str(128 * 32 * 250)
assert by_id['separate_lift_999']['episodes'] == str(19 * 3)
for forbidden in ('/home/', 'C:\\Users\\', 'PRIVATE KEY', 'ghp_', 'github_pat_'):
    assert forbidden not in text, 'Private environment detail in article'
with (root / "results/curriculum_grasp.csv").open(encoding="utf-8", newline="") as stream:
    continued = list(csv.DictReader(stream))
assert len({(r["protocol"], r["checkpoint"], r["eval_seed"]) for r in continued}) == len(continued)
for row in continued:
    successes, failures, timeouts = (int(row[k]) for k in ("strict_grasp", "failure", "timeout"))
    assert 0 <= successes <= int(row["approach_ever"]) <= int(row["episodes"])
    assert min(failures, timeouts) >= 0 and successes + failures + timeouts == int(row["episodes"])
    assert re.fullmatch('[0-9a-f]{64}', row['source_sha256'])
late = [r for r in continued if r["protocol"] == "curriculum_ppo" and r["checkpoint"] == "2249"]
assert {r["eval_seed"] for r in late} == {"10043", "20043"}
assert sum(int(r["approach_ever"]) for r in late) == 200 and sum(int(r["strict_grasp"]) for r in late) == 0
teacher, = (r for r in continued if r["protocol"] == "teacher_search_short16")
assert (int(teacher["strict_grasp"]), int(teacher["episodes"])) == (118, 192)
print(f'PASS: {len(keys)} cited references, links, evaluation counts, training budgets, all generated tables and plot')
