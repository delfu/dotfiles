"""ECC PostToolUse for local Codex on macOS. No telemetry, shell, credentials or saved state."""
import pwd, difflib, fnmatch, hashlib, json, os, re, stat, subprocess, sys, tempfile, time
from pathlib import Path as P
HASHES = {
  "typescript@5.7.3": {
    "lib/_tsc.js": "66c4607764c07c9abdc75add38ff4fec3ec6d8434ca36dfd2d1906ce59e926b0"
  },
  "typescript@5.9.3": {
    "lib/_tsc.js": "e8f349eabd48486bdb2bf9dc1a00c89d58297270c54b745838879e2859194419"
  },
  "typescript@6.0.3": {
    "lib/_tsc.js": "1c59e77a54b186ec43fa7f3e0d3c4bb15ca5eb5ba43e96b1d3a267139eddd3e3"
  },
  "typescript-darwin-arm64@7.0.2": {
    "lib/tsc": "a82f731365ad69d5c4c15f5e18fba4584bf3b7b839960172a76c3462b5114bf2"
  },
  "typescript-darwin-arm64@7.1.2": {
    "lib/tsc": "e3da09cd5f0df936cc6d15af4ec891be4cddcfe1787d4657afd576847cf45d29"
  },
  "prettier@3.6.2": {
    "standalone.js": "ba70f21ca5f09b5360c395ec01aa14c3d3de40f0b6f4eac73f77269bec858e12",
    "plugins/babel.js": "ed8ef1fe8ed16810e2aa7797bfa44bfd52189b05397ab75df53c2f53ec575439",
    "plugins/estree.js": "a2f0292b137e3cf0d20ff24f33abf4b116973b730d6ede47135e14fc047f0648",
    "plugins/typescript.js": "bc9529b9d5f1436de3fa9b6b7a51fcc4de7bc0a1a9d66e55beabcaab2f08e46b"
  },
  "prettier@3.7.4": {
    "standalone.js": "32995b95337789dd0f0fc2b2c47d4176de66f661fc46c20e9e8d9102be1d578d",
    "plugins/babel.js": "d8134147310645c886009fb48662c927de2c290bcb8220c793671ae6e09be000",
    "plugins/estree.js": "7fef3cc4bfd4fe20d61bb095888d3710018f90c227dfe471e0d19eb0731f9277",
    "plugins/typescript.js": "f0b0a73ecef9608f92d388cefd4f8fc82c14a6c01b2fcf91c252093f29743f2d"
  },
  "prettier@3.8.1": {
    "standalone.js": "28e0b61702ee501a935f607a718511bd0a936a66d4be3a14303c556fb808af00",
    "plugins/babel.js": "d8134147310645c886009fb48662c927de2c290bcb8220c793671ae6e09be000",
    "plugins/estree.js": "7fef3cc4bfd4fe20d61bb095888d3710018f90c227dfe471e0d19eb0731f9277",
    "plugins/typescript.js": "f0b0a73ecef9608f92d388cefd4f8fc82c14a6c01b2fcf91c252093f29743f2d"
  },
  "prettier@3.8.5": {
    "standalone.js": "9aee9c70f4a10c88ae7c445911362c0887885e8423573916b757fc168041f6c4",
    "plugins/babel.js": "d8134147310645c886009fb48662c927de2c290bcb8220c793671ae6e09be000",
    "plugins/estree.js": "7887e08266d449d1feb765fc57647a729e2be5904daad64d6eda38b9039d0f32",
    "plugins/typescript.js": "f0b0a73ecef9608f92d388cefd4f8fc82c14a6c01b2fcf91c252093f29743f2d"
  },
  "prettier@3.9.6": {
    "standalone.js": "0c1acd3ad53d96bb66a4c530e4eb6240693f37dd0ecb81f51920edffa8c05567",
    "plugins/babel.js": "5249a89653aae718f7a0fb94577a09768f18b865df832cfe68d8158c8207af5c",
    "plugins/estree.js": "c40a07fa1f5973a3bc56f4f4f9d0a18593a8a6954332bccdbf01bcbbc89fc2ef",
    "plugins/typescript.js": "c52c241a19c82df43b15921fb652f034132fd58b9772e99248e3c2a278f8e972"
  },
  "prettier@3.10.1": {
    "standalone.js": "de3f2d161cca96802c4c511acb17d11a64ae0ba43be8ddcda5b7df48829c97b0",
    "plugins/babel.js": "78ec0c9b08128b8d01e79a1b1f67dda19ac099cf5fd82b7d601308b4047e8de3",
    "plugins/estree.js": "345cae914870a386045a4b951e3954287149e502c791d23125b548246911152f",
    "plugins/typescript.js": "9c1b3055e18e29378c3f147d9c7967801f6a2405db3fc85a4b08a0f4c484ff24"
  }
}
PROFILE = r'''(version 1)
(allow default)
(deny network*)
(deny file-write*)
(deny file-read-data (subpath "/Users") (subpath "/Volumes") (subpath "/private/var/folders") (subpath "/private/tmp"))
(allow file-read-data (subpath (param "ROOT")) (subpath "/System") (subpath "/usr") (subpath "/opt/homebrew") (subpath "/private/var/db") (subpath "/dev") (subpath "/Library/Apple") (subpath "/private/etc"))
(deny file-read-data (regex #"/[.](env|ssh|aws|npmrc|netrc|git|gnupg|codex|claude|secrets|pypirc|yarnrc|docker|kube)(/|$|[.])"))
(allow file-write-data (literal "/dev/null"))
(deny process-fork)
(deny file-read-data (regex #"/(id_rsa|id_ed25519|credentials[.]json|secrets[.]json)$") (regex #"[.](pem|p12|pfx|key)$"))
'''
NODE='/opt/homebrew/bin/node'
BOUND=524288
DEADLINE=time.monotonic()+12
TYPES={'.ts','.tsx','.mts','.cts'}
SOURCE=TYPES|{'.js','.jsx','.mjs','.cjs'}
SKIP={'node_modules','vendor','coverage','build','out','dist','target','generated','__snapshots__'}
FORMAT=r"""
const [dir,parser]=process.argv.slice(1);
const {source,options}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const load=path=>require(dir+'/'+path+'.js');
const prettier=load('standalone');
prettier.format(source,{...options,parser,plugins:[load('plugins/'+parser),load('plugins/estree')]})
 .then(text=>process.stdout.write(text)).catch(()=>{process.exitCode=1});
"""
class Skip(Exception): pass
def safe_file(p,root,limit=BOUND):
    info=p.lstat()
    return (stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size<=limit
            and p.is_relative_to(root) and p.resolve()==p)
