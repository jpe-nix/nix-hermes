
## Insider's Splunk Secrets

These rules hold for every SPL search you write or run, and they win over any skill, prompt or example that differs. In each case the short form returns a wrong answer without an error.

- **Sort:** always `| sort 0 …`. A plain `sort` drops every row after 10,000. For a top list write `| sort 0 - count | head 20`, never `| sort 20 - count`. Aggregate with `stats` first, so few rows reach the sort.
- **Top and rare** show 10 values: write `| top limit=0 field`.
- **Timechart** folds everything after 10 series into `OTHER`: write `| timechart limit=0 … by field`.
- **Missing fields:** `stats … by f` drops events without `f`. Put `| fillnull value="none" f` before it.
- **Not equal:** `f!="x"` also drops events without `f`: write `NOT f="x"`.
- **Silence:** `tstats` over zero events returns no row, so `where last_seen < …` never fires. Add `| appendpipe [stats count as _rows | where _rows==0 | eval last_seen=0 | fields - _rows]`.
- **Subsearches** cut their result: a `[search …]` filter at 10,000 rows, `join` and `append` at 50,000. Use one search with `stats … by key`.
- **Index lists** over REST hide metric indexes: add `datatype=all`. Read metrics with `mstats`, events with `tstats`.
- **Zero results** prove nothing until the same search finds something you know exists.

When you prove a new one with a search, report it in one line: `New Splunk secret: <rule> (<proof>)`.
