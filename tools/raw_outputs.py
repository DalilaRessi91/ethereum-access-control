"""Raw outputs of the detectors, one archive per tool: results/raw/<tool>.tar.xz (smartbugs holds Mando and CCC).
The tools write one or more files per input in results/raw/<tool>/ (not versioned) and skip the inputs already present.
    python3 tools/raw_outputs.py unpack [tool ...]   recreate the folders, to read the outputs or before running a tool again
    python3 tools/raw_outputs.py pack [tool ...]     rebuild the archives from the folders; the analysis reads only the archives
"""
import glob, os, sys, tarfile
RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results', 'raw')


def archives(tools=()):
    paths = sorted(glob.glob(os.path.join(RAW, '*.tar.xz')))
    return [p for p in paths if not tools or os.path.basename(p)[:-7] in tools]


def unpack(tools=(), target=RAW):
    for path in archives(tools):
        with tarfile.open(path) as t:
            for m in t:  # files already in the folder (a new run) are kept
                if not os.path.exists(os.path.join(target, m.name)):
                    t.extract(m, target, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))


def normalized(m):  # the archive depends only on names and contents
    m.mtime = m.uid = m.gid = 0; m.uname = m.gname = ''; m.mode = 0o644
    return m


def pack(tools=()):
    for tool in tools or sorted(d for d in os.listdir(RAW) if d != 'llm' and os.path.isdir(os.path.join(RAW, d))):
        files = sorted(f for f in glob.glob(os.path.join(RAW, tool, '**'), recursive=True) if os.path.isfile(f))
        path = os.path.join(RAW, tool + '.tar.xz')
        if os.path.exists(path):
            with tarfile.open(path) as t:
                lost = {m.name for m in t if m.isfile()} - {os.path.relpath(f, RAW) for f in files}
            if lost:
                sys.exit(f'{len(lost)} outputs of {tool}.tar.xz are not in {tool}/: run unpack first')
        with tarfile.open(path, 'w:xz') as t:
            for f in files:
                t.add(f, os.path.relpath(f, RAW), filter=normalized)
        print(len(files), 'files ->', os.path.basename(path))


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('pack', 'unpack'):
        sys.exit(__doc__)
    {'pack': pack, 'unpack': unpack}[sys.argv[1]](sys.argv[2:])
