"""Lecture 7 routing: model choice before any call, using public task feedback only."""
import argparse, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
args=argparse.ArgumentParser();args.add_argument('--runs',type=int,default=2);opt=args.parse_args()
tasks=json.loads((ROOT/'environment/suites/bench/tasks.json').read_text())
for model in ('openai.gpt-4o-mini','openai.gpt-6-luna'):
    selected=[t['id'] for t in tasks if (('openai.gpt-4o-mini' if t.get('feedback')=='failing-test' else 'openai.gpt-6-luna')==model)]
    if not selected:continue
    cmd=['uv','run','python','-m','mini_agent.runner','bench','--model',model,
         '--tasks',','.join(selected),'--runs',str(opt.runs),'--cache-mode','off',
         '--extra-modules','task1_short_term/policies.py']
    print('Routing',selected,'to',model,flush=True)
    subprocess.run(cmd,cwd=ROOT,check=True)
