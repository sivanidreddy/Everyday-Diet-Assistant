import asyncio
import hashlib
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select, delete, func
from .db import Session, Source, Chunk, now
from .config import settings
from .llm import embed

SOURCES = [
    ('program','Choosing a safe and successful weight-loss program','https://www.niddk.nih.gov/health-information/weight-management/choosing-a-safe-successful-weight-loss-program','Public health guidance'),
    ('habits','Changing your habits for better health','https://www.niddk.nih.gov/health-information/diet-nutrition/changing-habits-better-health','Public health guidance'),
    ('adult','Health tips for adults','https://www.niddk.nih.gov/health-information/weight-management/health-tips-adults','Public health guidance'),
    ('weight','Losing weight','https://www.cdc.gov/healthy-weight-growth/losing-weight/index.html','Public health guidance'),
    ('activity','Physical activity and your weight','https://www.cdc.gov/healthy-weight-growth/physical-activity/','Public health guidance'),
    ('nhs','Tips to help you lose weight','https://www.nhs.uk/live-well/healthy-weight/managing-your-weight/tips-to-help-you-lose-weight/','Public health guidance'),
    ('balanced','The Eatwell Guide','https://www.nhs.uk/live-well/eat-well/food-guidelines-and-food-labels/the-eatwell-guide/','Public health guidance'),
    ('dietfits','DIETFITS: low-fat vs low-carbohydrate diets','https://pubmed.ncbi.nlm.nih.gov/29466592/','Randomized trial — abstract only'),
    ('tre_trial','Calorie restriction with or without time-restricted eating','https://pubmed.ncbi.nlm.nih.gov/35443107/','Randomized trial — abstract only'),
    ('tre_review','Time-restricted eating with and without caloric restriction','https://pubmed.ncbi.nlm.nih.gov/40298934/','Systematic review — abstract only'),
    ('tre_review2','Does time-restricted eating add benefits to calorie restriction?','https://pubmed.ncbi.nlm.nih.gov/38383703/','Systematic review — abstract only'),
]
ALLOWED_HOSTS={urlparse(s[2]).hostname for s in SOURCES} | {'eutils.ncbi.nlm.nih.gov'}
REFRESH_LOCK=asyncio.Lock()
refresh_status={'running':False,'completed':0,'total':len(SOURCES),'current':''}

def seed_sources():
    with Session.begin() as db:
        for id,title,url,evidence in SOURCES:
            if not db.get(Source,id):
                db.add(Source(id=id,title=title,url=url,evidence_type=evidence,status='Not downloaded'))
            else:
                db.get(Source,id).url=url

def source_list():
    with Session() as db:
        result=[]
        for s in db.scalars(select(Source).order_by(Source.id)):
            result.append(dict(id=s.id,title=s.title,url=s.url,evidence_type=s.evidence_type,published=s.published,retrieved_at=s.retrieved_at.isoformat() if s.retrieved_at else None,status=s.status,chunks=db.scalar(select(func.count()).select_from(Chunk).where(Chunk.source_id==s.id))))
        return result

async def fetch_document(client,url):
    if urlparse(url).hostname=='pubmed.ncbi.nlm.nih.gov':
        pmid=urlparse(url).path.strip('/')
        if not pmid.isdigit(): raise ValueError('Invalid PubMed identifier')
        url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id='+pmid
    # Only the fixed manifest can be fetched; validate redirects too.
    for _ in range(5):
        parsed=urlparse(url)
        if parsed.scheme!='https' or parsed.hostname not in ALLOWED_HOSTS:
            raise ValueError('Source redirected outside the approved hosts.')
        response=await client.get(url,follow_redirects=False)
        if response.is_redirect:
            from urllib.parse import urljoin
            url=urljoin(url,response.headers['location'])
            continue
        response.raise_for_status()
        if len(response.content)>3_000_000:
            raise ValueError('Source exceeds the document size limit.')
        return response.text
    raise ValueError('Too many source redirects.')

