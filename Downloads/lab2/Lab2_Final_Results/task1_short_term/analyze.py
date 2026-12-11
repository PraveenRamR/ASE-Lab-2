"""Derive pass@1, pass@3, context budget, trajectory metrics from actual runner logs."""
import argparse, csv, json
from collections import defaultdict
from pathlib import Path

def records(paths):
    out=[]
    for p in paths:
        data=json.loads(Path(p).read_text())
        out.extend(data.get('rows', []))
    return out

def analyze(rows):
    grouped=defaultdict(list)
    for r in rows: grouped[r.get('policy','unknown')].append(r)
    summary=[]
    for name, items in grouped.items():
        tasks=defaultdict(list)
        for r in items:tasks[r['task_id']].append(bool(r.get('success')))
        n=len(items)
        summary.append({'policy':name, 'suite_tasks':len(tasks), 'observations':n,
            'runs_observed':sorted(set(r.get('run') for r in items)),
            'pass_at_1':sum(r.get('success',0) for r in items)/n,
            'pass_at_3':sum(any(outcomes[:3]) for outcomes in tasks.values())/len(tasks),
            'mean_prompt_tokens':sum(r.get('prompt_tokens',0) for r in items)/n,
            'mean_completion_tokens':sum(r.get('completion_tokens',0) for r in items)/n,
            'mean_peak_context_tokens':sum(r.get('peak_context_tokens',0) for r in items)/n,
            'mean_steps':sum(r.get('steps',0) for r in items)/n,
            'mean_wall_clock_s':sum(r.get('wall_clock_s',0) for r in items)/n})
    return summary

def context_breakdown(log):
    calls=[x for s in Path(log).read_text().splitlines() if (x:=json.loads(s)).get('type') in ('call','refused')]
    result=[]
    for event in (calls[:1]+calls[-1:] if calls else []):
        cells=defaultdict(int)
        cells['tool_schemas']=event.get('tools_tokens',0)
        for m in event.get('message_tokens',[]):
            k={'system':'system','task':'task','memory':'notes_memory','summary':'notes_memory',
               'observation':'tool_observations'}.get(m.get('kind'),'conversation_history')
            cells[k]+=m.get('tokens',0)
        result.append({'step':event.get('tag'),'kind':event.get('type'),'tokens':dict(cells)})
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('results',nargs='+');p.add_argument('--log')
    p.add_argument('--out',default='task1_short_term/results/summary.json');args=p.parse_args()
    summary={'policies':analyze(records(args.results))}
    if args.log:summary['context_breakdown']=context_breakdown(args.log)
    path=Path(args.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(summary,indent=2)); print(json.dumps(summary,indent=2))
