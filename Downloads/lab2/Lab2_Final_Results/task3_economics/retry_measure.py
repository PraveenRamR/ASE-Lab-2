"""Lecture 7 retry experiment: identical bench tasks, same-context vs fresh attempts.

The hidden oracle is called by the OUTER measurement controller only. Neither agent
sees hidden-test outcomes, paths or stdout. Both modes use the same max total
steps and the same initially-buggy workspace snapshot per attempt.

python task3_economics/retry_measure.py --model openai.gpt-4o-mini --tasks bench01_to_str_none --runs 2
"""
from __future__ import annotations
import argparse, json, shutil, time, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm_client import LLMClient
from mini_agent.agent import Agent
from mini_agent.checks import (load_tasks, fresh_workspace, apply_bug, check_bench,
                               bench_prompt, snapshot_workspace, restore_workspace)
from mini_agent.memory import NoMemory
from mini_agent.policies import FullReplay, PolicyContext, Message
from mini_agent.tools import Tools

ROOT=Path(__file__).resolve().parents[1]

class RetainContextAgent(Agent):
    """Keep the complete previous transcript and add a new retry task message.

    This is not a new conversation: the model receives every previous assistant
    tool call, tool result and the original task, alongside a new retry nudge.
    """
    def __setattr__(self, key, value):
        if key == 'messages' and getattr(self,'reuse_context',False) and getattr(self,'messages',None):
            previous = self.messages
            # Agent.run's initialization is intercepted, but append a new user turn
            # to the SAME transcript rather than discarding it.
            value = previous + [Message(role='user',kind='task',
                        content='Another attempt on the same task. Re-check the current workspace and tools. '
                                'Do not assume the previous submission is correct; validate the fix.')]
        object.__setattr__(self,key,value)

def run_one(task,mode,run_index,model,attempts,steps,base):
    taskdir = base / f'{mode}_run{run_index}' / task['id']
    taskdir.mkdir(parents=True,exist_ok=True)
    workspace = fresh_workspace(taskdir/'workspace')
    apply_bug(workspace,task['bug'])
    snapshot = snapshot_workspace(workspace)
    raw_task = dict(task, prompt=bench_prompt(task))
    llm=LLMClient(model=model,log_path=taskdir/'llm.jsonl',cache_mode='off',
                  cache_salt=f'retry_{mode}_run{run_index}_{task["id"]}')
    tools=Tools(workspace=workspace,notes_path=taskdir/'notes.md')
    policy=FullReplay(PolicyContext(llm=llm,notes_read=lambda:'',notes_write=lambda x:None,log=llm.log))
    memory=NoMemory(store_dir=taskdir/'memory')
    agent=RetainContextAgent(llm=llm,tools=tools,policy=policy,memory=memory,max_steps=steps)
    results=[]; prev_prompt=prev_completion=prev_calls=0
    for attempt in range(1,attempts+1):
        if attempt>1:
            restore_workspace(workspace,snapshot)
            if mode=='fresh':
                agent.reuse_context=False
                tools.notes_path.write_text('')
            else:
                agent.reuse_context=True
        before=time.time()
        outcome=agent.run(raw_task)
        # Hidden check is ONLY an external measurement oracle, never added to self.messages.
        evaluation=check_bench(task,workspace)
        record={'attempt':attempt, 'success':bool(evaluation.get('success')),
                'steps':outcome.steps,'wall_clock_s':round(time.time()-before,3),
                'prompt_tokens':llm.usage.prompt_tokens-prev_prompt,
                'completion_tokens':llm.usage.completion_tokens-prev_completion,
                'calls':llm.usage.calls-prev_calls,'stop_reason':outcome.stop_reason}
        results.append(record)
        prev_prompt=llm.usage.prompt_tokens;prev_completion=llm.usage.completion_tokens;prev_calls=llm.usage.calls
        if record['success']:break
    total={'task_id':task['id'],'success':any(r['success'] for r in results),
           'steps':sum(r['steps'] for r in results),'wall_clock_s':sum(r['wall_clock_s'] for r in results),
           'prompt_tokens':llm.usage.prompt_tokens,'completion_tokens':llm.usage.completion_tokens,
           'cached_prompt_tokens':llm.usage.cached_prompt_tokens,'calls':llm.usage.calls,
           'cache_hits':llm.usage.cache_hits,'stop_reason':results[-1]['stop_reason'],
           'attempts':results,'retry_mode':mode}
    (taskdir/'result.json').write_text(json.dumps(total,indent=2))
    return total

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--model',default='openai.gpt-4o-mini')
    ap.add_argument('--tasks',default='',help='comma-separated public bench task IDs; default all')
    ap.add_argument('--runs',type=int,default=2)
    ap.add_argument('--attempts',type=int,default=3)
    ap.add_argument('--steps-per-attempt',type=int,default=10)
    ap.add_argument('--out-dir',type=Path,default=ROOT/'task3_economics/retry_runs')
    args=ap.parse_args()
    tasks=load_tasks('bench')
    if args.tasks:
        selected=set(args.tasks.split(','));tasks=[t for t in tasks if t['id'] in selected]
    if not tasks:raise SystemExit('No matching bench task IDs')
    overall=[]
    for mode in ('same_context','fresh'):
        for run in range(1,args.runs+1):
            for task in tasks:
                row=run_one(task,mode,run,args.model,args.attempts,args.steps_per_attempt,args.out_dir)
                overall.append({'mode':mode,'run':run,**row})
                print(mode,run,task['id'],row['success'],len(row['attempts']),flush=True)
    out=args.out_dir/'retry_summary.json';out.write_text(json.dumps(overall,indent=2))
    for mode in ('same_context','fresh'):
        subset=[r for r in overall if r['mode']==mode]
        print(mode,'pass@n',sum(r['success'] for r in subset)/len(subset),'n=',args.attempts,
              'total_model_tokens',sum(r['prompt_tokens']+r['completion_tokens'] for r in subset))
    print('Complete logs and external success checks:',out)

if __name__=='__main__':main()