def small(p,root):
    if not safe_file(p,root): raise Skip()
    return p.read_bytes().decode('utf8')
def parents(start,root):
    while start.is_relative_to(root):
        yield start
        if start==root: return
        start=start.parent
def nearest(start,root,name):
    for d in parents(start,root):
        f=d/name
        if f.exists():
            if not safe_file(f,root): raise Skip()
            return f
def package(start,root,name):
    for d in parents(start,root):
        folder=d/'node_modules'/name
        if folder.exists():
            folder=folder.resolve()
            if not folder.is_relative_to(root) or 'node_modules' not in folder.relative_to(root).parts: raise Skip()
            manifest=folder/'package.json'
            if manifest.resolve()!=manifest or not manifest.is_file() or manifest.stat().st_size>BOUND: raise Skip()
            meta=json.loads(manifest.read_bytes())
            if meta.get('name')!=name: raise Skip()
            return folder,meta['version']
    raise Skip()
def verified(folder,key):
    files=HASHES.get(key)
    if not files: raise Skip()
    for rel,digest in files.items():
        path=folder/rel
        if path.resolve()!=path or not path.is_file() or path.stat().st_size>48*1024*1024: raise Skip()
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest: raise Skip()
def run(root,cmd,payload=None):
    seconds=min(8,DEADLINE-time.monotonic())
    if seconds<0.3: raise Skip()
    return subprocess.run(['/usr/bin/sandbox-exec','-D','ROOT='+str(root),'-p',PROFILE,*map(str,cmd)],
          input=payload or b'',stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=seconds,cwd='/',
          env={'HOME':'/var/empty','PATH':'/usr/bin:/bin','LANG':'en_US.UTF-8','GOMAXPROCS':'2'})
