"""Builds the static site from src/site.html (the single source file).
Run from anywhere: python3 src/build.py
Each URL gets its own HTML file holding only that page's section, real links, metadata and schema."""
import re,json,os,html as H,datetime
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B='https://www.meetchrisshadrick.com'
SLUG={'work':'work','about':'about','thinking':'thinking','thinking-with-ai':'thinking-with-ai','contact':'contact','privacy':'privacy',
'work-askmd':'work/sharecare-askmd','work-wgc':'work/westlake','work-unilever':'work/unilever','work-avis':'work/avis','work-ee':'work/ee','work-fraud':'work/verisk','work-zipcar':'work/zipcar','work-mercedes':'work/mercedes-f1','work-ferrellgas':'work/ferrellgas','work-weekender':'work/avis-mercedes-benz','work-densdeck':'work/densdeck','work-hyundai':'work/hyundai','work-levelup':'work/nhs-level-up','work-mg':'work/mg','work-victorinox':'work/victorinox'}
src=open(R+'/src/site.html',encoding='utf-8').read()
meta=json.loads(re.search(r'const META=(\{.*?\});\n',src,re.S).group(1))
paths={k:'/'+v for k,v in SLUG.items()};paths['home']='/'
# --- page sections (nested <section> aware)
def sections(s):
    out=[]
    for m in re.finditer(r'<section class="page[^"]*" data-route="([^"]+)"[^>]*>',s):
        d=1;i=m.end()
        while d:
            n=re.compile(r'<section\b|</section>').search(s,i);d+=1 if n.group(0)!='</section>' else -1;i=n.end()
        out.append((m.group(1),m.start(),i))
    return out
SEC=sections(src)
body={r:src[a:b] for r,a,b in SEC}
txt=lambda x:H.unescape(re.sub(r'<[^>]+>','',x)).replace('\xa0',' ').strip()
# --- next-case links, in Work page order
order=re.findall(r'<a[^>]*href="#(work-[a-z]+)"[^>]*>(.*?)</a>',''.join(re.findall(r'<ol class="v-ix[^"]*" id="ix2?">.*?</ol>',body['work'],re.S)),re.S)
names={r:(re.search(r'<b>(.*?)</b>',h,re.S).group(1),re.search(r'<span>(.*?)</span>',re.sub(r'<span class="tp">.*?</span>','',h,flags=re.S),re.S).group(1)) for r,h in order}
seq=[r for r,_ in order]
def nextlink(r,sec):
    if r not in seq:return sec
    n=seq[(seq.index(r)+1)%len(seq)];b,e=names[n]
    return re.sub(r'<a class="next" href="#[^"]*"><span>Next case</span><b>.*?</b><em>.*?</em></a>',lambda m:'<a class="next" href="#%s"><span>Next case</span><b>%s</b><em>%s</em></a>'%(n,b,e),sec,1,flags=re.S)
def links(s):
    s=re.sub(r'href="#[a-z-]+" data-jump="([^"]+)"',lambda m:'href="#%s" data-jump="%s"'%(m.group(1),m.group(1)),s)
    return re.sub(r'href="#(home|'+'|'.join(sorted(SLUG,key=len,reverse=True))+r')"',lambda m:'href="%s"'%paths[m.group(1)],s)
