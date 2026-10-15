import json, re, sys, os
OUT=sys.argv[1]; NASB=sys.argv[2]; AAB=sys.argv[3]
USFM="GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAH HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split()
def clean_ws(s): return re.sub(r'\s+',' ',s).strip()

# ---------- NASB 1995 ----------
os.makedirs(f"{OUT}/NASB1995",exist_ok=True)
fn_re=re.compile(r'<N(\w)><\$F<FN>[^<]*<FNC>[^<]*<FNV>[^<]*</FN><N\w>(.*?)\$E>')
fa_re=re.compile(r'<FA>')
xr_re=re.compile(r'<R(\w)><\$R<RFN>[^<]*<RNC>[^<]*<RNV>[^<]*</RFN><R\w>(.*?)\$RE>')
vline=re.compile(r'^(?:<[A-Z]+>)+\{\{(\d\d)::(\d+)\}\}(\d+)<T>(.*)$')
verses=[];notes=[];xrefs=[];heads=[]
pending=[]
lines=open(NASB,encoding='utf-8-sig').read().splitlines()
started=False
for ln in lines:
    if ln.startswith('END$'): started=True; continue
    if not started: continue
    m=vline.match(ln)
    if not m:
        h=re.match(r'^<(SH|SS|SF|SB)>(.*)</\1>',ln)
        if h:
            kind={'SH':'heading','SS':'psalm title','SF':'acrostic letter','SB':'psalter book'}[h.group(1)]
            txt=h.group(2); tnotes=[]
            def tn(mm): tnotes.append(clean_ws(mm.group(2))); return ''
            txt=re.sub(r'<N(\w)><\$F<FN>.*?</FN><N\w>(.*?)\$E>',tn,txt)
            txt=re.sub(r'<\\>(.*?)</>',r'\1',txt); txt=re.sub(r'<[^>]*>','',txt)
            pending.append((kind,clean_ws(txt),'; '.join(tnotes)))
        continue
    b,c,v,t=int(m.group(1)),int(m.group(2)),int(m.group(3)),m.group(4)
    ref=f"{USFM[b-1]} {c}:{v}"
    for kind,txt,tn in pending: heads.append((ref,kind,txt,tn))
    pending=[]
    for mm in fn_re.finditer(t): notes.append((ref,mm.group(1),clean_ws(mm.group(2))))
    for mm in xr_re.finditer(t): xrefs.append((ref,mm.group(1),clean_ws(mm.group(2))))
    t=fn_re.sub('',t); t=xr_re.sub('',t); t=fa_re.sub('',t)
    t=re.sub(r'<\\>(.*?)</>',r'\1',t)          # small caps
    t=re.sub(r'<P[NO]>',' ',t)                  # poetry lines
    t=re.sub(r'</?RS>','',t)                    # red letter
    t=re.sub(r'<[^>]*>','',t)                   # any remaining tags
    t=re.sub(r'(^|\s)[+-](?=[“‘«])',r'\1',t)     # continuing-quote markers
    t=t.replace('*','')                         # historical present marker
    marked=clean_ws(t)
    plain=clean_ws(re.sub(r'[{}]','',marked))
    verses.append((ref,plain,marked))
def w(path,header,rows):
    with open(path,'w',encoding='utf-8') as f:
        f.write('\t'.join(header)+'\n')
        for r in rows: f.write('\t'.join(x.replace('\t',' ') for x in r)+'\n')
w(f"{OUT}/NASB1995/NASB1995.tsv",['ref','text','text_marked'],verses)
w(f"{OUT}/NASB1995/NASB1995-footnotes.tsv",['ref','marker','note'],notes)
w(f"{OUT}/NASB1995/NASB1995-crossrefs.tsv",['ref','marker','references'],xrefs)
w(f"{OUT}/NASB1995/NASB1995-headings.tsv",['before_ref','kind','text','note'],heads)
print('NASB',len(verses),len(notes),len(xrefs),len(heads))

# ---------- AAB ----------
os.makedirs(f"{OUT}/AAB",exist_ok=True)
d=json.load(open(AAB,encoding='utf-8'))
av=[];an=[];ah=[]
def flat(c):
    out=[]
    for x in c:
        if isinstance(x,str): out.append(x)
        elif isinstance(x,dict):
            if 'text' in x: out.append(x['text'])
            elif 'lineBreak' in x: out.append(' ')
    return clean_ws(' '.join(out))
for b in d['books']:
    code={'NAM':'NAH'}.get(b['id'],b['id'])
    for ch in b['chapters']:
        cn=ch['chapter']['number']; pend=[]
        for item in ch['chapter']['content']:
            ty=item.get('type')
            if ty in ('heading','hebrew_subtitle'):
                pend.append(('heading' if ty=='heading' else 'psalm title',clean_ws(' '.join(x if isinstance(x,str) else x.get('text','') for x in item['content']))))
            elif ty=='verse':
                ref=f"{code} {cn}:{item['number']}"
                for k,t in pend: ah.append((ref,k,t))
                pend=[]
                av.append((ref,flat(item['content'])))
        for fn in ch['chapter'].get('footnotes',[]):
            r=fn.get('reference') or {}
            an.append((f"{code} {r.get('chapter',cn)}:{r.get('verse','')}",clean_ws(fn['text'])))
w(f"{OUT}/AAB/AAB.tsv",['ref','text'],av)
w(f"{OUT}/AAB/AAB-footnotes.tsv",['ref','note'],an)
w(f"{OUT}/AAB/AAB-headings.tsv",['before_ref','kind','text'],ah)
print('AAB',len(av),len(an),len(ah))