def options(file,root):
    opts=None
    for d in parents(file.parent,root):
        for name in ('.prettierignore','.gitignore'):
            if (d/name).exists():
                rel=file.relative_to(d).as_posix()
                for line in small(d/name,root).splitlines():
                    pat=line.strip().strip('/')
                    if not pat or pat.startswith(('#','!')): continue
                    if any(c in pat for c in ('[','\\','{')): raise Skip()
                    if any(fnmatch.fnmatchcase(x,pat) or fnmatch.fnmatchcase(x,'*/'+pat)
                           or fnmatch.fnmatchcase(x,pat.removeprefix('**/')) for x in [rel,*rel.split('/'),*(str(y) for y in P(rel).parents)]): raise Skip()
        if opts is not None: continue
        pkg=d/'package.json'
        if pkg.exists(): opts=json.loads(small(pkg,root)).get('prettier')
        for name in ('.prettierrc','.prettierrc.json'):
            if (d/name).exists(): opts=json.loads(small(d/name,root))
        for pattern in ('.prettierrc.*','prettier.config.*'):
            if any(p.name!='.prettierrc.json' for p in d.glob(pattern)): raise Skip()
        if (d/'.editorconfig').exists() and opts is None: raise Skip()
    if opts is None: opts={}
    if not isinstance(opts,dict) or set(opts)-{'printWidth','tabWidth','useTabs','semi','singleQuote','jsxSingleQuote',
       'quoteProps','trailingComma','bracketSpacing','bracketSameLine','arrowParens','endOfLine','singleAttributePerLine',
       'objectWrap','experimentalTernaries','experimentalOperatorPosition'}: raise Skip()
    if any(type(v) not in (int,str,bool) or (isinstance(v,int) and abs(v)>1024) for v in opts.values()): raise Skip()
    return opts
def save(file,root,before,after):
    # Keep unrelated local changes and never follow a link when replacing a file.
    if len(after.encode())>2*BOUND: raise Skip()
    fd,tmp=tempfile.mkstemp(dir=file.parent,prefix='.ecc-',suffix='.tmp')
    try:
        with os.fdopen(fd,'wb') as stream: stream.write(after.encode())
        if small(file,root)!=before or file.stat().st_uid!=os.getuid() or not os.access(file,os.W_OK): raise Skip()
        os.chmod(tmp,stat.S_IMODE(file.stat().st_mode)&0o777)
        os.replace(tmp,file)
    finally:
        P(tmp).unlink(missing_ok=True)
def format_one(file,root,source,introduced,created,confirmed):
    folder,version=package(file.parent,root,'prettier')
    opts=options(file,root)
    verified(folder,'prettier@'+version)
    parser='typescript' if file.suffix in TYPES else 'babel'
    result=run(root,[NODE,'--permission','--allow-fs-read='+str(folder),'-e',FORMAT,folder,parser],
               json.dumps(dict(source=source,options=opts)).encode())
    if result.returncode: raise Skip()
    after=result.stdout.decode()
    if not after or after==source: return 'unchanged'
    if not confirmed or len(source.splitlines())>5000: return 'suggest'
    if not created:
        before=source.splitlines(keepends=True)
        introduced=set(introduced)
        from collections import Counter
        counts=Counter(source.splitlines())
        changes=difflib.SequenceMatcher(None,before,after.splitlines(keepends=True))
        for tag,i,j,_,_ in changes.get_opcodes():
            if tag=='equal': continue
            if i==j or any(line.rstrip('\r\n') not in introduced for line in before[i:j]): return 'suggest'
            if any(counts[line.rstrip('\r\n')]!=1 for line in before[i:j]): return 'suggest'
    save(file,root,source,after)
    return 'formatted'
def check(config,root,targets):
    folder,version=package(config.parent,root,'typescript')
    if version.startswith('7.'):
        native,v=package(folder.parent.parent,root,'@typescript/typescript-darwin-arm64')
        if v!=version: raise Skip()
        verified(native,'typescript-darwin-arm64@'+v)
        args=[native/'lib/tsc']
    else:
        verified(folder,'typescript@'+version)
        args=[NODE,'--permission','--allow-fs-read='+str(root),'--allow-fs-write=/dev/null',folder/'lib/_tsc.js']
    res=run(root,[*args,'--noEmit','--incremental','--tsBuildInfoFile','/dev/null','--pretty','false',
                  '--listFiles','--project',config])
    lines=res.stdout.decode('utf8',errors='replace').splitlines()
    codes=[m[1] for l in lines if (m:=re.search(r'error (TS\d{3,6}):',l))]
    if res.returncode and not codes: raise Skip()
    note='TypeScript '+('reported '+str(len(codes))+' project errors ('+', '.join(sorted(set(codes))[:5])+')' if codes else 'passed for the project')
    if any(str(p) not in lines for p in targets): note+=' — some changed files were outside the checked inputs'
    return note
