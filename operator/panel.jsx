import React,{useEffect,useState,useRef} from 'react'
import {createRoot} from 'react-dom/client'

function stamp(time){return time?new Date(time*1000).toLocaleString():'尚未访问'}
function Panel(){
 const [data,set]=useState(null),[tab,select]=useState(0),[error,warn]=useState(''),[notice,say]=useState('')
 const pending=useRef(false)
 async function run(action={},question){
  if(pending.current || (question&&!confirm(question)))return
  pending.current=true
  try{
   const res=await fetch('/control',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+sessionStorage.admin},body:JSON.stringify(action)})
   const d=await res.json()
   if(res.status===401){sessionStorage.removeItem('admin');set(null)}
   if(!res.ok)throw Error(d.detail)
   set(d);warn('')
   if(d.message)say(d.message)
  }catch(e){warn(e.message)}
  finally{pending.current=false}
 }
 useEffect(()=>{if(sessionStorage.admin)run()
  const t=setInterval(()=>{if(sessionStorage.admin)run()},8000)
  return ()=>clearInterval(t)},[])
 if(!data)return <form onSubmit={e=>{e.preventDefault();sessionStorage.admin=e.target.key.value.trim();run()}}>
 <em>◈ 同频 · 仅本机访问</em><h1>主控台</h1>
 <p>在项目目录运行以下命令，粘贴独立管理令牌。</p><p><code>pbcopy &lt; data/admin.token</code></p>
 <input name="key" required type="password" placeholder="管理令牌"/><button className="on">进入主控台</button><p role="alert">{error}</p></form>
 const {members,projects,tasks,leases,registration,events,now}=data
 const online=m=>m.enabled&&m.seen>now-120
 const active=tasks.filter(t=>t.owner&&!t.done)
 const stats=[['团队成员',members.length],['近期活跃',members.filter(online).length],['需求',projects.length],['进行中',active.length],['有效预约',leases.length]]
 const rows=[
 members.map(m=><article key={m.name}><div><strong>{m.name}</strong>　{!m.enabled?'已停用':online(m)?<em>● 近期活跃</em>:'离线'}<br/><small>{m.browser?'网页注册':'已有账号'} · {stamp(m.seen)}</small></div>
 <span>{active.filter(t=>t.owner===m.name).length} 个进行中</span>
 <button onClick={()=>run({op:'member',name:m.name,enabled:!m.enabled},m.enabled?'停用 '+m.name+'？其现有任务及预约会保留。':'恢复 '+m.name+' 的访问？')}>{m.enabled?'停用':'恢复'}</button></article>),
 active.map(t=><article key={t.id}><div><strong>T{t.id} · {t.title}</strong><br/><small>{projects[t.project-1]?.title} · {t.owner} · {t.progress||'暂无进度'}</small></div>
 <button onClick={()=>run({op:'release',task:t.id,name:t.owner},'释放 T'+t.id+' 及其文件预约？请先与 '+t.owner+' 确认已停止编辑。')}>释放任务</button></article>),
 leases.map(l=><article key={l.path}><div>{l.path}<br/><small>T{l.task} · {l.owner}</small></div>到期 {stamp(l.until)}</article>),
 events.map(([ts,text],i)=><article key={i}><small>{stamp(ts)}</small>{text}</article>)
 ][tab]
 return <><header><strong>◈ 同频　/　本机主控台</strong><a href="http://127.0.0.1:8741" target="_blank" rel="noreferrer">团队论坛 ↗</a><button onClick={()=>{sessionStorage.removeItem('admin');location.reload()}}>退出</button></header>
 <main><h1>工作区概览</h1>
 <nav><em>{registration?'● 注册开放':'注册暂停'}</em>
 <button onClick={()=>run({op:'registration',enabled:!registration},registration?'暂停新成员注册？现有成员可以继续使用。':'重新开放局域网注册？')}>{registration?'暂停注册':'开放注册'}</button>
 <button onClick={()=>run({op:'backup'},'在本机 data/backups 中创建数据库快照？')}>备份数据库</button>
 <button onClick={()=>run()}>刷新</button></nav>
 {error?<p role="alert">{error}</p>:<p><em>{notice}</em></p>}
 <section>{stats.map(([title,n])=><aside key={title}>{title}<b>{n}</b></aside>)}</section>
 <nav>{['成员管理','进行中任务','文件预约','管理记录'].map((title,i)=><button key={title} className={i===tab?'on':''} onClick={()=>select(i)}>{title}</button>)}</nav>
 {rows.length?rows:<article>暂无记录</article>}
 <footer>更新于 {stamp(now)} · 每 8 秒刷新 · 近期活跃统计最近两分钟的访问</footer></main></>
}
createRoot(document.getElementById('root')).render(<Panel/>)
