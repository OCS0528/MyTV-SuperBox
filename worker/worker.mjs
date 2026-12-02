// MyTV-SuperBox: read-only CMS adapter; no video proxy or third-party code execution.
const ROOT = 'https://raw.githubusercontent.com/OCS0528/MyTV-SuperBox/main/docs/';
const UPSTREAM_VOD = 'https://raw.githubusercontent.com/hebijunge/tvbox-config/main/vod.json';
const SIZE = 20;
const ADULT_MARKERS = /(?:成人|色情|情色|成人视频|porn|sex|xxx|xxavs|91av|fqzy|jingpinx|apilsb|ckzy|semaozy|vipdytv|lovedan|jipin|msnii|xingba|laosebi|jkun|thzy|色猫|色逼|老色|精品下|鸡坤|湿园|桃花|番茄)/iu;
const json = (data, status=200, cache='no-store') => new Response(JSON.stringify(data), {status, headers:{'Content-Type':'application/json; charset=utf-8','Cache-Control':cache,'Access-Control-Allow-Origin':'*','X-Content-Type-Options':'nosniff'}});
function https(value) {
  try {const u = new URL(value); return u.protocol === 'https:' && !u.username && !u.password && !/[#$]/.test(u.href) ? u.href : '';} catch {return '';}
}
function categoryId(s) {
  let h=2166136261;
  for (const ch of s) {h=Mathul(h^ch.codePointAt(0),16777619);}
  return String(h>>>0);
}
function text(value, fallback='') {return typeof value==='string' ? value.slice(0,160) : fallback;}
function canonicalApi(value) {
  try {
    const u=new URL(value); u.hash=''; u.hostname=u.hostname.toLowerCase();
    u.pathname=u.pathname.replace(/\/+/g,'/').replace(/\/$/,'');
    u.searchParams.delete('ac');
    return u.toString().replace(/\?$/,'');
  } catch {return '';}
}
function upstreamSite(site, index) {
  const api=text(site?.api);
  const haystack=[site?.key,site?.name,api].filter(Boolean).join(' ');
  const identity=canonicalApi(api);
  if (site?.type!==1 || !/^https?:\/\//i.test(api) || !identity || ADULT_MARKERS.test(haystack)) return null;
  return {key:'hb-'+index+'-'+text(site.key,'site').replace(/[^\w.-]/g,'-').slice(0,64),name:text(site.name,'TVBox 点播源'),type:1,api,searchable:site.searchable===0?0:1,quickSearch:site.quickSearch===0?0:1,filterable:site.filterable===1?1:0,changeable:site.changeable===1?1:0,group:text(site.group,'TVBox 合并点播'),identity};
}
export async function config(origin) {
  const local={key:'mytv-public-vod',name:'MyTV 公版点播（918）',type:1,api:origin+'/api.php/provide/vod/?ac=list',searchable:1,quickSearch:1,filterable:1,changeable:1,group:'MyTV 公版片库'};
  let remote=[];
  try {
    const response=await fetch(UPSTREAM_VOD,{cf:{cacheEverything:true,cacheTtl:600},signal:AbortSignal.timeout(8000)});
    if (response.ok) {
      const data=await response.json();
      const seen=new Set([canonicalApi(local.api)]);
      for (const candidate of (Array.isArray(data?.sites)?data.sites:[]).map(upstreamSite)) {
        if (!candidate || seen.has(candidate.identity) || remote.length>=2000) continue;
        seen.add(candidate.identity);
        const {identity,...site}=candidate;
        remote.push(site);
      }
    }
  } catch {}
  return {sites:[local,...remote],lives:[{name:'MyTV 授权直播',type:0,url:ROOT+'live.m3u'}]};
}
export function cms(catalog, params) {
  if (catalog?.schema !== 'mytv-vod-1' || !Array.isArray(catalog.items)) throw Error('Invalid catalog');
  const categories = new Map();
  const ids = new Set();
  const entries=[];
  for (const item of catalog.items) {
    const url=https(item?.url);
    if (!url || !/^[a-f0-9]{24}$/i.test(item?.id || '') || !item.title) continue;
    const id=String(parseInt(item.id.slice(0,12),16));
    if (ids.has(id)) continue;
    ids.add(id);
    const category=String(item.category || 'Other');
    const tid=categoryId(category);
    categories.set(tid, {type_id:tid,type_name:category});
    entries.push({vod_id:id,type_id:tid,type_name:category,vod_name:String(item.title),vod_pic:https(item.poster),vod_year:String(item.attributes?.year||''),vod_remarks:'Open-license / public-domain catalog',vod_content:'Review the rights and attribution for each title: https://biskyt.github.io/legalFreeIPTVplaylist/credits.html',vod_play_from:'direct',vod_play_url:'Play$'+url});
  }
  let list=entries;
  const selected=params.get('ids');
  const t=params.get('t');
  const wd=(params.get('wd')||'').trim().toLowerCase();
  if(selected){const wanted=new Set(selected.split(',').slice(0,100));list=list.filter(x=>wanted.has(x.vod_id));}
  if(t)list=list.filter(x=>x.type_id===t);
  if(wd)list=list.filter(x=>x.vod_name.toLowerCase().includes(wd));
  const pg=Math.max(1,Math.min(100000,Number.parseInt(params.get('pg')||params.get('page')||'1',10)||1));
  const total=list.length;
  return {code:1,msg:'OK',page:pg,pagecount:Math.ceil(total/SIZE),limit:SIZE,total,class:[...categories.values()].sort((a,b)=>a.type_name.localeCompare(b.type_name)),list:selected?list:list.slice((pg-1)*SIZE,pg*SIZE)};
}
export default {async fetch(request){
  const u=new URL(request.url);
  if(request.method!=='GET')return json({error:'GET only'},405);
  if(u.pathname==='/config.json')return json(await config(u.origin),200,'public, max-age=300');
  if(u.pathname==='/'||u.pathname==='/health')return json({name:'MyTV-SuperBox CMS adapter',config:u.origin+'/config.json',catalog:ROOT+'vod.json',note:'Health endpoint confirms service only; not video playback.'});
  if(!['/api.php/provide/vod','/api.php/provide/vod/'].includes(u.pathname))return json({error:'Not found'},404);
  try {
    const response=await fetch(ROOT+'vod.json',{cf:{cacheEverything:true,cacheTtl:300},signal:AbortSignal.timeout(10000)});
    if(!response.ok)throw Error('Catalog unavailable');
    const catalog=await response.json();
    return json(cms(catalog,u.searchParams),200,'public, max-age=300');
  } catch {return json({code:0,msg:'Catalog temporarily unavailable',list:[]},503);}
}};