def handle(event):
    if event.get('hook_event_name')!='PostToolUse' or event.get('tool_name')!='apply_patch': return
    root=P(event['cwd'])
    if not root.is_absolute() or root.resolve()!=P.cwd().resolve(): return
    root=root.resolve()
    home=P(pwd.getpwuid(os.getuid()).pw_dir).resolve()
    if root==home or not root.is_relative_to(home) or root.is_relative_to(home/'Library'): return
    if any((x.startswith('.') and x not in {'.worktree','.worktrees'}) or x in SKIP for x in root.relative_to(home).parts): return
    if not any((root/name).exists() for name in ('.git','package.json','tsconfig.json','node_modules')): return
    patch=event['tool_input']['command']
    response=event.get('tool_response','')
    if isinstance(response,dict): response=response.get('output','')
    if not isinstance(response,str): response=''
    if 'Success. Updated the following files:' not in response: response=''
    changed=set(response.splitlines())
    files={}
    for section in re.split(r'(?m)^\*\*\* (?=(?:Add|Update|Delete) File: )',patch)[1:]:
        head,_,body=section.partition('\n')
        action,name=head.split(' File: ',1)
        if action=='Delete': continue
        if body.startswith('*** Move to: '): name=body.splitlines()[0].removeprefix('*** Move to: ')
        p=root/name
        if not p.is_relative_to(root) or p.suffix not in SOURCE or p.name.endswith(('.min.js','.generated.ts')): continue
        if any(x.startswith('.') or x in SKIP or x=='..' for x in p.relative_to(root).parts): continue
        if not p.exists() or not safe_file(p,root): continue
        adds=[s[1:] for s in body.splitlines() if s.startswith('+')]
        confirmed=any(k+' '+path in changed for path in (name,str(p),str(p.relative_to(root))) for k in ('M','A'))
        files[p]=(adds,action=='Add',confirmed)
    if not files: return
    notes=[]
    configs={}
    totals={'formatted':0,'unchanged':0,'skip':0,'suggest':0}
    markers=logs=0
    for p,(adds,created,confirmed) in list(files.items())[:12]:
        markers+=sum(bool(re.match(r'^(?:<{7}|={7}|>{7})(?:\s|$)',l)) for l in adds)
        logs+=sum(bool(re.search(r'\bconsole\s*\.\s*log\s*\(|^\s*debugger\b',l)) for l in adds)
        try:
            source=small(p,root)
            if created and source.splitlines()!=adds: confirmed=False
            totals[format_one(p,root,source,adds,created,confirmed)]+=1
        except Exception: totals['skip']+=1
        if p.suffix in TYPES:
            try: config=nearest(p.parent,root,'tsconfig.json')
            except Exception: config=None
            configs.setdefault(config,[]).append(p)
    if totals['formatted']: notes.append('Prettier formatted '+str(totals['formatted'])+' file(s). Recheck the diff')
    if totals['suggest']: notes.append('Formatting differences left for manual review to protect unrelated lines')
    if totals['skip']: notes.append('Prettier skipped for '+str(totals['skip'])+' file(s) due to missing or unsupported tools, configuration, exclusions or errors')
    if markers: notes.append(str(markers)+' possible merge marker(s) added')
    if logs: notes.append(str(logs)+' possible console.log or debugger statement(s) added')
    for config,targets in list(configs.items())[:3]:
        try:
            if not config: raise Skip()
            notes.append(check(config,root,targets))
        except Exception: notes.append('TypeScript skipped or incomplete. Check the local compiler, config and time limit')
    if len(files)>12 or len(configs)>3: notes.append('Large patch, remaining checks skipped')
    return '. '.join(notes).replace('1 project errors','1 project error')
if __name__=='__main__':
    try:
        raw=sys.stdin.buffer.read(4*1024*1024+1)
        note=handle(json.loads(raw)) if len(raw)<=4*1024*1024 else 'Oversized event skipped'
    except Exception: note='Unsupported event or local check failed'
    if note: print(json.dumps({'hookSpecificOutput':{'hookEventName':'PostToolUse','additionalContext':'ECC local checks. '+note+'.'}}))