def extract(html,url):
    if 'pubmed.ncbi.nlm.nih.gov' in url:
        root=ET.fromstring(html)
        parts=[''.join(e.itertext()) for e in root.findall('.//Abstract/AbstractText')]
        date_element=root.find('.//Journal/JournalIssue/PubDate')
        published=' '.join(date_element.itertext()) if date_element is not None else None
        content=' '.join(parts)
        if len(content)<250: raise ValueError('Abstract unavailable')
        return content,published
    soup=BeautifulSoup(html,'html.parser')
    published=None
    for name in ['citation_publication_date','article:published_time','datePublished']:
        meta=soup.find('meta',attrs={'name':name}) or soup.find('meta',attrs={'property':name})
        if meta and meta.get('content'):
            published=meta['content']; break
    if 'pubmed.ncbi.nlm.nih.gov' in url:
        body=soup.select_one('#enc-abstract') or soup.select_one('#abstract')
    else:
        body=soup.select_one('article') or soup.select_one('main') or soup.select_one('[role="main"]')
    if body is None:
        raise ValueError('Could not locate the source article.')
    for tag in body.select('script,style,nav,footer,header,form'):
        tag.decompose()
    text=re.sub(r'\s+',' ',body.get_text(' ',strip=True))
    if len(text)<250:
        raise ValueError('Source content is missing or too short.')
    return text[:90000],published

def split_text(text):
    # Short enough for the embedding model's context, overlap preserves sentence context.
    return [text[i:i+1600] for i in range(0,len(text),1400) if len(text[i:i+1600])>80]

async def refresh_all():
    if REFRESH_LOCK.locked():
        return
    async with REFRESH_LOCK:
        refresh_status.update(running=True,completed=0)
        try:
            async with httpx.AsyncClient(timeout=35,headers={'User-Agent':'MealAssistant/0.1 (personal research library)'}) as client:
                for id,title,url,_ in SOURCES:
                    refresh_status['current']=title
                    try:
                        html=await fetch_document(client,url)
                        content,published=extract(html,url)
                        digest=hashlib.sha256(content.encode()).hexdigest()
                        with Session() as db:
                            previous=db.get(Source,id)
                            unchanged=previous.content_hash==digest and previous.model==settings.embed_model
                        if not unchanged:
                            chunks=split_text(content)
                            vectors=[]
                            for start in range(0,len(chunks),8):
                                vectors.extend(await embed(['search_document: '+c for c in chunks[start:start+8]]))
                        with Session.begin() as db:
                            s=db.get(Source,id)
                            if not unchanged:
                                db.execute(delete(Chunk).where(Chunk.source_id==id))
                                db.add_all([Chunk(source_id=id,content=c,embedding=v) for c,v in zip(chunks,vectors,strict=True)])
                            s.content_hash=digest; s.model=settings.embed_model; s.published=published; s.retrieved_at=now(); s.status='Indexed'
                    except Exception as exc:
                        with Session.begin() as db:
                            db.get(Source,id).status='Refresh failed; previous content retained: '+type(exc).__name__
                    refresh_status['completed']+=1
        finally:
            refresh_status.update(running=False,current='')

async def retrieve(query):
    with Session() as db:
        if not db.scalar(select(func.count()).select_from(Chunk)):
            return []
    vector=(await embed(['search_query: '+query]))[0]
    with Session() as db:
        distance=Chunk.embedding.cosine_distance(vector)
        rows=db.execute(select(Chunk,Source,distance.label('distance')).join(Source,Source.id==Chunk.source_id).where(Source.model==settings.embed_model).order_by(distance).limit(5)).all()
        return [dict(id=str(c.id),title=s.title,url=s.url,evidence_type=s.evidence_type,published=s.published,retrieved_at=s.retrieved_at.isoformat(),content=c.content,similarity=round(1-float(d),3)) for c,s,d in rows if float(d)<0.65]
