"""Phase 8 read-only gates, final packaging and immutable-result comparison."""
from collections import Counter
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'build/completion'
PY = str(ROOT / '.venv/Scripts/python.exe')
ALLOWED = {'README.md','doc/README.md','doc/plans/implementation_plan_existing_results.md','doc/plans/phase7_execution.md','doc/reports/defense_qa.md','doc/reports/feedback_response.md','doc/research/evidence_status.md','doc/week5/README.md','doc/week5/report/README.md','doc/week5/report/main.tex','scripts/build_week5_submission.py','scripts/prepare_week5_release.py','scripts/sync_week5_content.py','scripts/update_week5_slides.py','scripts/verify_week5_consistency.py'}
sys.stdout.reconfigure(encoding='utf-8')

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n): return json.loads((OUT/n).read_text(encoding='utf-8'))
def save(n,v): (OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
def now(): return datetime.now(timezone(timedelta(hours=7))).isoformat()

def preserve():
    start, baseline = read('phase8_start.json'), read('raw_baseline.json')
    assert all((ROOT/p).is_file() and sha(ROOT/p)==h for p,h in baseline.items()), 'Immutable baseline changed'
    protected={p:h for p,h in start['file_hashes'].items() if p not in ALLOWED}
    assert all((ROOT/p).is_file() and sha(ROOT/p)==h for p,h in protected.items()), 'Unexpected existing tracked-file change'
    snap=read('results_snapshot.json')
    derived={'results/tables/Tab_Claim_Evidence.csv','results/tables/Tab_Claim_Evidence.tex','results/traceability_matrix.csv'}
    assert all(sha(ROOT/p)==h for p,h in snap.items() if p not in derived)
    assert all(sha(ROOT/p)==start['file_hashes'][p] for p in derived)
    inv=read('inventory.json')
    for group in ('immutable_inputs','immutable_observations','historical'):
        files=set()
        for name in inv[group]['roots']:
            p=ROOT/name
            candidates=[p] if p.is_file() else p.rglob('*') if p.exists() else []
            files.update(q.relative_to(ROOT).as_posix() for q in candidates if q.is_file() and '__pycache__' not in q.parts)
        assert files==set(inv[group]['files']),group
    old=subprocess.check_output(['git','show',start['head']+':doc/week5/report/main.tex'],cwd=ROOT).decode('utf-8')
    new=(ROOT/'doc/week5/report/main.tex').read_text(encoding='utf-8')
    for env in ('table','equation'):
        blocks=[re.findall(r'\\begin\{'+env+r'\}.*?\\end\{'+env+r'\}',s,re.S) for s in (old,new)]
        assert [v.replace('~',' ') for v in blocks[0]]==[v.replace('~',' ') for v in blocks[1]],env
    for pattern in (r'\\label\{([^}]+)\}',r'\\cite\{([^}]+)\}'):
        assert set(re.findall(pattern,old))==set(re.findall(pattern,new))
    return {'original_baseline_files_unchanged':len(baseline),'phase0_results_configs_snapshot_accounted_for':len(snap),'phase4_derived_prose_bytes_unchanged':3,'tracked_results_configs_unchanged':sum(p.startswith(('results/','configs/')) for p in protected),'prior_completion_files_unchanged':sum(p.startswith('build/completion/') for p in protected),'all_other_tracked_sources_and_artifacts_unchanged':len(protected),'immutable_historical_file_sets_unchanged':True,'report_tables':9,'report_table_content_unchanged_except_citation_whitespace':True,'equations_labels_and_citation_keys_unchanged':True}

def artifacts():
    final=ROOT/'build/week5'
    names=['4_DICTATOR_IS355_Week5_Report.pdf','4_DICTATOR_IS355_Week5_Slides.pptx','4_DICTATOR_IS355_Week5_Slides.pdf','4_DICTATOR_IS355_Week5_Report_LaTeX.zip','4_DICTATOR_IS355_Week5_Results_Kit.zip','4_DICTATOR_IS355_Week5.zip','SOURCE_PROVENANCE.json','FEEDBACK_RESPONSE.md','BUILD_RECEIPT.json']
    with zipfile.ZipFile(final/names[5]) as z:
        manifest=z.read('SUBMISSION_MANIFEST.json')
        assert z.testzip() is None
    p=json.loads((final/'SOURCE_PROVENANCE.json').read_text(encoding='utf-8'))
    save('phase8_artifacts.json',{'checked_at':now(),'status':'PASS','files':{(final/n).relative_to(ROOT).as_posix():{'sha256':sha(final/n),'bytes':(final/n).stat().st_size} for n in names},'source_base_commit':p['source_snapshot']['base_commit'],'source_snapshot_sha256':p['source_snapshot']['sha256'],'source_tree_dirty_at_package':p['source_snapshot']['dirty'],'submission_manifest_sha256':hashlib.sha256(manifest).hexdigest(),'report_pages':p['report_build']['pages'],'slides':23,'role':'External final-file receipt to avoid self-referential ZIP hashes; generated binaries remain local ignored outputs.'})

def main():
    preservation=preserve()
    save('phase8_verification.json',{'status':'RUNNING','preservation':preservation})
    commands=[([PY,'-B','scripts/prepare_week5_release.py','--kit-only'],ROOT,'Stage final kit, preserve reviewed PDF'),([PY,'-B','scripts/reproduce_all.py','--validate-only'],ROOT/'build/week5/is355-week5-results','Manifest-only from inside the portable kit'),([PY,'-B','scripts/build_week5_submission.py','--package-only'],ROOT,'Package reviewed bytes with actual-source provenance')]
    checks=[]
    def run(command,cwd,scope):
        r=subprocess.run(command,cwd=cwd,capture_output=True,text=True,encoding='utf-8',errors='replace')
        checks.append({'checked_at':now(),'command':command,'cwd':str(cwd),'scope':scope,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
        save('phase8_checks.json',checks)
        print(scope, 'exit',r.returncode,r.stdout.strip(),flush=True)
        assert r.returncode==0,checks[-1]
    for c in commands: run(*c)
    artifacts()
    commands=[([PY,'-B','scripts/check_documentation.py'],ROOT,'Canonical documentation links and LaTeX assets'),([PY,'-B','scripts/reproduce_all.py','--validate-only'],ROOT,'Canonical manifest-only validation'),([PY,'-B','-m','pytest','tests/stats','tests/models/test_phase2_outputs.py','tests/models/test_phase4_outputs.py','tests/models/test_multi_baseline_outputs.py','tests/data/test_phase1_outputs.py','tests/contracts/test_phase7_outputs.py','tests/test_phase8_deliverables.py','tests/test_submission_provenance.py','-q','-p','no:cacheprovider','--disable-warnings'],ROOT,'38 selected statistics/saved-output/source/provenance tests; no research fixtures'),([PY,'-B','scripts/verify_week5_consistency.py','--raw-baseline','build/completion/raw_baseline.json'],ROOT,'Final PDF/PPTX/kit/ZIP/provenance and original baseline consistency'),(['git','diff','--check'],ROOT,'Whitespace check')]
    for c in commands: run(*c)
    preservation=preserve()
    statuses=Counter()
    for line in (ROOT/'doc/reports/feedback_response.md').read_text(encoding='utf-8').splitlines():
        if line.startswith('| FB-'): statuses[line.strip('|').split('|')[-1].strip()]+=1
    assert sum(statuses.values())==24 and statuses['Chưa xác minh']==1
    review=read('phase8_visual_review.json')
    assert len(review['report_images'])==15
    assert all(sha(ROOT/p)==h for p,h in review['report_images'].items())
    slides=read('phase8_render/slides/export_receipt.json')
    assert len(slides["images"])==23
    assert all(sha(OUT/"phase8_render/slides"/p)==h for p,h in slides["images"].items())
    print('Preservation:',json.dumps(preservation,ensure_ascii=False),flush=True)
    save('phase8_verification.json',{'checked_at':now(),'status':'PASS','preservation':preservation,'feedback_status_counts':dict(statuses),'phase8_items_completed':[f'P8.{i}' for i in range(1,7)],'phase7_dependency_completed':['P7.6b','P7.6'],'visual_review':{'report_pages':15,'slides':23,'status':review['status']},'checks':[{'scope':c['scope'],'exit_code':c['exit_code']} for c in checks],'limits':'No research reruns, interactive UI or clean-clone research validation; historical observation bytes preserved.'})

if __name__=='__main__': main()
