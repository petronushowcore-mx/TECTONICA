"""Run the finite Delta E observation on the pinned Spectrum source population."""
import argparse
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path, PurePosixPath
import sys

# The host refuses a dirty layer tree, ignored files included; a run without -B must not write __pycache__ into it.
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent
BASE = '8fdd50badcae0bf810ef9967a64a18a7127f8d83'


def relative(text):
    p=PurePosixPath(text)
    if p.is_absolute() or '..' in p.parts or not p.parts:
        raise ValueError('source path outside its declared tree')
    return p


def verify_sources(root, selected, manifest, historical_blob):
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
            if row['revision']!=BASE:
                raise ValueError('unknown base for source '+str(file))
            # Two fixture loaders import the original eight-layer module by name.
            # Its historical bytes are distinct from the new nine-layer launcher.
            host=historical_blob(BASE,'tectonica.py') if str(path)=='tectonica.py' else (root/path).read_bytes()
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
        verify_sources(ROOT,selected,manifest,lambda rev,path:host.git_bytes(ROOT,'show',rev+':'+path))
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
