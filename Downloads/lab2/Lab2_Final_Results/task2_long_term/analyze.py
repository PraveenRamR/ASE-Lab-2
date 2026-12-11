"""Summarize learning curves from sequence runner results (no fabricated results)."""
import json,sys
from collections import defaultdict
from pathlib import Path
rows=[]
for src in sys.argv[1:]:rows.extend(json.loads(Path(src).read_text()).get('rows', []))
groups=defaultdict(list)
for r in rows:groups[(r.get('memory'),r.get('order'))].append(r)
result=[{'memory':memory,'sequence_position':order,'runs':len(group),
         'success_rate':sum(x.get('success',False) for x in group)/len(group),
         'mean_steps':sum(x.get('steps',0) for x in group)/len(group),
         'mean_tokens':sum(x.get('prompt_tokens',0)+x.get('completion_tokens',0) for x in group)/len(group),
         'mean_injected_memory_tokens':sum(x.get('memory_stats',{}).get('memory_tokens_injected',0) for x in group)/len(group),
         'mean_entries':sum(x.get('memory_stats',{}).get('entries',0) for x in group)/len(group)}
        for (memory,order),group in sorted(groups.items())]
print(json.dumps(result,indent=2))
