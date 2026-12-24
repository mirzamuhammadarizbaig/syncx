import pdfplumber,json,re
pdf=pdfplumber.open('public/SYNCX_Handbook.pdf')
courses=[];sections=[];cur=None
for n,page in enumerate(pdf.pages[3:50],4):
    tabs=page.find_tables()
    if 7<=n<=32:
        info,syl,fee=[t.extract() for t in tabs[:3]]
        i={k:(v or '').replace('\n',' ') for k,v in info}
        code=re.search(r'\(([A-Z]+-\w+)\)$',i['Item']).group(1)
        f=[[(c or '').replace('\n',' ') for c in r] for r in fee[1:]]
        out=page.extract_text().split('learning outcomes')[-1].split('Fictional demonstration data')[0].split('SYNCX COACHING CENTRE')[0].replace('\n',' ')
        courses.append(dict(code=code,name=i['Item'].rsplit(' (',1)[0],group=i['Programme group'],info=list(i.items())[2:],
          syllabus=[[(c or '').replace('\n',' ') for c in r] for r in syl[1:]],fees=f,outcomes=[x.strip() for x in out.split('•') if x.strip()]))
        continue
    items=[(t.bbox[1],'table',[[(c or '').replace('\n',' ') for c in r] for r in t.extract()]) for t in tabs]
    for l in page.extract_text_lines():
        if any(t.bbox[1]-1<=l['top']<=t.bbox[3] for t in tabs) or l['text'].startswith(('SYNCX COACHING CENTRE Learn','Fictional demonstration data |')):continue
        s=l['chars'][0]['size'];bold='Bold' in l['chars'][0]['fontname']
        items.append((l['top'],'h1' if s>11.5 and re.match(r'\d+\.',l['text']) else 'h' if s>9.2 or bold else 'p',l['text']))
    for _,k,v in sorted(items,key=lambda x:x[0]):
        if k=='h1': cur=dict(title=v.split('. ',1)[1],blocks=[]);sections.append(cur)
        elif cur is None: continue
        elif k=='p' and cur['blocks'] and cur['blocks'][-1][0]=='p': cur['blocks'][-1][1]+=' '+v
        else: cur['blocks'].append([k,v])
faqs=[]
for s in sections:
    if s['title'].startswith('Frequently'):
        txt=' '.join(v for k,v in s['blocks'] if k!='table')
        for num,body in re.findall(r'FAQ (\d+)\. (.*?)(?=FAQ \d+\.|$)',txt):
            q,a=body.split('?',1);n=int(num)
            cat='Fees and payments' if 8<=n<=30 or 53<=n<=59 else 'Admissions' if 31<=n<=35 or 47<=n<=51 or n==60 else 'Courses and campus'
            faqs.append(dict(q=q+'?',a=a.strip(),cat=cat))
sections=[s for s in sections if not s['title'].startswith(('Course Cat','Frequently','Complete Fee'))]
full=next((pdf.pages[i] for i in [33]),None)
extra=[[[(c or '').replace('\n',' ') for c in r] for r in t] for i in (33,34) for t in pdf.pages[i].extract_tables()]
sections.insert(1,dict(title='Discounts, charges and refunds',blocks=[['table',t] for t in extra]+[['p',pdf.pages[33].extract_text().split('Combining rules:')[1].split('Worked examples')[0].replace('\n',' ')]]))
json.dump(dict(courses=courses,sections=sections,faqs=faqs),open('src/data/handbook.json','w'),ensure_ascii=False)
print(len(courses),len(faqs),[s['title'] for s in sections])
