import re,sys,glob,os,html
src,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
order=["GEN","EXO","LEV","NUM","DEU","JOS","JDG","RUT","1SA","2SA","1KI","2KI","1CH","2CH","EZR","NEH","EST","JOB","PSA","PRO","ECC","SNG","ISA","JER","LAM","EZK","DAN","HOS","JOL","AMO","OBA","JON","MIC","NAM","NAH","HAB","ZEP","HAG","ZEC","MAL","MAT","MRK","LUK","JHN","ACT","ROM","1CO","2CO","GAL","EPH","PHP","COL","1TH","2TH","1TI","2TI","TIT","PHM","HEB","JAS","1PE","2PE","1JN","2JN","3JN","JUD","REV"]
def cw(s): return re.sub(r'\s+',' ',html.unescape(s)).strip()
av=[];an=[];ah=[]
files={os.path.basename(f)[:3]:f for f in glob.glob(src+'/*.usx')}
for code in order:
    if code not in files: continue
    t=open(files[code],encoding='utf-8').read()
    oc={'NAM':'NAH'}.get(code,code)
    # notes
    for n in re.finditer(r'<note style="f"[^>]*>(.*?)</note>',t,re.S):
        fr=re.search(r'<char style="fr"[^>]*>(.*?)</char>',n.group(1),re.S).group(1).strip()
        body=re.sub(r'<char style="fr"[^>]*>.*?</char>','',n.group(1),flags=re.S)
        cv=fr.split()[0].rstrip('.')
        if cv.endswith(':0'): cv=cv[:-1]+'1'   # psalm-title notes go with verse 1, beside the title
        an.append((f"{oc} {cv}",cw(re.sub(r'<[^>]+>','',body))))
    t2=re.sub(r'<note .*?</note>','',t,flags=re.S)
    pend=[]; cur=None; buf=[]
    for m in re.finditer(r'<para style="(s1|s2|d)"[^>]*>((?:(?!<verse)(?!</para>).)*)</para>|<verse number="[^"]*" style="v" sid="([^"]+)"/>|<verse eid="[^"]+"/>|<para style="[^"]*"\s*/>|<para [^>]*>|</para>|([^<]+)|<[^>]+>',t2,re.S):
        if m.group(1):
            pend.append(('psalm title' if m.group(1)=='d' else 'heading',cw(re.sub(r'<[^>]+>','',m.group(2))))); continue
        if m.group(3):
            cur=m.group(3).replace(code,oc,1); buf=[]
            for k,x in pend: ah.append((cur,k,x))
            pend=[]; continue
        s=m.group(0)
        if s.startswith('<verse eid'):
            if cur is not None: av.append((cur,cw(''.join(buf))))
            cur=None; continue
        if cur is not None:
            if m.group(4): buf.append(m.group(4))
            elif s in ('</para>',) or s.startswith('<para'): buf.append(' ')
def w(p,h,rows):
    with open(p,'w',encoding='utf-8') as f:
        f.write('\t'.join(h)+'\n')
        for r in rows: f.write('\t'.join(x.replace('\t',' ') for x in r)+'\n')
w(out+'/AAB.tsv',['ref','text'],av); w(out+'/AAB-footnotes.tsv',['ref','note'],an); w(out+'/AAB-headings.tsv',['before_ref','kind','text'],ah)
print(len(av),len(an),len(ah))
