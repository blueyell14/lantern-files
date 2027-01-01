"""Shares frames between machines: each keeps taking the next few frames nobody has taken, until none are left.
GitHub's machines differ up to 2x in speed, so equal shares would leave the fast ones waiting for the slowest.
A batch is taken by creating the git ref refs/claims/<run>/<batch>; GitHub lets only one machine create it. The ref points at
a commit that is the same every time for one machine, so a machine that restarts finds the batches it had and draws them again.
render3d.yml deletes the refs when the video is finished."""
import os, subprocess, time
def git(*a, **k): return subprocess.run(['git', *a], capture_output=True, text=True, **k)
def must(*a, **k):
    for wait in (2, 5, 15, 40, None):
        r = git(*a, **k)
        if not r.returncode: return r.stdout.strip()
        if wait is None: raise SystemExit(f"git {a[0]} failed: {r.stderr[-400:]}")
        time.sleep(wait)
def choose(n, taken, last, me, of):
    """The batch after my last one (same scene, nothing to rebuild); else the middle of the biggest stretch nobody is near."""
    if last is None and me*n//of not in taken: return me*n//of
    if last is not None and last+1 < n and last+1 not in taken: return last+1
    gaps, a = [], None
    for u in range(n+1):
        free = u < n and u not in taken
        if free and a is None: a = u
        if not free and a is not None: gaps.append((u-a, a)); a = None
    if gaps: k, a = max(gaps); return a+k//2
def take(frames, me, of):
    size = max(5, -(-len(frames)//240)); batches = [frames[i:i+size] for i in range(0, len(frames), size)]
    run = f"refs/claims/{os.environ['GITHUB_RUN_ID']}"; who = {f'GIT_{a}_{b}': v for a in ('AUTHOR', 'COMMITTER') for b, v in (('NAME', 'render'), ('EMAIL', 'render@localhost'), ('DATE', '2026-01-01T00:00:00Z'))}
    mine = must('commit-tree', must('hash-object', '-w', '-t', 'tree', '--stdin', input=''), '-m', f'{run} machine {me}', env={**os.environ, **who})
    claims = lambda: {int(ref.rsplit('/', 1)[1]): sha for sha, ref in (l.split() for l in must('ls-remote', 'origin', run+'/*').splitlines())}
    for u in sorted(u for u, sha in claims().items() if sha == mine): yield batches[u]      # after a restart
    last, lost = None, 0
    while True:
        taken = claims(); u = choose(len(batches), taken, last, me, of)
        if u is None: return
        r = git('push', '-q', f'--force-with-lease={run}/{u}:', 'origin', f'{mine}:{run}/{u}')
        if r.returncode and claims().get(u) != mine:          # another machine was quicker, or GitHub did not answer
            lost += 1
            if lost > 60: raise SystemExit(f'cannot take frames: {r.stderr[-400:]}')
            time.sleep(1+me*.15); continue
        lost = 0; last = u; yield batches[u]
