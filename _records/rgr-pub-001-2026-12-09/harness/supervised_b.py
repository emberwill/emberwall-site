"""Two-process PRIVATE restart rehearsal. Never uses a live transport."""
import argparse
import csv
import os
import subprocess
from pathlib import Path
from pubharness.core import ROOT, Hold, append, digest, lock, read_json, rows, stamp, writable, write_json
from pubharness.transport_b import Intent


def crash(directory):
    """Exit after local mock applies action, before acknowledgement is journalled."""
    directory = writable(directory)
    def apply():
        write_json(directory / 'mock-remote.json', {'id':'restart-test', 'state':'published', 'submissions':1}, exclusive=True)
        os._exit(23)
    Intent(directory, 'restart-test', {'mock':'exact'}).run(apply, lambda prior:None)


def inspect(directory):
    directory = writable(directory)
    path = directory / 'restart-test-lock/.lock'
    return {'kind':'DRILL', 'pid':int(path.read_text()) if path.exists() else None,
            'intents':rows(directory/'restart-test.jsonl'),
            'mock_remote':read_json(directory/'mock-remote.json') if (directory/'mock-remote.json').exists() else 'unknown',
            'monitoring':'absent while stopped; Will is responsible for checking every five minutes'}


def resume(directory, pid, operator, runner=subprocess.run):
    directory = writable(directory)
    value = inspect(directory)
    if operator != 'Will' or value['pid'] != pid:
        raise Hold('Will must identify the exact stopped process before archiving its lock')
    result = runner(['tasklist','/FI','PID eq ' + str(pid),'/FO','CSV','/NH'],capture_output=True,timeout=30)
    if result.returncode or any(len(row)>1 and row[1] == str(pid) for row in csv.reader(result.stdout.decode().splitlines())):
        raise Hold('Process still running or process status unknown; do not clear its lock')
    path=directory/'restart-test-lock/.lock'
    archive=directory/'lock-archive'/('stopped-'+str(pid)+'-'+str(__import__('time').time_ns())+'.txt')
    archive.parent.mkdir(exist_ok=True)
    # Both verified paths are inside the exact qualification directory.
    path.rename(archive)
    append(directory/'restart-events.jsonl',{'at':stamp(),'principal':'Will','stopped_pid':pid,'archived_lock':str(archive)})
    def no_submit():
        raise Hold('Restart must never repeat the already applied mock action')
    def reconcile(prior):
        remote=read_json(directory/'mock-remote.json')
        if remote != {'id':'restart-test','state':'published','submissions':1}:
            raise Hold('Unknown local mock state')
        return remote
    return Intent(directory,'restart-test',{'mock':'exact'}).run(no_submit,reconcile)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',required=True)
    p.add_argument('command',choices=['crash','inspect','resume'])
    p.add_argument('--operator',choices=['Will'])
    p.add_argument('--stopped-pid',type=int)
    a=p.parse_args();d=writable(a.directory)
    if not d.is_relative_to((ROOT/'work').resolve()):raise Hold('Private work directory required')
    if a.command=='crash':crash(d)
    elif a.command=='inspect':print(__import__('json').dumps(inspect(d),indent=2))
    else:print(__import__('json').dumps(resume(d,a.stopped_pid,a.operator),indent=2))


if __name__=='__main__':main()
