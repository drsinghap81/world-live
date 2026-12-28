import requests,re,io,zipfile,json,openpyxl
H={'User-Agent':'Mozilla/5.0'}
def g(u,**k):return requests.get(u,headers=H,timeout=120,**k)
C='https://discover.data.vic.gov.au/api/3/action/'
def T(n,f):
    try:print('=====',n);f()
    except Exception as e:print('ERR',type(e).__name__,str(e)[:300])
def pk(i,n=6):
    r=g(C+'package_show?id='+i).json()['result']['resources'];r.sort(key=lambda x:x.get('release_date') or x.get('created') or '',reverse=True)
    for x in r[:n]:print(x['name'],'|',x['format'],'|',x['url'],'|',x.get('size') or x.get('filesize'))
    return r
def zones(y):
    r=pk('victorian-government-school-zones-%d'%y);b=g(r[0]['url']).content;print(len(b));z=zipfile.ZipFile(io.BytesIO(b))
    for i in z.infolist():print(i.filename,i.file_size)
    n=[x for x in z.namelist() if x.lower().endswith('.geojson')][0];d=json.loads(z.read(n));print(d.get('crs'),len(d['features']),d['features'][0]['properties'],d['features'][0]['geometry']['type'],str(d['features'][0]['geometry']['coordinates'])[:120])
T('z26',lambda:zones(2026));T('z27',lambda:zones(2027))
def book(b,rows=9,sheets=9):
    w=openpyxl.load_workbook(io.BytesIO(b),read_only=True)
    for s in w.worksheets[:sheets]:
        print('--',s.title,s.max_row,s.max_column)
        for i,r in enumerate(s.iter_rows(values_only=True)):
            if i>=rows:break
            print([str(c)[:32] for c in r if c is not None][:16])
def crime():
    r=[x for x in pk('criminal-incident') if 'lga' in x['name'].lower()];book(g(r[0]['url']).content,4)
T('crime',crime)
def ac():
    h=g('https://acara.edu.au/contact-us/acara-data-access').text
    l=re.findall(r'href="([^"]+\.xlsx[^"]*)"',h);print(l)
    p=[x for x in l if 'profile' in x.lower()][0];b=g(p if p.startswith('http') else 'https://acara.edu.au'+p).content;print(len(b));book(b,4,3)
T('acara',ac)
def gcp():
    r=g('https://www.abs.gov.au/census/find-census-data/datapacks/download/2021_GCP_SA1_for_VIC_short-header.zip');print(r.status_code,len(r.content));z=zipfile.ZipFile(io.BytesIO(r.content))
    for n in z.namelist():
        if re.search(r'G37|G02',n):print(n,z.read(n)[:900].decode())
T('gcp',gcp)
def mb():
    r=g('https://www.abs.gov.au/statistics/standards/australian-statistical-geography-standard-asgs-edition-3/jul2021-jun2026/access-and-downloads/allocation-files/MB_2021_AUST.xlsx');print(r.status_code,len(r.content));book(r.content,3)
T('mb',mb)
for q in('median house by suburb','rental report suburb','moving annual rent'):
    def s(q=q):
        for p in g(C+'package_search',params={'q':q,'rows':6}).json()['result']['results']:
            print('*',p['name']);rs=sorted(p['resources'],key=lambda x:x.get('release_date') or x.get('created') or '',reverse=True)
            for x in rs[:2]:print('   ',x['name'],x['format'],x['url'],x.get('release_date'))
    T(q,s)
