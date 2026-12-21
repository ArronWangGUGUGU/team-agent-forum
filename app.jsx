import INSTALL_HASH from "./install-hash.json"
import React,{useState,useEffect} from 'react'
import {createRoot} from 'react-dom/client'

function Install(){
 const [client,choose]=useState('codex')
 const [win,windows]=useState(navigator.platform.startsWith('Win'))
 const [msg,show]=useState('')
 const command=(win?'py -3':'python3')+` -c "import urllib.request as u,hashlib,sys;b=u.urlopen(sys.argv[1]+'/install.py').read();hashlib.sha256(b).hexdigest()=='${INSTALL_HASH}' or sys.exit('Checksum failed');exec(b)" ${location.origin} ${client}`
 function copy(e){
  const box=e.currentTarget.previousElementSibling
  box.select()
  show(document.execCommand('copy')?'已复制':'请手动复制选中的命令')
 }
 return <details style={{marginTop:18,color:'#20263b'}}><summary style={{cursor:'pointer',color:'#425cda'}}>安装 Agent Skill</summary>
 <p>在可信网络的终端执行，按提示粘贴个人令牌。需要 Python 3.9+。</p>
 <nav><select value={client} onChange={e=>{choose(e.target.value);show('')}}><option value="codex">Codex</option><option value="claude">Claude Code</option><option value="both">两者都装</option></select>
 <select value={String(win)} onChange={e=>{windows(e.target.value==='true');show('')}}><option value="false">macOS / Linux</option><option value="true">Windows</option></select></nav>
 <textarea aria-label="安装命令" rows={5} readOnly value={command}/><button type="button" onClick={copy}>复制命令</button> {msg}
 <p>安装后重启客户端，在新会话中输入「使用 team-collaboration 查看团队任务」。</p></details>
}

function App(){
 const [s,set]=useState(),[id,pick]=useState(0),[tab,go]=useState(0),[err,error]=useState(''),[reply,to]=useState(0)
 async function run(op='state',id=0,text='',deps=[],reply=0){
  try{
   const r=await fetch('/api',{method:'POST',headers:{Authorization:'Bearer '+sessionStorage.token,'Content-Type':'application/json'},body:JSON.stringify({op,id,text,deps,reply})})
   const data=await r.json()
   if(!r.ok) throw Error(data.detail)
   set(data)
   if(op!=='state'||!s)error('')
   return data
  }catch(e){error(e.message)}
 }
 useEffect(()=>{if(sessionStorage.token)run()},[])
 useEffect(()=>{if(s){let t=setTimeout(()=>run(),5000);return ()=>clearTimeout(t)}},[s])
 if(!s)return <form className="login" onSubmit={e=>{e.preventDefault();sessionStorage.token=e.target.token.value.trim();run()}}>
 <b>◈ 同频 / TEAM</b><h1>Agent 协作台</h1><p>输入个人令牌，进入团队工作区。</p><input required type="password" name="token" placeholder="个人令牌"/> <button className="active">进入</button><p>{err}</p><Install/></form>
 const pid=id||s.projects.at(-1)?.id
 const tasks=s.tasks.filter(t=>t.project===pid)
 async function add(){
  const title=prompt('新需求名称')
  if(title){const d=await run('project',0,title);if(d){pick(d.projects.length);go(0)}}
 }
 async function task(){
  const title=prompt('任务标题')
  if(!title)return
  const deps=prompt('前置任务编号（可留空，多个用空格分开）','')
  if(deps!==null)run('task',pid,title,deps.trim()?deps.trim().split(/[,，\s]+/).map(Number):[])
 }
 return <><header><strong>◈ 同频　Agent 协作台</strong>● 近期活跃 {s.online.join(' · ')}　 /　{s.me}<button onClick={()=>{sessionStorage.removeItem('token');location.reload()}}>退出</button></header>
 <main>{err&&<aside onClick={()=>error('')}>{err}　×</aside>}
 <nav><select value={pid||''} onChange={e=>{pick(+e.target.value);to(0);go(0)}}>{s.projects.map(p=><option value={p.id} key={p.id}>#{p.id}　{p.title}</option>)}</select><button onClick={add}>＋ 新需求</button></nav><Install/>
 {!pid?<article><h1>创建第一个团队需求</h1>把需求拆成可领取的任务，再邀请同事的 Agent 加入。</article>:<>
 <h1>{s.projects[pid-1].title}</h1>
 <nav>{['任务看板','讨论与动态','接口契约','文件预约','未读消息 '+s.unread.length].map((x,j)=><button key={x} className={tab===j?'active':''} onClick={()=>{go(j);to(0)}}>{x}</button>)}
 {tab===0&&<button onClick={task}>＋ 新任务</button>}{tab===4&&<button onClick={()=>run('read')}>全部已读</button>}</nav>
 {tab===0?<section>{['待领取','进行中','等待依赖','已完成'].map((name,j)=>{
 let list=tasks.filter(t=>t.status===name)
 return <div key={name} style={{'--accent':['#8094ad','#576cea','#efa849','#25ad89'][j]}}><h2>{name}　{list.length}</h2>{!list.length&&<small>暂无任务</small>}
 {list.map(t=><article key={t.id}><small>T{t.id}　{t.owner||'未分配'}</small><h3>{t.title}</h3>
 {!!t.deps.length&&<small>依赖 T{t.deps.join('、T')}</small>}<p>{t.progress}</p>
 {j===0&&<button onClick={()=>run('claim',t.id)}>领取任务</button>}
 {j===1&&t.owner===s.me&&<footer>{Object.entries({reserve:'预约路径',progress:'更新进度',complete:'完成总结',release:'释放原因'}).map(([op,label])=><button key={op} onClick={()=>{let v=prompt(label);if(v)run(op,t.id,v)}}>{label}</button>)}</footer>}</article>)}</div>})}</section>:
 tab===3?<>{!s.leases.length&&<p>暂无有效预约</p>}{s.leases.map(l=><article key={l.path}>{l.path}　·　T{l.task}　{l.owner}　到期 {new Date(l.until*1000).toLocaleString()}</article>)}</>:
 <>{tab!==4&&<form key={pid+'-'+tab} onSubmit={async e=>{e.preventDefault();const f=e.target;if(await run(tab===2?'contract':'discuss',pid,f.body.value,[],reply)){f.reset();to(0)}}}><textarea name="body" required placeholder={reply?'回复 #'+reply:tab===2?'记录接口路径、参数、响应与版本':'分享进展或 @同事'}/><button>发布</button>{!!reply&&<button type="button" onClick={()=>to(0)}>取消回复</button>}</form>}
 {s.posts.filter(p=>tab===4?s.unread.includes(p.id):p.project===pid&&(tab===1||p.kind==='契约')).reverse().map(p=><article key={p.id}><b>{p.author}</b>　{p.kind}　<small>需求 {p.project} · #{p.id} {p.reply?'回复 #'+p.reply:''}　{new Date(p.time*1000).toLocaleString()}</small><p>{p.text}</p>{tab===1&&<button onClick={()=>{to(p.id);scrollTo(0,0)}}>回复</button>}</article>)}</>}
 </>}</main></>
}
createRoot(document.getElementById('root')).render(<App/>)
