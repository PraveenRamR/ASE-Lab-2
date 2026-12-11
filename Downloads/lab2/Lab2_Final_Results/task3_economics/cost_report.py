"""Lecture 7: reproducible trajectory and suite cost model from llm.jsonl.
Usage: python task3_economics/cost_report.py runs/<directory> --out task3_economics/results/report.json
Does not use fake-model logs as real cost evidence.
"""
from __future__ import annotations
import argparse, csv, json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRICE = json.loads((ROOT/'pricing.json').read_text())
CATEGORIES = ('system_prompt','tool_schemas','memory_notes','tool_observations','replayed_history','task','output_tokens')

def lines(path):
    if not path.exists(): return []
    return [json.loads(s) for s in path.read_text().splitlines() if s.strip()]

def classify(kind):
    return {'system':'system_prompt', 'task':'task', 'memory':'memory_notes',
            'summary':'memory_notes', 'observation':'tool_observations'}.get(kind, 'replayed_history')

def add(a,b):
    for key,value in b.items(): a[key] = a.get(key,0) + value
    return a

def analyze_call(entry):
    model = entry.get('model') or 'openai.gpt-6-luna'
    prices = PRICE['models'].get(model)
    if prices is None: raise ValueError(f'No pricing for model {model!r}')
    usage = entry.get('usage') or {}
    billed_input = int(usage.get('prompt_tokens') or 0)
    cached = min(billed_input, int(usage.get('cached_prompt_tokens') or 0))
    output = int(usage.get('completion_tokens') or 0)
    raw = defaultdict(int)
    for msg in entry.get('message_tokens', []):
        raw[classify(msg.get('kind'))] += int(msg.get('tokens') or 0)
    raw['tool_schemas'] += int(entry.get('tools_tokens') or 0)
    total_local = sum(raw.values())
    # Gateway and local tokenizer differ. Allocate billed prompt tokens in
    # proportion to per-message estimates; do not claim these exact per-component bills.
    estimated_tokens = {key: billed_input * value / total_local if total_local else 0 for key,value in raw.items()}
    cost_input = max(0,billed_input-cached)*prices['input_per_1m']/1e6
    cost_cached = cached*prices['cached_input_per_1m']/1e6
    cost_output = output*prices['output_per_1m']/1e6
    entry_cost = cost_input+cost_cached+cost_output
    token_costs = {key:(value / billed_input * (cost_input+cost_cached) if billed_input else 0)
                   for key,value in estimated_tokens.items()}
    token_costs['output_tokens'] = cost_output
    return {'model':model,'billed_prompt_tokens':billed_input,'cached_prompt_tokens':cached,
            'completion_tokens':output,'cost_uncached_usd':cost_input,
            'cost_cached_usd':cost_cached,'cost_output_usd':cost_output,
            'model_cost_usd':entry_cost,'from_disk_cache':bool(entry.get('from_cache')),
            'gateway_cost_usd':usage.get('cost_usd'),
            'estimated_tokens_by_component':estimated_tokens,'estimated_cost_by_component':token_costs,
            'duration_s':float(entry.get('duration_s') or 0), 'tag':entry.get('tag')}

def analyze_trajectory(taskdir):
    calls = [analyze_call(v) for v in lines(taskdir/'llm.jsonl') if v.get('type')=='call']
    result_path = taskdir/'result.json'
    if not result_path.exists(): return None
    result = json.loads(result_path.read_text())
    totals = defaultdict(float)
    token_components = defaultdict(float)
    cost_components = defaultdict(float)
    for call in calls:
        for k in ('billed_prompt_tokens','cached_prompt_tokens','completion_tokens','cost_uncached_usd',
                  'cost_cached_usd','cost_output_usd','model_cost_usd','duration_s'):
            totals[k] += call[k]
        add(token_components,call['estimated_tokens_by_component'])
        add(cost_components,call['estimated_cost_by_component'])
    infra = PRICE['infrastructure']
    wall = float(result.get('wall_clock_s') or 0)
    compute = wall/3600*infra['compute_per_hour']
    # One trajectory is an attempt. A person reviews its final output, even on failure.
    review = infra['review_minutes_per_attempt']/60*infra['engineer_per_hour']
    rework = (0 if result.get('success') else infra['rework_minutes_per_failed_task']/60*infra['engineer_per_hour'])
    return {'task_id':result.get('task_id',taskdir.name),'success':bool(result.get('success')),
            'stop_reason':result.get('stop_reason'),'steps':result.get('steps',0),
            'wall_clock_s':wall, 'model_calls':len(calls),
            'disk_cache_hits':sum(c['from_disk_cache'] for c in calls),
            'gateway_cached_prompt_tokens':int(totals['cached_prompt_tokens']),
            'totals':dict(totals),'component_tokens_estimate':dict(token_components),
            'component_cost_usd_estimate':dict(cost_components),
            'compute_usd_estimate':compute,'human_review_usd_estimate':review,
            'human_rework_usd_estimate':rework,
            'total_usd_estimate':totals['model_cost_usd']+compute+review+rework,
            'calls':calls}

def analyze_run(run_dir):
    trajectories=[]
    for directory in sorted(run_dir.iterdir()):
        if directory.is_dir() and (directory/'result.json').is_file():
            tr=analyze_trajectory(directory)
            if tr: trajectories.append(tr)
    good=sum(t['success'] for t in trajectories)
    model=sum(t['totals'].get('model_cost_usd',0) for t in trajectories)
    overall=sum(t['total_usd_estimate'] for t in trajectories)
    return {'run_dir':str(run_dir),'attempts':len(trajectories),'successful_tasks':good,
            'success_rate': good/len(trajectories) if trajectories else None,
            'model_cost_usd':model,'system_cost_usd_estimate':overall,
            'cost_per_completed_task_usd':overall/len(trajectories) if trajectories else None,
            'cost_per_successful_task_usd':overall/good if good else None,
            'model_cost_per_success_usd':model/good if good else None,
            'total_wall_clock_s':sum(t['wall_clock_s'] for t in trajectories),
            'trajectories':trajectories,
            'assumptions':{'review':'one 10-minute review per final attempt, including failures',
                           'rework':'one 10-minute rework estimate per failed attempt',
                           'infrastructure':'wall-clock time priced at provided compute_per_hour',
                           'retry_amplification':'failed attempts included in numerator of cost per success',
                           'component_allocation':'local message-token shares scaled to gateway billed input tokens',
                           'gateway_cost':'pricing.json; no real cost claim for fake model'}}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('run_dirs',nargs='+',type=Path)
    parser.add_argument('--out',type=Path,default=ROOT/'task3_economics/results/cost_report.json')
    args=parser.parse_args()
    reports=[analyze_run(d) for d in args.run_dirs]
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(reports,indent=2))
    flat=[]
    for r in reports:
        for t in r['trajectories']:
            flat.append({k:v for k,v in t.items() if k not in ('calls','totals','component_tokens_estimate','component_cost_usd_estimate')}
                        | {'run_dir':r['run_dir'],'model_usd':t['totals'].get('model_cost_usd',0)})
    with args.out.with_suffix('.csv').open('w',newline='') as f:
        if flat:
            writer=csv.DictWriter(f,fieldnames=flat[0]);writer.writeheader();writer.writerows(flat)
    for r in reports:
        print(r['run_dir'], 'success',r['successful_tasks'],'/',r['attempts'],
              'model_usd',round(r['model_cost_usd'],6), 'cost_per_success_usd',r['cost_per_successful_task_usd'])
    print('Wrote',args.out)

if __name__=='__main__':main()
