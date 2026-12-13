const pages = [
  ['index.html','系统总览','M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z'],
  ['nyctaxi.html','纽约区域网络','M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15 M15 6v15'],
  ['evaluation.html','预测评估','M3 3v18h18 M7 14l5-6 4 3 5-7'],
  ['navigation.html','导航实验','M3 10L21 3l-7 18-3-8z']
]
const page = location.pathname.split('/').pop() || 'index.html'
const query = new URLSearchParams(location.search)
// 兼容旧版评估页保存的回放链接。
if(page==='index.html' && (query.has('forecast') || query.has('target'))){
  location.replace('navigation.html'+location.search)
}
const menu = document.createElement('header')
menu.innerHTML = `
  <a class="brand" href="/index.html?v=20261213"><svg viewBox="0 0 36 36" aria-hidden="true">
    <rect width="36" height="36" rx="10" fill="#51e1c2"/>
    <path d="M8 24L16 10L21 24L28 12" stroke="#112540" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>行迹</a>
  <small>智能交通实验室</small>
  <nav aria-label="主菜单">${pages.map(([file,name,path])=>`
    <a href="${file+'?v=20261213'}" ${file===page?'aria-current="page"':''}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg>${name}
    </a>`).join('')}</nav>`
document.currentScript.after(menu)
