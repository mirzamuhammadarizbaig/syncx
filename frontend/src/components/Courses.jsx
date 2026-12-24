import {useEffect,useRef,useState} from 'react';
import Status from './Status';
import Table from './Table';
export default function Courses({enquire,courses:api}){
  const courses=api.data??[];
  const groups=['All',...new Set(courses.map(c=>c.group))];
  const [g,setG]=useState('All'),[q,setQ]=useState(''),[sel,setSel]=useState(null);const d=useRef();
  useEffect(()=>{sel&&d.current.showModal()},[sel]);
  const list=courses.filter(c=>(g==='All'||c.group===g)&&(c.name+c.code).toLowerCase().includes(q.toLowerCase()));
  return <section id="courses"><div className="wrap"><h2>Courses and programmes</h2><p className="lead">{api.data?`${courses.length} courses, each with its own published fee.`:'Our courses and their published fees.'}</p>
    {!api.data&&<Status {...api}/>}
    <div className="filters">{groups.map(x=><button key={x} aria-pressed={g===x} onClick={()=>setG(x)}>{x}</button>)}<input type="search" placeholder="Search courses" aria-label="Search courses" value={q} onChange={e=>setQ(e.target.value)}/></div>
    <div className="grid">{list.map(c=><article key={c.code}><small>{c.code}</small><h3>{c.name}</h3><p>{c.subjects}</p>
      <p><b>{c.monthly}</b> a month for {c.duration}</p>
      <div className="row"><button className="btn ghost" onClick={()=>setSel(c)}>View details</button><button className="btn" onClick={()=>enquire(c.name)}>Enquire now</button></div></article>)}</div>
    {api.data&&!list.length&&<p>No course matches that search.</p>}
    {sel&&<dialog ref={d} onClose={()=>setSel(null)}><button className="btn ghost" onClick={()=>d.current.close()}>Close</button><h3>{sel.name} ({sel.code})</h3>
      <Table rows={sel.info} head={false}/><h4>Fees</h4><Table rows={[['Fee','Amount'],...sel.fees]}/><h4>Syllabus</h4><Table rows={[['Subject','Topics'],...sel.syllabus]}/>
      <h4>What students learn</h4><ul>{sel.outcomes.map(o=><li key={o}>{o}</li>)}</ul>
      <button className="btn" onClick={()=>{d.current.close();enquire(sel.name)}}>Enquire now</button></dialog>}
  </div></section>;
}
