export default function Table({rows,head=true}){
  return <div className="scroll"><table><tbody>{rows.map((r,i)=><tr key={i}>{r.map((c,j)=>head&&!i?<th key={j}>{c}</th>:<td key={j}>{c}</td>)}</tr>)}</tbody></table></div>;
}
