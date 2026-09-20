# Token / Context Efficiency

Track when available:
- input/output/total tokens;
- tokens per completed task;
- tokens per verified task;
- Control load ratio;
- coordination ratio;
- Team Sync overhead;
- repeated context estimate;
- retrieval volume/utilization;
- context budget variance;
- rework/failed-attempt tokens.

Every metric carries provenance: `MEASURED`, `ESTIMATED`, or `HEURISTIC`.

Initial alert thresholds are provisional and must be calibrated from real project data. Complexity Gate should review persistent overruns, rising coordination cost, or repeated-context growth.
