"""Run the finite Delta E observation on the pinned Spectrum source population."""
import argparse
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path, PurePosixPath
import re
import sys

# The host refuses a dirty layer tree, ignored files included; a run without -B must not write __pycache__ into it.
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent
BASE = '8fdd50badcae0bf810ef9967a64a18a7127f8d83'
FULL_COMMIT = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')


def source_rows(manifest, fields=('work', 'revision', 'file', 'path', 'sha256')):
    """The Delta E source record, checked before any of its fields is used.

    The record must be a list, and each row an object with a string value for each named field;
    otherwise this refuses with ValueError, a record that is not a list named apart from a row.
    """
    if type(manifest) is not list:
        raise ValueError('the Delta E source record is not a list of rows')
    if any(type(row) is not dict or any(type(row.get(name)) is not str for name in fields) for row in manifest):
        raise ValueError('the Delta E source record has a row without a string '
                         + ', '.join(fields[:-1]) + ' and ' + fields[-1])
    return manifest


def spectrum_revisions(manifest):
    """The Spectrum commits that the Delta E source record names, sorted.

    Every row must be an object with a string work and revision, so a malformed record
    refuses here with ValueError before any revision is compared or sorted.
    """
    source_rows(manifest, ('work', 'revision'))
    return sorted({row['revision'] for row in manifest if row['work']=='Spectrum'})


def blob_reader(host, root):
    """Read path in the commit revision names, from root's Git objects.

    None when Git's object-type lookup fails: no object of that name, or no repository at
    root. A revision:path lookup also resolves a tree,
    so the object must first be a commit; a commit without the path refuses with Git's
    own diagnostic.
    """
    def git(*args):
        try:
            return host.git_bytes(root, *args)
        except host.Refusal as error:
            if not str(error).startswith('GIT_FAILED'):
                raise
            return error
    def read(revision, path):
        kind = git('cat-file', '-t', revision)
        if isinstance(kind, Exception):
            return None
        if kind.strip() != b'commit':
            raise ValueError('recorded revision is not a commit: '+revision)
        body = git('cat-file', 'blob', revision+':'+path)
        if isinstance(body, Exception):
            raise ValueError('recorded revision does not contain '+path+': '+str(body))
        return body
    return read


def relative(text):
    p=PurePosixPath(text)
    if p.is_absolute() or '..' in p.parts or not p.parts:
        raise ValueError('source path outside its declared tree')
    return p


def verify_sources(root, selected, manifest, historical_blob):
    source_rows(manifest)
    layer=root/'layers/DeltaE/self_observation/test_sources'
    expected={p.relative_to(layer).as_posix() for p in layer.rglob('*') if p.is_file() and
              (p.suffix=='.py' or p.name=='emergence_certificate.json')}
    recorded=[r['file'] for r in manifest]
    if set(recorded)!=expected or len(recorded)!=len(expected) or not recorded:
        raise ValueError('source binding population differs')
    checked=set()
    for row in manifest:
        file,work,path=relative(row['file']),row['work'],relative(row['path'])
        preserved=(layer/file).read_bytes()
        if hashlib.sha256(preserved).hexdigest()!=row['sha256']:
            raise ValueError('recorded source differs: '+str(file))
        if work=='Spectrum':
            revision=row['revision']
            if type(revision) is not str or not FULL_COMMIT.fullmatch(revision):
                raise ValueError('source revision is not a full commit id: '+str(file))
            # Two fixture loaders import the original eight-layer launcher by name; its
            # copies keep the historical base commit, whose bytes differ from the current launcher.
            if str(path)=='tectonica.py' and revision!=BASE:
                raise ValueError('unknown base for source '+str(file))
            # The row names its origin: the named commit must hold exactly the retained bytes.
            recorded=historical_blob(revision,str(path))
            if recorded is None:
                raise ValueError('recorded revision is not available: '+revision+' for '+str(file))
            if recorded!=preserved:
                raise ValueError('recorded revision does not hold the retained bytes: '+str(file))
            host=preserved if str(path)=='tectonica.py' else (root/path).read_bytes()
            checked.add('ProbeVI' if str(path).startswith('layers/ProbeVI/') else 'Spectrum')
        else:
            directory,revision=selected[work]
            if row['revision']!=revision:
                raise ValueError('wrong selected revision: '+work)
            host=(directory/path).read_bytes()
            checked.add(work)
        if host!=preserved:
            raise ValueError('host/retained source mismatch: '+str(file))
    if checked != {'XIV','XV','Person','Identity','PoA','DoubleFibre','NCNC','ProbeVI','Spectrum'}:
        raise ValueError('incomplete native source coverage')


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observations',action='store_true',help='print observer and diagnostic records')
    args=parser.parse_args(argv)
    spec=spec_from_file_location('_spectrum_observation_host',ROOT/'tectonica.py')
    host=module_from_spec(spec);spec.loader.exec_module(host)
    try:
        selected=host.checked_layers(ROOT)
        layer=selected['DeltaE'][0]
        manifest=json.loads((layer/'sources.json').read_bytes())
        verify_sources(ROOT,selected,manifest,blob_reader(host,ROOT))
        sys.path.insert(0,str(layer/'self_observation'))
        import spectrum_observation
        result=spectrum_observation.run()
        public={key:result[key] for key in ('acting_mask','selected')}
        print(json.dumps(result if args.observations else public,sort_keys=True))
        return 0
    except (host.Refusal,ValueError,OSError,KeyError,ImportError) as error:
        print('Delta E: '+str(error),file=sys.stderr)
        return 2


if __name__=='__main__':
    raise SystemExit(main())
