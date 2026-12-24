import {useState} from 'react';
import Status from './Status';
import Table from './Table';
const rows=i=>[['Channel','Details (demo)'],['Campus address',i.address],['Reception',i.phone],['WhatsApp',i.contacts.whatsapp],
  ['Admission office',[i.contacts.admission_office,i.contacts.admissions_email].filter(Boolean).join('; ')],['Official email',i.email],
  ['Accounts',i.contacts.accounts_email],['Website',i.website],['Office timings',i.operating_hours]].filter(r=>r[1]);
export default function Contact({course,setCourse,courses,institute}){
  const [f,setF]=useState({name:'',phone:'',message:''}),[err,setErr]=useState({}),[done,setDone]=useState('');
  const set=k=>e=>{setF({...f,[k]:e.target.value});setDone('')};
  async function submit(e){
    e.preventDefault();const x={};
    if(f.name.trim().length<2)x.name='Enter the student’s name.';
    if(!/^(\+92|0)3\d{9}$/.test(f.phone.replace(/[\s-]/g,'')))x.phone='Enter a mobile number such as 03XX XXXXXXX.';
    if(!course)x.course='Choose a course.';
    setErr(x);if(Object.keys(x).length)return;
    try{await navigator.clipboard.writeText(`Student: ${f.name}\nPhone: ${f.phone}\nCourse: ${course}\nMessage: ${f.message}`);setDone('Not sent: online enquiries aren’t connected yet. Your details were copied, so you can paste them into an email to the admissions office.')}
    catch{setDone('Not sent: online enquiries aren’t connected yet. Please contact the admissions office using the details on this page.')}
  }
  return <section id="contact"><div className="wrap two"><div><h2>Contact us</h2>{institute.data?<Table rows={rows(institute.data)}/>:<Status {...institute}/>}<p className="muted">These are demonstration contact details. Do not use them for real calls or payments.</p></div>
    <form noValidate onSubmit={submit}><h3>Send an enquiry</h3>
      <label>Student name<input value={f.name} onChange={set('name')} aria-invalid={!!err.name}/><em>{err.name}</em></label>
      <label>Phone number<input type="tel" value={f.phone} onChange={set('phone')} aria-invalid={!!err.phone}/><em>{err.phone}</em></label>
      <label>Course of interest<select value={course} onChange={e=>setCourse(e.target.value)} aria-invalid={!!err.course}><option value="">Select a course</option>{(courses.data??[]).map(c=><option key={c.code}>{c.name}</option>)}</select><em>{err.course}</em></label>
      <label>Message<textarea rows="3" value={f.message} onChange={set('message')}/></label>
      <button className="btn">Check and copy enquiry</button><p role="status">{done}</p></form></div></section>;
}
