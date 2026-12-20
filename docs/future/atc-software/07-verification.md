# Verification

## What was done

The original, unmodified `TBACKUP.COM`, `TRESTORE.COM` and `TDIR.COM` were run in a CPU emulator (Unicorn). Python code
stood in for DOS, the disk and the tape drive. Calls to the programs' own tape driver were intercepted, so **the driver's
hardware code did not run**.

For each case, `TBACKUP` wrote a simulated tape, then `TDIR` and `TRESTORE` read it back.

| Case | Tapes | Restored files | TDIR |
|---|---|---|---|
| One tape | 1 | Identical | Correct |
| Tape ends between files | 2 | Identical | Correct |
| Same, at a different point, with class code 513 | 2 | Identical | Correct |
| Tape ends within a file | 4 | Identical | **Garbage after the split** (original bug) |
| Second backup added with `/A` | 1 | Identical | Correct |

"Identical" covers contents, dates and times. The five test files were 14, 0, 32,768, 70,005 and 95 bytes, one in a
subdirectory and one read-only. The append case used three of them.

## What this does not show

- Anything about the card, drive, real tapes or timing
- `/M`, `/D`, `/DISKS`, `/EX`, `/FAST` or `/STREAM`
- Read errors, tapes loaded out of order, or any version but 3.2f
- `DT`, `TDUMP`, `TCOPY`, `SEISMIC`, `SCRATCH`, `TPOS`, `TDS` or `BPS`
- That the simulated driver matches the real one in every detail

Card details in [05-atc16-hardware.md](05-atc16-hardware.md) come from source and disassembly only.

## Repeat the tests

Save the script below as `verify_tbackup.py` **outside** the original directories, then run:

```
python3 -m venv venv
venv/bin/pip install unicorn
venv/bin/python verify_tbackup.py /path/to/OldDos
```

It only reads the original programs, and keeps the simulated disk and tape in memory. It stops with an error if a
check fails. It is test code, not a base for the replacement library.

Expected output:

```
end-of-tape after None: 1 tape(s), restore identical, TDIR lists 5 files: True
   tape 0 179 95 32768 32768 4469 FM 95 FM 95 32768 FM 95 18 FM 95 95 FM 95 FM FM
end-of-tape after 90000: 2 tape(s), restore identical, TDIR lists 5 files: True
   tape 0 179 95 32768 32768 4469 FM 95 FM 95 32768 FM 95 FM FM
   tape 1 179 95 18 FM 95 95 FM 95 FM FM
end-of-tape after 40000: 2 tape(s), restore identical, TDIR lists 5 files: True
   tape 0 179 95 32768 32768 4469 FM 95 FM FM
   tape 1 179 95 FM 95 32768 FM 95 18 FM 95 95 FM 95 FM FM
end-of-tape after 20000: 4 tape(s), restore identical, TDIR lists 5 files: False
   tape 0 179 95 32768 95 FM 95 FM FM
   tape 1 179 32768 4469 FM 95 FM FM
   tape 2 179 95 FM 95 32768 FM 95 FM FM
   tape 3 179 95 18 FM 95 95 FM 95 FM FM
append: restore identical, volume label unchanged
   tape 0 179 95 95 FM 95 FM 95 18 FM 95 FM FM
```

`FM` is a file mark; numbers are block lengths in bytes.

To disassemble a `.COM` file, use Capstone in 16-bit mode with a load address of `100h`. Data mixed with the code will
show up as nonsense instructions.

## Script

