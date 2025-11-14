# queuectl/cli.py
import click
from queuectl.storage import init_db, enqueue_job, list_jobs, get_job, set_config, get_config
from queuectl.models import Job
from queuectl.worker import start_workers, stop_workers
import time
import json

init_db()

@click.group()
def cli():
    pass

@cli.command()
@click.argument('job_json')
def enqueue(job_json):
    """Enqueue a job: queuectl enqueue '{"command":"sleep 2","max_retries":3,"id":"job1"}'"""
    try:
        data = json.loads(job_json)
    except Exception as e:
        click.echo(f"invalid json: {e}")
        raise SystemExit(1)
    job = Job(
        id=data.get("id") or None,
        command=data["command"],
        max_retries=int(data.get("max_retries", 3))
    )
    enqueue_job(job)
    click.echo(f"enqueued job {job.id}")

_worker_procs = []

@cli.group()
def worker():
    pass

@worker.command("start")
@click.option("--count", default=1, help="number of worker processes")
@click.option("--backoff-base", default=2, help="exponential backoff base")
def worker_start(count, backoff_base):
    global _worker_procs
    if _worker_procs:
        click.echo("workers already running in this process (only single-process manager supported)")
        return
    _worker_procs = start_workers(count, backoff_base)
    click.echo(f"started {count} worker(s). Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop_workers(_worker_procs)
        click.echo("workers stopped")

@worker.command("stop")
def worker_stop():
    # For this simple implementation we only support stopping when managed within same process
    click.echo("Use Ctrl+C in the running worker process to stop (or implement PID-based stopper).")

@cli.command()
def status():
    jobs = list_jobs()
    counts = {}
    for j in jobs:
        counts[j["state"]] = counts.get(j["state"], 0) + 1
    click.echo("Job counts by state:")
    for k, v in counts.items():
        click.echo(f"  {k}: {v}")
    # Simple worker count display: we don't have a central daemon to track workers cross-process

@cli.command()
@click.option("--state", default=None, help="filter by state")
def list(state):
    jobs = list_jobs(state)
    for j in jobs:
        click.echo(json.dumps(j))

@cli.group()
def dlq():
    pass

@dlq.command("list")
def dlq_list():
    jobs = list_jobs("dead")
    for j in jobs:
        click.echo(json.dumps(j))

@dlq.command("retry")
@click.argument("job_id")
def dlq_retry(job_id):
    j = get_job(job_id)
    if not j:
        click.echo("job not found")
        return
    if j["state"] != "dead":
        click.echo("job not in DLQ")
        return
    # reset attempts and set pending
    j_obj = Job(
        id=j["id"],
        command=j["command"],
        state="pending",
        attempts=0,
        max_retries=j["max_retries"]
    )
    enqueue_job = enqueue_job  # reuse
    from queuectl.storage import save_job
    save_job(j_obj)
    click.echo(f"job {job_id} requeued")

@cli.group()
def config():
    pass

@config.command("set")
@click.argument("key")
@click.argument("value")
def config_set(key, value):
    set_config(key, value)
    click.echo(f"config {key} = {value}")

@config.command("get")
@click.argument("key")
def config_get(key):
    v = get_config(key)
    click.echo(v)

if __name__ == "__main__":
    cli()