# --- share images
os.makedirs(R+'/img/og',exist_ok=True)
def og(r):
    if not r.startswith('work-'):return '/img/og.jpg'
    m=re.search(r'<img[^>]*?src="/?(img/[^"]+)"',body[r])
    if not m:return '/img/og.jpg'
    n=SLUG[r].split('/')[-1];out='img/og/'+n+'.jpg';s2=R+'/img/og-src/'+n+'.webp'
    im=Image.open(s2 if os.path.exists(s2) else R+'/'+m.group(1)).convert('RGB');w,h=im.size;t=1200/630
    if w/h>t:nw=int(h*t);im=im.crop(((w-nw)//2,0,(w+nw)//2,h))
    else:nh=int(w/t);im=im.crop((0,(h-nh)//2,w,(h+nh)//2))
    im.resize((1200,630)).save(R+'/'+out,quality=82,optimize=True);return '/'+out
# --- schema
PERSON={"@type":"Person","@id":B+"/#chris","name":"Chris Shadrick","jobTitle":"Independent strategist","url":B+"/","image":B+"/img/chris-shadrick.webp","sameAs":["https://www.linkedin.com/in/chrisshadrick"],"address":{"@type":"PostalAddress","addressLocality":"London","addressCountry":"GB"},"knowsAbout":["Brand strategy","Competitive strategy","Behavioural science","Proposition innovation","Commercial implications of AI"],"alumniOf":{"@type":"CollegeOrUniversity","name":"Birkbeck, University of London"}}
SITE={"@type":"WebSite","@id":B+"/#website","url":B+"/","name":"Chris Shadrick","inLanguage":"en-GB","publisher":{"@id":B+"/#chris"}}
def crumbs(items):return {"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":B+u} for i,(n,u) in enumerate(items)]}
def schema(r):
    t,d=meta[r];u=B+paths[r];img=B+og(r);short=t.split(' | ')[0]
    page={"@type":{'about':'ProfilePage','contact':'ContactPage','work':'CollectionPage','thinking':'CollectionPage'}.get(r,'WebPage'),"@id":u+"#page","url":u,"name":t,"description":d,"inLanguage":"en-GB","isPartOf":{"@id":B+"/#website"},"primaryImageOfPage":{"@type":"ImageObject","url":img}}
    g=[SITE,PERSON,page]
    if r in('home','about'):page["mainEntity"]={"@id":B+"/#chris"}
    else:page["about"]={"@id":B+"/#chris"}
    if r=='work':
        page["mainEntity"]={"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"url":B+paths[x],"name":txt(names[x][0])} for i,x in enumerate(seq)]}
        g.append(crumbs([("Home","/"),("Work","/work")]))
    elif r.startswith('work-'):
        h1=txt(re.search(r'<h1[^>]*>(.*?)</h1>',body[r],re.S).group(1))
        g.append({"@type":"Article","@id":u+"#article","headline":h1,"description":d,"image":img,"inLanguage":"en-GB","author":{"@id":B+"/#chris"},"publisher":{"@id":B+"/#chris"},"mainEntityOfPage":{"@id":u+"#page"}})
        g.append(crumbs([("Home","/"),("Work","/work"),(short,paths[r])]))
    elif r!='home':g.append(crumbs([("Home","/"),(short,paths[r])]))
    return '<script type="application/ld+json">'+json.dumps({"@context":"https://schema.org","@graph":g},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+'</script>\n'
def head(html,r):
    t,d=meta[r];u=B+paths[r];img=B+og(r);esc=lambda x:x.replace('&','&amp;').replace('"','&quot;')
    html=re.sub(r'<title>.*?</title>',lambda m:'<title>'+esc(t)+'</title>',html,1)
    for sel in ['name="description"','property="og:description"','name="twitter:description"']:
        html=re.sub(r'(<meta '+re.escape(sel)+r' content=")[^"]*"',lambda m:m.group(1)+esc(d)+'"',html,1)
    for sel in ['property="og:title"','name="twitter:title"']:
        html=re.sub(r'(<meta '+re.escape(sel)+r' content=")[^"]*"',lambda m:m.group(1)+esc(t)+'"',html,1)
    html=re.sub(r'(<link rel="canonical" href=")[^"]*"',lambda m:m.group(1)+u+'"',html,1)
    html=re.sub(r'(<meta property="og:url" content=")[^"]*"',lambda m:m.group(1)+u+'"',html,1)
    if r.startswith('work-'):html=html.replace('<meta property="og:type" content="website">','<meta property="og:type" content="article">',1)
    for sel in ['property="og:image"','name="twitter:image"']:
        html=re.sub(r'(<meta '+re.escape(sel)+r' content=")[^"]*"',lambda m:m.group(1)+img+'"',html,1)
    return html.replace('</head>',schema(r)+'</head>',1)
def page(r):
    out=[];i=0
    for x,a,b in SEC:
        out.append(src[i:a])
        if x==r:out.append(nextlink(r,src[a:b]).replace(' hidden>','>',1))
        i=b
    out.append(src[i:])
    return head(links(''.join(out)),r)
for r in ['home']+list(SLUG):
    if r not in meta:print('no meta',r);continue
    d=R+('' if r=='home' else '/'+SLUG[r]);os.makedirs(d,exist_ok=True)
    open(d+'/index.html','w',encoding='utf-8').write(page(r))
today=datetime.date.today().isoformat()
open(R+'/sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>%s</loc><lastmod>%s</lastmod></url>'%(B+paths[r],today) for r in ['home']+list(SLUG))+'</urlset>\n')
print(len(SLUG)+1,'pages')
