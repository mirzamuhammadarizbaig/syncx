import {useState} from 'react';
import {AnimatePresence,motion} from 'framer-motion';
import {Menu,X,Users,CalendarCheck,FileText,MessagesSquare} from 'lucide-react';
import data from './data/handbook.json';
import Courses from './components/Courses';
import Contact from './components/Contact';
import Table from './components/Table';
import Chatbot from './chatbot/Chatbot';
import Status from './components/Status';
import {useApi} from './api/useApi';
import {toCourses,toFaqs,toInstitute} from './api/adapters';
import {INSTITUTE} from './api/config';
const {sections}=data;
const find=t=>sections.find(s=>s.title.startsWith(t));
const nav=[['Home','home'],['About Us','about'],['Courses','courses'],['Admissions','admissions'],['FAQs','faqs'],['Contact','contact']];
const Blocks=({s})=>s.blocks.map(([k,v],i)=>k==='table'?<Table key={i} rows={v}/>:k==='p'?<p key={i}>{v}</p>:<h4 key={i}>{v}</h4>);
const Fold=({title,children})=><details><summary>{title}</summary><div>{children}</div></details>;
const why=[[Users,'Small batches','Class size is limited to 30 students.'],[CalendarCheck,'Weekly testing','A fixed syllabus plan with weekly tests.'],[FileText,'Written progress','Progress reports and parent meetings.'],[MessagesSquare,'Doubt sessions','Time set aside to ask questions.']];

export default function App(){
  const [menu,setMenu]=useState(false),[chat,setChat]=useState(false),[course,setCourse]=useState(''),[cat,setCat]=useState('Admissions');
  const courses=useApi(`/institutes/${INSTITUTE}/courses`,toCourses);
  const faqApi=useApi(`/institutes/${INSTITUTE}/faqs?limit=200`,toFaqs);
  const institute=useApi(`/institutes/${INSTITUTE}`,toInstitute);
  const faqs=faqApi.data??[],info=institute.data;
  const enquire=c=>{setCourse(c);document.getElementById('contact').scrollIntoView()};
  const links=nav.map(([n,h])=><a key={h} href={'#'+h} onClick={()=>setMenu(false)}>{n}</a>);
  return <>
    <header className="top"><div className="wrap bar"><a href="#home" className="brand"><img src="/logo.jpg" alt="SYNCX"/>Coaching Centre</a><nav className="desk">{links}</nav><a className="btn cta" href="#contact">Enquire Now</a>
      <button className="burger" aria-label="Menu" aria-expanded={menu} onClick={()=>setMenu(!menu)}>{menu?<X/>:<Menu/>}</button></div>
      <AnimatePresence>{menu&&<motion.nav className="mob" initial={{height:0}} animate={{height:'auto'}} exit={{height:0}}>{links}<a href="#contact" onClick={()=>setMenu(false)}>Enquire Now</a></motion.nav>}</AnimatePresence></header>
    <main>
      <section id="home" className="hero"><div className="wrap two"><div><h1>Build Your Future With SYNCX</h1><p className="lead">Coaching in Gulshan-e-Iqbal, Karachi since 2018, from Grade 6 to Grade 12, with entry test preparation and skill courses. Clear concepts, steady practice and honest feedback.</p>
        <div className="row"><a className="btn" href="#courses">Explore Our Courses</a><button className="btn ghost" onClick={()=>setChat(true)}>Chat With Us</button></div></div>
        <div className="cycle"><h3>How every topic is taught</h3><ol>{[['Explain','Check what you know and teach in small steps'],['Demonstrate','Work through it together'],['Practise','Set written practice'],['Test','Run weekly tests'],['Review','Reteach weak areas']].map(([a,b])=><li key={a}><b>{a}</b><span>{b}</span></li>)}</ol></div></div></section>
      <section id="about"><div className="wrap two"><div><h2>About SYNCX</h2><p className="lead">Learn Today. Lead Tomorrow.</p><Table rows={find('Institute').blocks.find(b=>b[0]==='table')[1]}/><p>{find('Institute').blocks.filter(b=>b[0]==='p').map(b=>b[1]).join(' ')}</p></div><div><Blocks s={find('About')}/></div></div></section>
      <section className="white"><div className="wrap"><h2>Why choose SYNCX?</h2><div className="why">{why.map(([I,a,b])=><div key={a}><I/><h3>{a}</h3><p>{b}</p></div>)}</div><p>Published fees with clear refund rules.</p></div></section>
      <Courses enquire={enquire} courses={courses}/>
      <section id="admissions" className="white"><div className="wrap"><h2>Admissions and student information</h2><p className="lead">Procedure, fees, timetables and policies for session 2027–28.</p>
        {['Admission','Discounts','Payment','Class Timetable','Examination','Rules','Facilities','Student Support','Faculty','Holidays'].map(t=><Fold key={t} title={find(t).title}><Blocks s={find(t)}/></Fold>)}
        <div className="row"><a className="btn" href="#contact">Enquire about admission</a><a className="btn ghost" href="/SYNCX_Handbook.pdf" download>Download handbook (PDF)</a></div></div></section>
      <section id="faqs"><div className="wrap"><h2>Frequently asked questions</h2>{!faqApi.data&&<Status {...faqApi}/>}<div className="filters">{[...new Set(faqs.map(f=>f.cat))].map(c=><button key={c} aria-pressed={c===cat} onClick={()=>setCat(c)}>{c}</button>)}</div>
        {faqs.filter(f=>f.cat===cat).map(f=><Fold key={f.q} title={f.q}><p>{f.a}</p></Fold>)}</div></section>
      <Contact course={course} setCourse={setCourse} courses={courses} institute={institute}/>
    </main>
    <footer><div className="wrap foot"><div><img src="/logo.jpg" alt="SYNCX"/><p>Private coaching and academic development centre.</p></div><div>{links}</div>
      <div>{['School Programmes','Intermediate Programmes','Commerce Group','Additional Programmes'].map(x=><a key={x} href="#courses">{x}</a>)}</div>
      <div>{info&&<><p>{info.address}</p><p>{info.phone}<br/>{info.email}</p></>}<p>Facebook, Instagram, YouTube: @syncxcoaching.demo</p></div></div>
      <p className="wrap">© 2026 SYNCX Coaching Centre. Demonstration website: the institute, people, fees and contacts are fictional.</p></footer>
    <Chatbot open={chat} setOpen={setChat}/>
  </>;
}
