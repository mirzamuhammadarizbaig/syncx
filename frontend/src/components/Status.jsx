export default function Status({error,retry}){
  return error?<p role="alert">{error} <button className="btn ghost" onClick={retry}>Try again</button></p>:<p role="status">Loading…</p>;
}
