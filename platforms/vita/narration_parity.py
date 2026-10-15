"""Four late chapter pages: native inventories and shared exact draw keys.

Vita member 7 has different headers/timing data from PS3. Locate complete
source rows independently in pinned native resources; no record rewriting.
"""
from category_port import require,digest,encoded
from prepare_vwf import line_widths
import chapter_narration

SOURCES={
    'STG0026':('STG0026',1556,'84b641b0a15af66583c38193deb8691a6c6dcd8f8117d260687db5853ed0600c'),
    'STG0052':('STG0052',1556,'20258e59e1701bbbe894846b960815f6001dd047d77972cbf7b4213466fdb77e'),
    'STG0083':('STG0083',1700,'8e7e06841de6625f04fd14dd64121d52f2f8e38039c9ba34f6c6f759d8085c92'),
    'STG0098A':('STG0098a',1508,'bd33aa3334656b29bb4887cb2530cd1ed01fcd582d2cb0acbf209718974316ae'),
}


def hooks(port):
    rows=chapter_narration.rows();result={};audit=[]
    require({c['stage'] for c,jp,en in rows}==set(SOURCES),'Chapter page inventory changed')
    for stage,(native,size,sha) in SOURCES.items():
        archive=port.cpk('DATA/STAGE/'+native+'.cpk')
        raw=archive.read(next(e for e in archive.files if e['id']==7))
        require(len(raw)==size and digest(raw)==sha,'Native chapter page changed')
        offsets=[]
        for context,jp,en in rows:
            if context['stage']!=stage:continue
            key=jp.encode('cp932');needle=key+b'\0'
            require(raw.count(needle)==1,'Native chapter row is missing or ambiguous')
            offset=raw.index(needle)
            require(offset>20 and raw[offset-1]==0,'Chapter row is not bounded')
            require(key not in result and '\n' not in en and '\r' not in en,
                    'Chapter row must remain one timed line')
            require(max(line_widths(en,port.widths))<=1000,'Chapter row exceeds screen')
            result[key]=encoded(en,port.mapping);offsets.append(offset)
        audit.append(dict(stage=native,member=7,source_sha256=sha,offsets=offsets))
    require(len(result)==13,'Incomplete chapter narration')
    return result,dict(rows=13,pages=audit,runtime_tested=False,timing_data_unchanged=True)