```python
import fnmatch,os,random,struct,sys
from unicorn import *; from unicorn.x86_const import *
A=os.path.join(sys.argv[1] if len(sys.argv)>1 else '.','Atc-16-1','')
FM=None
class Tape:
    def __init__(s,cap=None): s.vols=[[]]; s.v=0; s.p=0; s.cap=cap; s.ops=[]
    @property
    def r(s): return s.vols[s.v]
    def put(s,x): del s.r[s.p:]; s.r.append(x); s.p+=1
    def used(s): return sum(len(x) for x in s.r[:s.p] if x)
class Exit(Exception): pass
class DOS:
    def __init__(s,prog,drv,cb,args,tape,files,dirs,cwd='',kbd='Y',trace=False):
        s.t=tape; s.files=files; s.dirs=dirs; s.cwd=cwd; s.kbd=kbd; s.cb=cb; s.h={}; s.nh=5; s.out=b''; s.seg=0x1000; s.dta=(0x1000,0x80); s.err=None; s.trace=trace; s.unk=set(); s.cnt=0
        u=s.u=Uc(UC_ARCH_X86,UC_MODE_16); u.mem_map(0,0x110000)
        code=open(A+prog,'rb').read(); b=s.seg*16
        u.mem_write(b,b'\xcd\x20'+struct.pack('<H',0x9fff)); tail=(' '+args).encode()
        u.mem_write(b+0x80,bytes([len(tail)])+tail+b'\r'); u.mem_write(b+0x100,code)
        for r in (UC_X86_REG_CS,UC_X86_REG_DS,UC_X86_REG_ES,UC_X86_REG_SS): u.reg_write(r,s.seg)
        u.reg_write(UC_X86_REG_SP,0xfffc)
        u.hook_add(UC_HOOK_INTR,s.intr); u.hook_add(UC_HOOK_CODE,s.drv,begin=b+drv,end=b+drv)
        s.start=b
        try: u.emu_start(b+0x100,0,count=400_000_000)
        except UcError as e:
            if not s.err: s.err=f'{e} at {u.reg_read(UC_X86_REG_CS):x}:{u.reg_read(UC_X86_REG_IP):x}'
    def R(s,n): return s.u.reg_read(getattr(sys.modules['unicorn.x86_const'],'UC_X86_REG_'+n))
    def W(s,n,v): s.u.reg_write(getattr(sys.modules['unicorn.x86_const'],'UC_X86_REG_'+n),v)
    def cf(s,c): f=s.R('EFLAGS'); s.W('EFLAGS',f|1 if c else f&~1)
    def z(s,seg,off): return bytes(s.u.mem_read(seg*16+off,200)).split(b'\0')[0].decode('latin1')
    def path(s,p):
        p=p.upper()
        if p[1:2]==':': p=p[2:]
        if not p.startswith('\\'): p=s.cwd+'\\'+p
        o=[]
        for x in p.split('\\'):
            if x in('','.'): continue
            if x=='..':
                if not o: return None
                o.pop()
            else: o.append(x)
        return ''.join('\\'+x for x in o)
    def stop(s,e=None): s.err=e; s.u.emu_stop()
    def drv(s,u,addr,size,_):
        b=s.start+s.cb; op=u.mem_read(b,1)[0]; seg,n=struct.unpack('<HH',u.mem_read(b+4,4)); t=s.t; e=0; st=0x10
        t.ops.append(op)
        if op==2:
            if t.p>=len(t.r): s.stop('read past end of tape'); return
            x=t.r[t.p]; t.p+=1
            if x is FM: e=1; n=0
            else: u.mem_write(seg*16,x); n=len(x)
        elif op==3: s.cnt=n
        elif op==4: t.put(bytes(u.mem_read(seg*16,s.cnt)))
        elif op==5: t.put(FM)
        elif op==7: t.p=0
        elif op==8:
            t.p=0; t.v+=1
            if t.v==len(t.vols): t.vols.append([])
        elif op==0xb:
            for _ in range(n):
                while t.p<len(t.r) and t.r[t.p] is not FM: t.p+=1
                if t.p>=len(t.r): s.stop('skip past end'); return
                t.p+=1
                if t.p<len(t.r) and t.r[t.p] is FM and n==0xffff: t.p+=1; e=0xc; break
        elif op==0xc:
            for _ in range(n):
                t.p-=1
                while t.p>0 and t.r[t.p] is not FM: t.p-=1
        elif op==0xd:
            for _ in range(n):
                x=t.r[t.p]; t.p+=1
                if x is FM: e=1; break
        elif op==0xe: t.p=max(0,t.p-n)
        elif op not in(0,9,0xa): s.stop(f'tape op {op}'); return
        if t.p==0: st|=0x40
        if t.cap and op in(4,5) and t.used()>t.cap: st|=0x1000
        u.mem_write(b+6,struct.pack('<H',n)); u.mem_write(b+9,bytes([e])+struct.pack('<H',st))
        sp=s.R('SP'); ip=struct.unpack('<H',u.mem_read(s.seg*16+sp,2))[0]; s.W('SP',sp+2); s.W('IP',ip)
    def found(s,lst):
        seg,off=s.dta
        if not lst: s.W('AX',0x12); s.cf(1); return
        name,at,tm,dt,sz=lst[0]; key=id(lst)&0xffff; s.finds=getattr(s,'finds',{}); s.finds[(seg,off)]=lst[1:]
        s.u.mem_write(seg*16+off+0x15,struct.pack('<BHHI',at,tm,dt,sz)+b'\0'); s.u.mem_write(seg*16+off+0x1e,name.encode()+b'\0'); s.cf(0)
    def intr(s,u,n,_):
        if n==0x20: return s.stop()
        if n!=0x21: s.unk.add(hex(n)); return
        ax=s.R('AX'); ah=ax>>8; al=ax&255; bx=s.R('BX'); cx=s.R('CX'); dx=s.R('DX'); ds=s.R('DS'); s.cf(0)
        if s.trace: print(f'int21 {ax:04x} bx{bx:x} cx{cx:x} dx{dx:x}')
        def fail(c): s.W('AX',c); s.cf(1)
        if ah==0x4c or ah==0: s.rc=al; return s.stop()
        if ah==0x30: s.W('AX',0x1e03)
        elif ah in(0x25,): pass
        elif ah==0x35: s.W('BX',0)
        elif ah==0x19: s.W('AX',ax&0xff00|2)
        elif ah==0x0e: pass
        elif ah==0x2a: s.W('CX',1990); s.W('DX',0x0704); s.W('AX',ax&0xff00|3)
        elif ah==0x2c: s.W('CX',0x0D25); s.W('DX',0x2A00)
        elif ah==0x1a: s.dta=(ds,dx)
        elif ah==0x47: u.mem_write(ds*16+s.R('SI'),s.cwd[1:].encode()+b'\0')
        elif ah==0x3b:
            p=s.path(s.z(ds,dx))
            if p is None or p not in s.dirs: fail(3)
            else: s.cwd=p
        elif ah==0x39:
            p=s.path(s.z(ds,dx))
            if p in s.dirs: fail(5)
            else: s.dirs.add(p)
        elif ah==0x4e:
            p=s.path(s.z(ds,dx)); d,pat=p.rsplit('\\',1)
            m=lambda x: pat=='*.*' or fnmatch.fnmatchcase(x,pat)
            l=[(k.rsplit('\\',1)[1],a,t,dd,len(b)) for k,(b,t,dd,a) in sorted(s.files.items()) if k.rsplit('\\',1)[0]==d and m(k.rsplit('\\',1)[1])]
            if cx&0x10: l+=[(k.rsplit('\\',1)[1],0x10,0,0,0) for k in sorted(s.dirs) if k and k.rsplit('\\',1)[0]==d and m(k.rsplit('\\',1)[1])]
            s.found(l)
        elif ah==0x4f: s.found(s.finds.get(s.dta,[]))
        elif ah in(0x3d,0x3c):
            raw=s.z(ds,dx); p=s.path(raw)
            if p and p.endswith('TCONFIG.SYS'): s.h[s.nh]=['r',open(A+'TCONFIG.SYS','rb').read(),0]
            elif ah==0x3d:
                if p not in s.files: return fail(2)
                s.h[s.nh]=['r' if al&3==0 else 'w',p if al&3 else s.files[p][0],0]
            else: s.files[p]=(b'',0,0,cx&0xff); s.h[s.nh]=['w',p,0]
            s.W('AX',s.nh); s.nh+=1
        elif ah==0x3e: s.h.pop(bx,None)
        elif ah==0x3f:
            h=s.h[bx]; d=h[1][h[2]:h[2]+cx]; h[2]+=len(d); u.mem_write(ds*16+dx,d); s.W('AX',len(d))
        elif ah==0x40:
            d=bytes(u.mem_read(ds*16+dx,cx)); s.W('AX',cx)
            if bx in(1,2): s.out+=d
            else: p=s.h[bx][1]; f=s.files[p]; s.files[p]=(f[0]+d,)+f[1:]
        elif ah==0x09: s.out+=bytes(u.mem_read(ds*16+dx,500)).split(b'$')[0]
        elif ah==0x0a: u.mem_write(ds*16+dx+1,bytes([1])+s.kbd.encode()+b'\r')
        elif ah==0x43:
            p=s.path(s.z(ds,dx))
            if p not in s.files: return fail(2)
            f=s.files[p]
            if al: s.files[p]=f[:3]+(cx&0xff,)
            else: s.W('CX',f[3])
        elif ah==0x57:
            p=s.h[bx][1]; f=s.files[p]; s.files[p]=(f[0],cx,dx,f[3])
        elif ah==0x44: s.W('DX',0x80 if bx<5 else 0)
        elif ah==0x38: u.mem_write(ds*16+dx,struct.pack('<H5s',2,b'$')+b',\0.\0/\0:\0'+bytes(14))
        elif ah==0x36: s.W('AX',8);s.W('BX',60000);s.W('CX',512);s.W('DX',60000)
        elif ah in(0x33,): pass
        else: s.unk.add(hex(ax)); fail(1)
def mkfs():
    r=random.Random(1); D=lambda y,m,d:(y-1980)<<9|m<<5|d; T=lambda h,m,s:h<<11|m<<5|s//2
    return {'\\DATA\\HELLO.TXT':(b'Hello, tape!\r\n',T(9,5,0),D(1989,3,28),0x20),
     '\\DATA\\EMPTY.DAT':(b'',T(1,2,4),D(1988,1,2),0x20),
     '\\DATA\\EXACT.BIN':(r.randbytes(32768),T(12,0,0),D(1990,2,24),0x20),
     '\\DATA\\BIG.BIN':(r.randbytes(70005),T(23,59,58),D(1990,10,9),0x20),
     '\\DATA\\SUB\\IN95.BIN':(r.randbytes(95),T(3,4,6),D(1987,9,12),0x21)},{'','\\DATA','\\DATA\\SUB'}

def layout(t): return [['FM' if x is FM else len(x) for x in v] for v in t.vols]
for cap,cls in ((None,0),(90000,0),(40000,513),(20000,513)):
    src,dirs=mkfs(); orig=dict(src)
    t=Tape(cap); t.vols=[[FM,FM]]
    args='C:\\DATA\\*.* TAPE:/S'+(f'/C:{cls}' if cls else '')
    b=DOS('TBACKUP.COM',0x4c58,0x850,args,t,src,dirs)
    assert b.err is None and b.rc==0 and not b.unk,(b.err,b.unk,b.out)
    for n,v in enumerate(t.vols):
        assert len(v[0])==179 and v[0][:10]==b'TBACKUP3.0' and struct.unpack('<H',v[0][177:])[0]==n
    h=t.vols[0][1]; name=h[:80].decode().rstrip()[2:]; f=orig[name]
    assert struct.unpack('<IHHHHBH',h[80:])==(len(f[0]),f[1],0,f[2],0,f[3],cls)
    t.v=t.p=0; d=DOS('TDIR.COM',0x419e,0x72c,'TAPE:/S',t,{},{''})
    listed=b'5 Files Listed' in d.out
    t.v=t.p=0; out={}
    r=DOS('TRESTORE.COM',0x4a02,0x87d,'TAPE: C:\\DATA\\*.*/S',t,out,{'','\\DATA','\\DATA\\SUB'})
    assert r.err is None and r.rc==0 and not r.unk,(r.err,r.unk,r.out)
    assert {k:v[:3] for k,v in out.items()}=={k:v[:3] for k,v in orig.items()}
    print(f'end-of-tape after {cap}: {len(t.vols)} tape(s), restore identical, TDIR lists 5 files: {listed}')
    for n,v in enumerate(layout(t)): print('   tape',n,*v)

# Append a second backup to the first
src,dirs=mkfs(); orig=dict(src); t=Tape(); t.vols=[[FM,FM]]
b=DOS('TBACKUP.COM',0x4c58,0x850,'C:\DATA\SUB\*.* TAPE:',t,src,dirs); assert b.err is None and b.rc==0
label=t.r[0]; t.p=0
two={k:v for k,v in orig.items() if 'HELLO' in k or 'EMPTY' in k}
b=DOS('TBACKUP.COM',0x4c58,0x850,'C:\DATA\*.* TAPE:/A',t,dict(two),dirs); assert b.err is None and b.rc==0
assert t.r[0]==label
t.p=0; out={}
r=DOS('TRESTORE.COM',0x4a02,0x87d,'TAPE: C:\DATA\*.*/S',t,out,{'','\DATA','\DATA\SUB'})
assert r.err is None and len(out)==3 and all(out[k][:3]==orig[k][:3] for k in out)
print('append: restore identical, volume label unchanged'); print('   tape 0',*layout(t)[0])
```
