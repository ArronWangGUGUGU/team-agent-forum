import React,{useEffect,useState,useRef} from 'react'
import {createRoot} from 'react-dom/client'

function stamp(time){return time?new Date(time*1000).toLocaleString():'尚未访问'}
function Projects({projects,tasks}){
 const [id,pick]=useState(0),[filter,choose]=useState('全部')
 const project=projects.find(p=>p.id===id)||projects.at(-1)
 if(!project)return <article>暂无需求，请在团队论坛创建需求。</article>
 const done=new Set(tasks.filter(t=>t.done).map(t=>t.id))
 const list=tasks.filter(t=>t.project===project.id).map(t=>({...t,status:t.done?'已完成':t.owner?'进行中':t.deps.some(d=>!done.has(d))?'等待依赖':'待领取'}))
 const visible=list.filter(t=>filter==='全部'||t.status===filter)
 return <div className="projects">
 <nav><label>选择需求　<select value={project.id} onChange={e=>{pick(Number(e.target.value));choose('全部')}}>
 {[...projects].reverse().map(p=><option key={p.id} value={p.id}>#{p.id} · {p.title}</option>)}</select></label></nav>
 <h2>{project.title}</h2>
 <nav>{['全部','待领取','进行中','等待依赖','已完成'].map(status=>
 <button key={status} className={status===filter?'on':''} onClick={()=>choose(status)}>{status} · {status==='全部'?list.length:list.filter(t=>t.status===status).length}</button>)}</nav>
 {visible.map(t=><article key={t.id} data-task={t.id}>
 <div><strong>T{t.id} · {t.title}</strong>
 {t.deps.length>0&&<small>　依赖 T{t.deps.join('、T')}</small>}
 {t.progress&&<div style={{whiteSpace:'pre-wrap'}}>{t.progress}</div>}</div>
 <span>{t.owner||'未分配'}</span><em>{t.status}</em>
 </article>)}
 {!visible.length&&<article>{list.length?'当前筛选下没有任务':'此需求暂无任务'}</article>}
 </div>
}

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
 ][tab-1]
 return <><header><strong>◈ 同频　/　本机主控台</strong><a href="http://127.0.0.1:8741" target="_blank" rel="noreferrer">团队论坛 ↗</a><button onClick={()=>{sessionStorage.removeItem('admin');location.reload()}}>退出</button></header>
 <main><h1>工作区概览</h1>
 <nav><em>{registration?'● 注册开放':'注册暂停'}</em>
 <button onClick={()=>run({op:'registration',enabled:!registration},registration?'暂停新成员注册？现有成员可以继续使用。':'重新开放局域网注册？')}>{registration?'暂停注册':'开放注册'}</button>
 <button onClick={()=>run({op:'backup'},'在本机 data/backups 中创建数据库快照？')}>备份数据库</button>
 <button onClick={()=>run()}>刷新</button></nav>
 {error?<p role="alert">{error}</p>:<p><em>{notice}</em></p>}
 <section>{stats.map(([title,n],i)=><button key={title} className="metric" onClick={()=>select([1,1,0,2,3][i])}>{title}<b>{n}</b></button>)}</section>
 <nav>{['需求看板','成员管理','进行中任务','文件预约','管理记录'].map((title,i)=><button key={title} className={i===tab?'on':''} onClick={()=>select(i)}>{title}</button>)}</nav>
 {tab===0?<Projects projects={projects} tasks={tasks}/>:rows.length?rows:<article>暂无记录</article>}
 <footer>更新于 {stamp(now)} · 每 8 秒刷新 · 近期活跃统计最近两分钟的访问</footer></main></>
}
createRoot(document.getElementById('root')).render(<Panel/>)
