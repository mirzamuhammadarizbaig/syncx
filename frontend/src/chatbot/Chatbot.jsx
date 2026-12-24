import {useEffect,useRef,useState} from 'react';
import {AnimatePresence,motion} from 'framer-motion';
import {MessageSquare,Send,Trash2,X} from 'lucide-react';
import {sendChatMessage} from './chatApi';
import './chatbot.css';
const hello={role:'assistant',content:'Hello! Welcome to SYNCX Coaching Centre.\n\nI’m your AI assistant. I can help you explore our courses, understand fee structures, learn about admissions and answer your questions.\n\nHow can I help you today?'};
const quick=['What courses do you offer?','What are the course fees?','How can I get admission?','What are the class timings?','Where is SYNCX located?'];
const load=()=>{try{return JSON.parse(sessionStorage.chat)}catch{return [hello]}};
const savedSession=()=>{try{return sessionStorage.chatSession||null}catch{return null}};

export default function Chatbot({open,setOpen}){
  const [msgs,setMsgs]=useState(load),[text,setText]=useState(''),[busy,setBusy]=useState(false),[failed,setFailed]=useState(null);
  const end=useRef(),run=useRef(0),session=useRef(savedSession());
  useEffect(()=>{try{sessionStorage.chat=JSON.stringify(msgs)}catch{}},[msgs]);
  useEffect(()=>{end.current?.scrollIntoView({block:'nearest'})},[msgs,busy,open]);
  async function send(message,retry){
    message=message.trim(); if(!message||busy)return;
    const base=retry?msgs.slice(0,-1):msgs, id=++run.current;
    setMsgs([...base,{role:'user',content:message}]);setText('');setFailed(null);setBusy(true);
    try{
      const r=await sendChatMessage({message,sessionId:session.current});
      if(id===run.current){
        session.current=r.sessionId;try{sessionStorage.chatSession=r.sessionId}catch{}
        setMsgs(m=>[...m,{role:'assistant',content:r.reply,suggestions:r.suggestions,support:r.support}]);
      }
    }catch(e){if(id===run.current)setFailed({message,reason:e.message})}
    if(id===run.current)setBusy(false);
  }
  const clear=()=>{run.current++;session.current=null;try{sessionStorage.removeItem('chatSession')}catch{};setMsgs([hello]);setBusy(false);setFailed(null)};
  return <>
    <AnimatePresence>{open&&<motion.section className="chat" role="dialog" aria-label="SYNCX AI Assistant" initial={{opacity:0,y:20}} animate={{opacity:1,y:0}} exit={{opacity:0,y:20}} onKeyDown={e=>e.key==='Escape'&&setOpen(false)}>
      <header><img src="/logo.jpg" alt=""/><div><b>SYNCX AI Assistant</b><small>AI assistant</small></div>
        <button onClick={clear} aria-label="Clear chat"><Trash2 size={18}/></button><button onClick={()=>setOpen(false)} aria-label="Close chat"><X size={20}/></button></header>
      <div className="log" aria-live="polite">
        {msgs.map((m,i)=><p key={i} className={m.role}>{m.content}</p>)}
        {!busy&&msgs.at(-1)?.support&&<p className="note"><a href="#contact" onClick={()=>setOpen(false)}>Contact the institute</a></p>}
        {!busy&&msgs.at(-1)?.suggestions?.length>0&&<div className="quick">{msgs.at(-1).suggestions.map(q=><button key={q} onClick={()=>send(q)}>{q}</button>)}</div>}
        {busy&&<p className="assistant typing" aria-label="Typing"><i/><i/><i/></p>}
        {failed&&<p className="note">{failed.reason} <button onClick={()=>send(failed.message,true)}>Try again</button></p>}
        {msgs.length<3&&<div className="quick">{quick.map(q=><button key={q} onClick={()=>send(q)}>{q}</button>)}</div>}
        <span ref={end}/>
      </div>
      <form onSubmit={e=>{e.preventDefault();send(text)}}><input value={text} maxLength={500} onChange={e=>setText(e.target.value)} placeholder="Type your question" aria-label="Your question" autoFocus/><button disabled={busy||!text.trim()} aria-label="Send"><Send size={18}/></button></form>
    </motion.section>}</AnimatePresence>
    {!open&&<button className="fab" onClick={()=>setOpen(true)}><MessageSquare size={20}/>Ask SYNCX</button>}
  </>;
}
