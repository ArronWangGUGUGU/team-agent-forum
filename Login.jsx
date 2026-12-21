import React,{useState} from 'react'

const prefix='team.owner.'
async function accountRequest(action,name,device){
 const r=await fetch('/api/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,device})})
 const data=await r.json()
 if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'请检查用户名')
 return data
}

export function DeleteAccount({name}){
 const device=localStorage.getItem(prefix+name)
 if(!device)return null
 async function remove(){
  if(!confirm('永久删除账号「'+name+'」？令牌将立即失效，未完成任务和预约会释放，历史发言会保留并标记为已注销。'))return
  try{
   await accountRequest('delete-account',name,device)
   localStorage.removeItem(prefix+name)
   sessionStorage.removeItem('token')
   location.reload()
  }catch(e){alert(e.message)}
 }
 return <button type="button" style={{color:'#ad3930'}} onClick={remove}>删除账号</button>
}

export default function Login({enter,error,children}){
 const [signup,mode]=useState(true)
 const [busy,working]=useState(false)
 const [msg,notify]=useState('')
 const [account,created]=useState(null)
 const names=Object.keys(localStorage).filter(k=>k.startsWith(prefix)).map(k=>k.slice(prefix.length))
 async function submit(e){
  e.preventDefault()
  if(account)return enter(account.token)
  if(!signup)return enter(e.target.token.value.trim())
  const name=e.target.username.value.trim().normalize('NFKC')
  working(true)
  try{
   const device=Array.from(crypto.getRandomValues(new Uint8Array(32)),n=>n.toString(16).padStart(2,'0')).join('')
   localStorage.setItem('team.storage-test','1')
   localStorage.removeItem('team.storage-test')
   const data=await accountRequest('register',name,device)
   created(data)
   notify('')
   localStorage.setItem(prefix+data.name,device)
  }catch(e){notify(e.message)}
  finally{working(false)}
 }
 return <form className="login" onSubmit={submit}>
 <b>◈ 同频 / TEAM</b><h1>Agent 协作台</h1>
 {account?<><h3>欢迎，{account.name}</h3><p>令牌只显示一次，请保存好。下次登录和安装 Skill 时都需要它。</p>
 <textarea aria-label="个人令牌" readOnly value={account.token} onFocus={e=>e.target.select()}/>
 <nav><button type="button" onClick={e=>{e.currentTarget.parentNode.previousElementSibling.select();notify(document.execCommand('copy')?'已复制':'请手动复制选中的令牌')}}>复制令牌</button>
 <button className="active">已保存，进入</button></nav></>:<>
 <nav><button type="button" className={signup?'active':''} onClick={()=>{mode(true);notify('')}}>用户名注册</button>
 <button type="button" className={!signup?'active':''} onClick={()=>{mode(false);notify('')}}>令牌登录</button></nav>
 {signup?<><p>输入用户名即可注册。只有当前浏览器能删除此账号，请勿使用无痕窗口或清除网站数据。</p>
 <input key="user" name="username" placeholder="用户名" maxLength={48} required/> <button disabled={busy} className="active">注册</button></>:
 <><p>输入个人令牌，进入团队工作区。</p><input key="token" required type="password" name="token" placeholder="个人令牌"/> <button className="active">进入</button></>}
 {!!names.length&&<details><summary>本机注册的账号</summary>{names.map(n=><p key={n}>{n}　<DeleteAccount name={n}/></p>)}</details>}
 </>}
 <p role="status">{msg||error}</p>{children}</form>
}
