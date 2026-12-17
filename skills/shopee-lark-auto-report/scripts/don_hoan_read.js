window.__dh='';const OLD=[/*OLD*/];(async()=>{const S=ms=>new Promise(r=>setTimeout(r,ms)),D=document,$=(s,e=D)=>[...e.querySelectorAll(s)];
const rows=()=>$('a.return-row-item'),tot=()=>+((D.body.innerText.match(/([\d.]+) Yêu cầu/)||[0,'-1'])[1].replace(/\./g,''));
const tab=t=>$('[class*=tabs__nav-tab]').find(e=>e.innerText.trim().startsWith(t)&&e.innerText.length<60);
const btn=t=>$('button').find(b=>b.innerText.trim().startsWith(t));
const cnt=b=>b?+((b.innerText.match(/\((\d+)\)/)||[0,0])[1]):0;
const M=new Map(),N={};
const dt=s=>((s||'').match(/\d\d[-\/]\d\d[-\/]\d{4}/)||[''])[0].replace(/-/g,'/');
const LB=/^(Đã lấy hàng|Đã giao|Giao hàng không thành công|Lấy hàng không thành công|Chưa lấy hàng|Đang .*|Chờ lấy hàng|Thất lạc.*|Đã hủy|Hàng thất lạc.*)$/;
const one=(a,src)=>{const t=a.innerText.split('\n').map(x=>x.trim()).filter(Boolean),i=t.findIndex((x,k)=>x==='Hoàn tiền'&&/^₫/.test(t[k+1]||''));
 const p=t.slice(i),ids=$('.id-content',a).map(e=>e.innerText.trim()),q=p.findIndex((v,k)=>k>6&&/^(Hoàn tiền ngay|Trả hàng & Hoàn tiền)$/.test(v)),st=q<0?8:q+1,x=p.slice(st+1),nm=($('.ct-item-product-info-title,.ct-item-product-name',a)[0]||{innerText:''}).innerText.replace(/Sản Phẩm Bán Chạy/,'').trim().slice(0,32);
 let ds='',k=0;if(x[0]&&!LB.test(x[0])){ds=x[0];k=1}
 const sh=[];let tr='',act=[],h='';
 for(;k<x.length;k++){const v=x[k];if(LB.test(v)){const d=dt(x[k+1]);sh.push(v+' '+d);if(d)k++}else if(/^Hết hạn sau/.test(v))h=v.slice(12);else if(/Nhận hàng trong/.test(v))act.push('N');else if(/Yêu cầu bồi thường/.test(v))act.push('B');else if(/^Khiếu Nại/i.test(v))act.push('K');else if(/^Chấp nhận/i.test(v))act.push('C');else if(/^Hoàn Tiền$/i.test(v))act.push('H');else if(/bằng chứng/i.test(v))act.push('E');else if(/^[A-Z0-9]{10,}$/.test(v))tr=v}
 const kd=/kiểm tra hàng|nguyên vẹn/.test(ds)?'v':/trước/.test(ds)?'<'+dt(ds):/sau \d/.test(ds)?'>'+dt(ds):ds.slice(0,40);
 const o=ids[0];if(!o||i<0){N.loi=(N.loi||0)+1;return}
 const m=M.get(o);if(m){if(src&&!m.s.includes(src))m.s+=src;return}
 M.set(o,{s:src,r:[o,($('.username',a)[0]||{innerText:''}).innerText.trim(),nm,p[1].replace(/[₫.]/g,''),p[3].replace(/[₫.]/g,''),p[6],p[q]==='Hoàn tiền ngay'?'HT':'TH',p[st],kd,sh[0]||'',sh[1]||'',tr,act.join(''),h]})};
const grab=async(src,mx=6,f)=>{await S(3000);const n=tot();N[src]=n;for(let g=0;g<mx;g++){rows().forEach(a=>{if(!f||f(a.innerText))one(a,src)});const nx=D.querySelector('.eds-pager__button-next');if(!nx||nx.disabled||/disabled/.test(nx.className)||(g+1)*40>=n)break;nx.click();await S(3000)}};
for(let g=0;g<15&&!tab('Đang trả hàng');g++)await S(1000);
const hd=btn('Đã hiểu');if(hd)hd.click();
const shop=(D.body.innerText.match(/\b__U__\b/)||[''])[0];
if(!shop||!tab('Đang trả hàng')){window.__dh='LOI_TRANG'}else{await S(2000);
 tab('Đang trả hàng').click();await grab('R');
 tab('Tất cả').click();await S(1500);const t2=$('[class*=tabs__nav-tab]').filter(e=>e.innerText.trim()==='Tất cả')[0];if(t2)t2.click();await S(2500);
 for(const [c,t] of [['K','Kiểm tra hàng hoàn'],['P','Phản hồi quyết định'],['E','Cần cung cấp bằng chứng'],['T','Thương lượng với']]){const b=$('button').find(z=>/quick-filt/.test(z.className)&&z.innerText.trim().startsWith(t)),q=cnt(b);N[c]=q;if(q){b.click();await grab(c);const x=btn('Đặt lại');if(x)x.click();await S(2500)}}
 tab('Shopee đang xem xét').click();await grab('X');
 const bk=t=>!/Yêu cầu bị hu|Đang xem xét/i.test(t)&&(t.match(/Đã giao|Đã lấy hàng/g)||[]).length<2&&!/Đã giao hàng ngày/.test(t);
 for(const [c,t] of [['V','Đơn Trả hàng'],['G','Đơn Giao hàng không']]){tab(t).click();await grab(c,1,bk)}
 const mis=OLD.filter(o=>!M.has(o)).slice(0,25);if(mis.length){$('[class*=tabs__nav-tab]').find(e=>/^Tất cả \(/.test(e.innerText.trim())&&e.innerText.length<60).click();await S(3500);
  const w=a=>{const t=a.innerText;return /Nhận hàng trong|Khiếu Nại\n|Hết hạn sau/.test(t)?5:/đang trả hàng|Chờ bạn|đang xem xét|Đã khiếu nại/.test(t)?4:/Bồi Hoàn|Bồi thường\s+₫/.test(t)?3:/từ chối/.test(t)?2:/Trả hàng & Hoàn tiền/.test(t)?1:0};
  for(const o of mis){const i=$('input').find(e=>/Mã đơn hàng/.test(e.placeholder||''));Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(i,o);i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}));await S(300);$('button').find(b=>b.innerText.trim()==='Tìm kiếm').click();
   for(let g=0;g<6;g++){await S(1000);if(g>1&&rows().length&&rows().every(a=>a.querySelector('.id-content').innerText.trim()===o))break}
   const r=rows().filter(a=>a.querySelector('.id-content').innerText.trim()===o).sort((a,b)=>w(b)-w(a))[0];if(r)one(r,'D')}}
 N.D=mis.length;
 const L=[...M.values()].map(m=>[m.s,...m.r].join('~'));
 const b=L.join('\n');let c=0;for(const ch of b)c=(c*31+ch.codePointAt(0))%1000003;
 window.__dh='DH|'+shop+'|'+L.length+'|'+c+'|'+JSON.stringify(N).replace(/"/g,'')+'\n'+b}})().catch(e=>{window.__dh='LOI|'+e.message});'BAT_DAU'
