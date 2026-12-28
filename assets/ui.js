/* Tenant Recipes UI: copy buttons on code blocks, "Copy steps" and print buttons. No dependencies. */
/* Clickjacking guard: GitHub Pages cannot send X-Frame-Options / frame-ancestors, so refuse to render inside a frame. */
if(window.top!==window.self){document.documentElement.style.display="none";try{window.top.location.replace(window.self.location.href)}catch(e){}}
document.addEventListener("DOMContentLoaded",function(){
function copy(t,b,lab){function ok(){b.classList.add("ok");var s=b.querySelector("span")||b;var o=s.textContent;s.textContent="Copied";setTimeout(function(){s.textContent=lab||o;b.classList.remove("ok")},1600)}
if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(t).then(ok,function(){})}else{var a=document.createElement("textarea");a.value=t;document.body.appendChild(a);a.select();try{document.execCommand("copy");ok()}catch(e){}a.remove()}}
document.querySelectorAll("pre.cb").forEach(function(p){var bar=document.createElement("div");bar.className="cb-act";
var lang=p.getAttribute("data-lang-label");if(lang){var sp=document.createElement("span");sp.className="cb-lang";sp.textContent=lang;bar.appendChild(sp);p.classList.add("has-lang")}
var b=document.createElement("button");b.type="button";b.className="cp";b.textContent="Copy";b.setAttribute("aria-label","Copy command to clipboard");
b.addEventListener("click",function(){var cd=p.querySelector("code");copy(cd?cd.innerText:p.innerText,b,"Copy")});bar.appendChild(b);p.appendChild(bar)});
document.querySelectorAll("[data-copy-md]").forEach(function(b){var cache=null;var lab=(b.querySelector("span")||b).textContent;
b.addEventListener("click",function(){if(cache!==null){copy(cache,b,lab);return}
var url=b.getAttribute("data-copy-md");if(!url)return;
fetch(url,{credentials:"same-origin"}).then(function(r){if(!r.ok)throw new Error("HTTP "+r.status);return r.text()}).then(function(txt){cache=txt;copy(txt,b,lab)}).catch(function(){var s=b.querySelector("span")||b;s.textContent="Failed";setTimeout(function(){s.textContent=lab},1600)})})});
document.querySelectorAll("[data-copy]").forEach(function(b){var src=document.getElementById(b.dataset.copy);if(!src)return;var lab=(b.querySelector("span")||b).textContent;
b.addEventListener("click",function(){copy(src.textContent,b,lab)})});
document.querySelectorAll("[data-share-copy]").forEach(function(b){b.addEventListener("click",function(){copy(b.dataset.shareCopy,b)})});
/* X on iOS/Android: open the X app's compose screen via twitter://post; if the page is still visible after 1.5 s (app missing), fall back to the web intent. Desktop keeps the plain link. */
if(/iPhone|iPad|iPod|Android/i.test(navigator.userAgent)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1)){document.querySelectorAll("[data-x-app]").forEach(function(a){a.addEventListener("click",function(ev){ev.preventDefault();
var t=0,stop=function(){clearTimeout(t);document.removeEventListener("visibilitychange",vis);window.removeEventListener("pagehide",stop)},vis=function(){if(document.hidden)stop()};
document.addEventListener("visibilitychange",vis);window.addEventListener("pagehide",stop);
t=setTimeout(function(){stop();if(!document.hidden)location.href=a.href},1500);
location.href="twitter://post?message="+encodeURIComponent(a.dataset.title+" "+a.dataset.url+(a.dataset.tags?" "+a.dataset.tags:""))})})}
if(navigator.share){document.querySelectorAll("[data-share-native]").forEach(function(b){b.hidden=false;b.addEventListener("click",function(){navigator.share(b.dataset.tags?{title:b.dataset.title,text:b.dataset.title+" "+b.dataset.tags,url:b.dataset.url}:{title:b.dataset.title,url:b.dataset.url}).catch(function(){})})})}
document.querySelectorAll("[data-print]").forEach(function(b){b.addEventListener("click",function(){window.print()})});
});
/* Patch Tuesday countdown: second Tuesday of the month, 10:00 America/Los_Angeles (DST-aware via Intl).
   Rendered as a split-flap clock (DD:HH:MM:SS); the flip animation is skipped with prefers-reduced-motion. */
(function(){
function init(){var w=document.querySelectorAll("[data-pt]");if(!w.length||!window.Intl)return;
var fmt;try{fmt=new Intl.DateTimeFormat("en-US",{timeZone:"America/Los_Angeles",hourCycle:"h23",year:"numeric",month:"numeric",day:"numeric",hour:"numeric",minute:"numeric"})}catch(e){return}
function wall(t){var o={};fmt.formatToParts(new Date(t)).forEach(function(p){o[p.type]=+p.value});return Date.UTC(o.year,o.month-1,o.day,o.hour%24,o.minute)}
function la(y,m,d,h){var g=Date.UTC(y,m,d,h),t=g-(wall(g)-g);return g-(wall(t)-t)}
function release(y,m){var w0=new Date(Date.UTC(y,m,1)).getUTCDay();return la(y,m,1+((2-w0+7)%7)+7,10)}
var DAY=864e5,rm=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)");
function target(now){var p=wall(now),d=new Date(p),y=d.getUTCFullYear(),m=d.getUTCMonth(),t=release(y,m);
if(now>=t+DAY){m++;if(m>11){m=0;y++}t=release(y,m)}return t}
function pl(n,s){return n+" "+s+(n===1?"":"s")}
function p2(n){return(n<10?"0":"")+n}
var U=[["d","Days"],["h","Hours"],["m","Min"],["s","Sec"]];
w.forEach(function(el){var c=el.querySelector(".pt-clock");if(!c)return;var h="";
U.forEach(function(u,i){h+=(i?'<span class="pt-sep" aria-hidden="true">:</span>':"")+'<span class="pt-u" aria-hidden="true"><span class="fl" data-u="'+u[0]+'">'
+'<span class="fl-t"><b>00</b></span><span class="fl-b"><b>00</b></span><span class="fl-ft"><b>00</b></span><span class="fl-fb"><b>00</b></span></span><i>'+u[1].toUpperCase()+'</i></span>'});
c.innerHTML=h;el._fl={};c.querySelectorAll(".fl").forEach(function(f){el._fl[f.getAttribute("data-u")]={el:f,v:null,t:0}})});
function set(f,v){if(f.v===v)return;var o=f.v===null?v:f.v,e=f.el,q=function(s){return e.querySelector(s+" b")};f.v=v;clearTimeout(f.t);
if(o===v||(rm&&rm.matches)||document.hidden){e.classList.remove("go");q(".fl-t").textContent=q(".fl-b").textContent=v;return}
e.classList.remove("go");void e.offsetWidth;q(".fl-t").textContent=v;q(".fl-b").textContent=o;q(".fl-ft").textContent=o;q(".fl-fb").textContent=v;e.classList.add("go");
f.t=setTimeout(function(){q(".fl-b").textContent=v;e.classList.remove("go")},600)}
function tick(){var now=Date.now(),t=target(now),loc=new Date(t).toLocaleString(undefined,{weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"});
w.forEach(function(el){var tx=el.querySelector(".pt-t"),c=el.querySelector(".pt-clock"),live=now>=t;el.classList.toggle("live",live);
if(live){if(c)c.hidden=true;if(!el._lv){var lt=el.getAttribute("data-latest");el._lv=1;
tx.innerHTML="<b>Patch Tuesday is live.</b> Microsoft's updates came out at 10:00 PT (<span class=\"pt-w\">"+loc+" your time</span>)."+(lt?' <a href="'+lt+'">Read our summary →</a>':"")}return}
el._lv=0;var r=Math.max(0,Math.floor((t-now)/1e3)),d=Math.floor(r/86400),h=Math.floor(r%86400/3600),m=Math.floor(r%3600/60),s=r%60;
var txt='Next release <span class="pt-w">'+loc+" your time</span> <span class=\"pt-w\">(10:00 PT)</span>";if(tx.innerHTML!==txt)tx.innerHTML=txt;
if(c&&el._fl){c.hidden=false;var lab="Next Patch Tuesday in "+pl(d,"day")+", "+pl(h,"hour")+", "+pl(m,"minute");if(c.getAttribute("aria-label")!==lab)c.setAttribute("aria-label",lab);
set(el._fl.d,p2(Math.min(d,99)));set(el._fl.h,p2(h));set(el._fl.m,p2(m));set(el._fl.s,p2(s))}})}
tick();setInterval(tick,1000)}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init()})();

/* Menu (button + panel). Links are plain <a>: no preventDefault, no touch handlers; outside taps close via click only. */
(function(){var bt=document.querySelector(".nv-mb"),pn=document.getElementById("nv-menu");if(!bt||!pn)return;
var here=location.pathname.replace(/index\.html$/,"");
pn.querySelectorAll("a").forEach(function(a){var p=a.pathname.replace(/index\.html$/,"");if(p===here&&p!=="/"&&!a.hash)a.setAttribute("aria-current","page")});
function set(o,focusBtn){pn.hidden=!o;bt.setAttribute("aria-expanded",o?"true":"false");bt.setAttribute("aria-label",o?"Close menu":"Menu");document.documentElement.classList.toggle("nv-open",o);if(!o&&focusBtn)bt.focus()}
bt.addEventListener("click",function(){var o=pn.hidden;set(o);if(o&&!matchMedia("(hover:none)").matches){var f=pn.querySelector("a");if(f)f.focus()}});
document.addEventListener("keydown",function(e){if(e.key==="Escape"&&!pn.hidden)set(false,true)});
document.addEventListener("click",function(e){if(pn.hidden)return;var t=e.target;if(t.closest&&(t.closest("#nv-menu")||t.closest(".nv-mb")))return;set(false)});
pn.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a");if(a&&a.hash&&a.pathname===location.pathname)setTimeout(function(){set(false)},0)});
window.addEventListener("pageshow",function(){set(false)});})();
/* Back to top with circular SVG progress ring + Reading progress bar on article pages */
(function(){var C=128.81;var b=document.createElement("button");b.type="button";b.className="btt";b.setAttribute("aria-label","Back to top");b.title="Back to top";
b.innerHTML='<svg class="btt-ring" viewBox="0 0 46 46" aria-hidden="true"><circle class="btt-track" cx="23" cy="23" r="20.5"/><circle class="btt-prog" cx="23" cy="23" r="20.5" stroke-dasharray="'+C+'" stroke-dashoffset="'+C+'"/></svg><svg class="btt-arr" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg>';
document.body.appendChild(b);
var ring=b.querySelector(".btt-prog"),bar=null;
if(document.body&&document.body.getAttribute("data-article")==="1"){bar=document.createElement("progress");bar.className="rp-bar";bar.max=100;bar.value=0;bar.setAttribute("aria-hidden","true");document.body.insertBefore(bar,document.body.firstChild)}
var on=false,raf=0;
function calc(){raf=0;var y=window.scrollY||document.documentElement.scrollTop||0;
var max=Math.max(0,(document.documentElement.scrollHeight||0)-window.innerHeight);
var pct=max>0?Math.min(1,Math.max(0,y/max)):0;
var s=y>600;if(s!==on){on=s;b.classList.toggle("on",s);b.tabIndex=s?0:-1}
if(ring)ring.setAttribute("stroke-dashoffset",(C*(1-pct)).toFixed(2));
if(bar){bar.value=Math.round(pct*1000)/10;bar.classList.toggle("on",y>20)}}
function sched(){if(!raf)raf=requestAnimationFrame(calc)}
b.tabIndex=-1;window.addEventListener("scroll",sched,{passive:true});window.addEventListener("resize",sched,{passive:true});calc();
b.addEventListener("click",function(){var rm=matchMedia("(prefers-reduced-motion: reduce)").matches;window.scrollTo({top:0,behavior:rm?"auto":"smooth"});
 var t=document.getElementById("top");if(t)t.focus({preventScroll:true})});})();
/* What's new bar under the header: toggle the dropdown list; Escape, outside click or following a link closes it. */
(function(){var w=document.getElementById("wn");if(!w)return;var b=w.querySelector(".wn-x");if(!b)return;b.hidden=false;
function set(o){w.classList.toggle("open",o);b.setAttribute("aria-expanded",o?"true":"false")}
b.addEventListener("click",function(e){e.stopPropagation();set(!w.classList.contains("open"))});
document.addEventListener("keydown",function(e){if(e.key==="Escape"&&w.classList.contains("open")){set(false);b.focus()}});
document.addEventListener("click",function(e){if(w.classList.contains("open")&&!(e.target.closest&&e.target.closest("#wn")))set(false)});
window.addEventListener("pageshow",function(){set(false)});})();

/* UX Pack 1: Scrollspy for "On this page" (.ps-toc and .gd-toc) */
(function(){function init(){var links=[].slice.call(document.querySelectorAll('.ps-toc a[href^="#"], .gd-toc a[href^="#"]'));if(!links.length)return;
var items=[];links.forEach(function(a){var id=a.getAttribute("href").slice(1);var el=id&&document.getElementById(id);if(el)items.push({a:a,el:el})});if(!items.length)return;
var cur=null,raf=0;
function setActive(a){if(cur===a)return;if(cur){cur.removeAttribute("aria-current");cur.classList.remove("is-active")}cur=a;if(cur){cur.setAttribute("aria-current","location");cur.classList.add("is-active")}}
function upd(){raf=0;var y=window.scrollY||document.documentElement.scrollTop||0;
var atBottom=(y+window.innerHeight)>=(document.documentElement.scrollHeight-40);
var hit=items[0].a;
if(atBottom){hit=items[items.length-1].a}else{for(var i=0;i<items.length;i++){if(items[i].el.getBoundingClientRect().top<=120)hit=items[i].a;else break}}
setActive(hit)}
function sched(){if(!raf)raf=requestAnimationFrame(upd)}
window.addEventListener("scroll",sched,{passive:true});window.addEventListener("resize",sched,{passive:true});window.addEventListener("hashchange",sched);upd()}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init()})();
/* UX Pack 1: Clickable heading anchor links (#) with clipboard copy */
(function(){function init(){if(!document.body||document.body.getAttribute("data-article")!=="1")return;
var heads=document.querySelectorAll("article.doc h2[id], article.doc h3[id], .gd-body h2[id], .gd-body h3[id]");
heads.forEach(function(h){if(h.classList.contains("sr")||h.closest(".vc-h")||h.closest(".hv")||h.querySelector(".h-anc"))return;
var id=h.id;if(!id)return;var label=(h.textContent||"").trim();
var btn=document.createElement("button");btn.type="button";btn.className="h-anc";btn.textContent="#";
btn.setAttribute("aria-label","Copy link to section: "+label);btn.title="Copy link to section";
btn.addEventListener("click",function(e){e.preventDefault();var url=location.origin+location.pathname+"#"+id;
try{history.replaceState(null,"","#"+id)}catch(err){}
function ok(){btn.classList.add("ok");btn.textContent="Copied";setTimeout(function(){btn.textContent="#";btn.classList.remove("ok")},1600)}
if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(url).then(ok,function(){})}else{var a=document.createElement("textarea");a.value=url;document.body.appendChild(a);a.select();try{document.execCommand("copy");ok()}catch(err){}a.remove()}});
h.classList.add("has-anc");h.appendChild(btn)})}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init()})();
/* UX Pack 1: Interactive implementation steps checklist (localStorage) for recipes, news & security */
(function(){function init(){document.querySelectorAll("ol.steps[data-step-check]").forEach(function(ol){
var key="tr:steps:"+ol.getAttribute("data-step-check");
var lis=[].slice.call(ol.children).filter(function(el){return el.tagName==="LI"});if(!lis.length)return;
ol.classList.add("is-ck");
var saved={};try{var raw=localStorage.getItem(key);if(raw){var arr=JSON.parse(raw);if(Array.isArray(arr))arr.forEach(function(i){saved[i]=true})}}catch(e){}
var bar=document.createElement("div");bar.className="st-bar";
var prog=document.createElement("span");prog.className="st-prog";prog.setAttribute("role","status");prog.setAttribute("aria-live","polite");
var meter=document.createElement("progress");meter.className="st-meter";meter.max=lis.length;meter.value=0;meter.setAttribute("aria-hidden","true");
var rst=document.createElement("button");rst.type="button";rst.className="st-rst";rst.textContent="Reset";rst.hidden=true;
bar.appendChild(prog);bar.appendChild(meter);bar.appendChild(rst);ol.parentNode.insertBefore(bar,ol);
var boxes=[];
function sync(){var done=[],n=0;boxes.forEach(function(cb,idx){var on=cb.checked;lis[idx].classList.toggle("is-done",on);if(on){done.push(idx);n++}});
prog.textContent=n+" of "+lis.length+" done";meter.value=n;rst.hidden=(n===0);
try{if(done.length)localStorage.setItem(key,JSON.stringify(done));else localStorage.removeItem(key)}catch(e){}}
lis.forEach(function(li,idx){var num=idx+1;var lab=document.createElement("label");lab.className="st-ck";lab.title="Mark step "+num+" as done";
var cb=document.createElement("input");cb.type="checkbox";cb.className="st-in";cb.checked=!!saved[idx];cb.setAttribute("aria-label","Mark step "+num+" done");
var box=document.createElement("span");box.className="st-box";box.setAttribute("aria-hidden","true");
box.innerHTML='<span class="st-num">'+num+'</span><svg class="st-chk" viewBox="0 0 20 20"><path d="M5 10.5l3.2 3.2L15 6.8"/></svg>';
lab.appendChild(cb);lab.appendChild(box);li.insertBefore(lab,li.firstChild);boxes.push(cb);
cb.addEventListener("change",sync)});
rst.addEventListener("click",function(){boxes.forEach(function(cb){cb.checked=false});sync()});
sync()})}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init()})();

/* UX Pack 2: Theme switcher (System / Dark / Light) */
(function(){
  var KEY="tr:theme",MODES=["system","dark","light"],LABELS={system:"System",dark:"Dark",light:"Light"};
  var mq=window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)"):null;
  function getMode(){try{var s=localStorage.getItem(KEY);if(s==="light"||s==="dark"||s==="system")return s}catch(e){}return "system"}
  function apply(mode){
    var dark=mode==="dark"||(mode==="system"&&mq&&mq.matches);
    var root=document.documentElement;
    root.setAttribute("data-theme",dark?"dark":"light");
    root.setAttribute("data-theme-mode",mode);
    var tc=document.querySelector('meta[name="theme-color"]');
    if(tc)tc.setAttribute("content",dark?"#0b1120":"#0f2f6b");
    var next=MODES[(MODES.indexOf(mode)+1)%MODES.length];
    document.querySelectorAll("[data-theme-toggle]").forEach(function(btn){
      btn.setAttribute("aria-label","Theme: "+LABELS[mode]+". Switch to "+LABELS[next]);
      btn.setAttribute("title","Theme: "+LABELS[mode]+" (click for "+LABELS[next]+")");
    });
  }
  function init(){
    apply(getMode());
    document.querySelectorAll("[data-theme-toggle]").forEach(function(btn){
      btn.addEventListener("click",function(){
        var cur=getMode(),next=MODES[(MODES.indexOf(cur)+1)%MODES.length];
        try{if(next==="system")localStorage.removeItem(KEY);else localStorage.setItem(KEY,next)}catch(e){}
        apply(next);
      });
    });
    if(mq){
      var onChange=function(){if(getMode()==="system")apply("system")};
      if(mq.addEventListener)mq.addEventListener("change",onChange);
      else if(mq.addListener)mq.addListener(onChange);
    }
    window.addEventListener("storage",function(ev){if(ev.key===KEY)apply(getMode())});
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();

/* UX Pack 2: Bookmarks / Favorites (localStorage tr:bookmarks) + /saved.html view */
(function(){
  var KEY="tr:bookmarks";
  function load(){
    try{
      var raw=localStorage.getItem(KEY);
      if(!raw)return[];
      var arr=JSON.parse(raw);
      return Array.isArray(arr)?arr.filter(function(x){return x&&typeof x.url==="string"&&typeof x.title==="string"}):[];
    }catch(e){return[]}
  }
  function save(arr){
    try{
      if(arr.length)localStorage.setItem(KEY,JSON.stringify(arr));
      else localStorage.removeItem(KEY);
    }catch(e){}
  }
  function hasUrl(arr,url){return arr.some(function(x){return x.url===url})}
  function fmtSaved(iso){
    if(!iso)return"";
    try{
      var d=new Date(iso);
      if(isNaN(d.getTime()))return"";
      return d.toLocaleDateString("en-GB",{day:"numeric",month:"short",year:"numeric"});
    }catch(e){return""}
  }
  var activeFilter="";
  function syncNav(arr){
    var n=arr.length;
    document.querySelectorAll("[data-bm-count]").forEach(function(el){
      el.textContent=String(n);
      el.hidden=n===0;
    });
    document.querySelectorAll("[data-bm-nav]").forEach(function(a){
      a.setAttribute("aria-label",n?("Saved articles ("+n+")"):"Saved articles");
      a.classList.toggle("has-bm",n>0);
    });
  }
  function syncButtons(arr){
    document.querySelectorAll("[data-bm-btn]").forEach(function(btn){
      var u=btn.getAttribute("data-bm-url");
      var on=hasUrl(arr,u);
      btn.setAttribute("aria-pressed",on?"true":"false");
      btn.classList.toggle("is-saved",on);
      var lbl=btn.querySelector(".bm-lbl");
      if(lbl)lbl.textContent=on?"Saved":"Save";
      btn.setAttribute("title",on?"Remove from Saved":"Save article for later");
    });
  }
  function renderSaved(arr){
    var app=document.querySelector("[data-bm-app]");
    if(!app)return;
    var rel=app.getAttribute("data-rel")||"";
    var sum=app.querySelector("[data-bm-summary]");
    var clr=app.querySelector("[data-bm-clear]");
    var cnf=app.querySelector("[data-bm-confirm]");
    var flt=app.querySelector("[data-bm-filters]");
    var list=app.querySelector("[data-bm-list]");
    var emp=app.querySelector("[data-bm-empty]");
    if(cnf)cnf.hidden=true;
    if(!arr.length){
      if(sum)sum.textContent="0 saved articles";
      if(clr)clr.hidden=true;
      if(flt)flt.hidden=true;
      if(list)list.innerHTML="";
      if(emp)emp.hidden=false;
      activeFilter="";
      return;
    }
    if(emp)emp.hidden=true;
    if(clr)clr.hidden=false;
    var sorted=arr.slice().sort(function(a,b){return String(b.savedAt||"").localeCompare(String(a.savedAt||""))});
    var types={};
    sorted.forEach(function(x){var t=x.type||"Article";types[t]=(types[t]||0)+1});
    var typeKeys=Object.keys(types).sort();
    if(activeFilter&&!types[activeFilter])activeFilter="";
    if(flt){
      if(typeKeys.length>1){
        flt.hidden=false;
        flt.innerHTML="";
        var mkChip=function(val,label,count){
          var b=document.createElement("button");
          b.type="button";
          b.className="chip"+(activeFilter===val?" on":"");
          b.setAttribute("aria-pressed",activeFilter===val?"true":"false");
          b.setAttribute("data-bm-f",val);
          b.textContent=label+" ";
          var sp=document.createElement("span");
          sp.textContent=String(count);
          b.appendChild(sp);
          flt.appendChild(b);
        };
        mkChip("","All",sorted.length);
        typeKeys.forEach(function(t){mkChip(t,t,types[t])});
      }else{
        flt.hidden=true;
        flt.innerHTML="";
      }
    }
    var shown=activeFilter?sorted.filter(function(x){return (x.type||"Article")===activeFilter}):sorted;
    if(sum){
      sum.textContent=shown.length+" saved "+(shown.length===1?"article":"articles")+(activeFilter?(" in "+activeFilter):"");
    }
    if(list){
      list.innerHTML="";
      shown.forEach(function(item){
        var li=document.createElement("li");
        li.className="bm-item";
        var card=document.createElement("article");
        card.className="bm-card";
        var meta=document.createElement("p");
        meta.className="bm-meta";
        var tb=document.createElement("span");
        tb.className="bm-type";
        tb.textContent=item.type||"Article";
        meta.appendChild(tb);
        if(item.category&&item.category!==item.type){
          var cb=document.createElement("span");
          cb.className="bm-cat";
          cb.textContent=item.category;
          meta.appendChild(cb);
        }
        var dt=fmtSaved(item.savedAt);
        if(dt){
          var tm=document.createElement("time");
          tm.setAttribute("datetime",item.savedAt);
          tm.textContent="Saved "+dt;
          meta.appendChild(tm);
        }
        var h=document.createElement("h2");
        h.className="bm-title";
        var a=document.createElement("a");
        a.href=rel+item.url.replace(/^\//,"");
        a.textContent=item.title;
        h.appendChild(a);
        var acts=document.createElement("div");
        acts.className="bm-acts";
        var openA=document.createElement("a");
        openA.className="bm-open";
        openA.href=a.href;
        openA.textContent="Open →";
        var rm=document.createElement("button");
        rm.type="button";
        rm.className="bm-rm";
        rm.setAttribute("data-bm-rm",item.url);
        rm.setAttribute("aria-label","Remove "+item.title+" from saved");
        rm.textContent="Remove";
        acts.appendChild(openA);
        acts.appendChild(rm);
        card.appendChild(meta);
        card.appendChild(h);
        card.appendChild(acts);
        li.appendChild(card);
        list.appendChild(li);
      });
    }
  }
  function syncAll(){
    var arr=load();
    syncNav(arr);
    syncButtons(arr);
    renderSaved(arr);
  }
  function init(){
    syncAll();
    document.addEventListener("click",function(ev){
      var btn=ev.target.closest("[data-bm-btn]");
      if(btn){
        var url=btn.getAttribute("data-bm-url");
        if(!url)return;
        var arr=load();
        if(hasUrl(arr,url)){
          arr=arr.filter(function(x){return x.url!==url});
        }else{
          arr.unshift({
            url:url,
            title:btn.getAttribute("data-bm-title")||document.title.split(" | ")[0],
            category:btn.getAttribute("data-bm-cat")||"",
            type:btn.getAttribute("data-bm-type")||"Article",
            savedAt:new Date().toISOString()
          });
        }
        save(arr);
        syncAll();
        return;
      }
      var rm=ev.target.closest("[data-bm-rm]");
      if(rm){
        var u=rm.getAttribute("data-bm-rm");
        save(load().filter(function(x){return x.url!==u}));
        syncAll();
        return;
      }
      var fb=ev.target.closest("[data-bm-f]");
      if(fb){
        activeFilter=fb.getAttribute("data-bm-f")||"";
        renderSaved(load());
        return;
      }
      if(ev.target.closest("[data-bm-clear]")){
        var app=document.querySelector("[data-bm-app]");
        if(app){
          var c=app.querySelector("[data-bm-confirm]");
          var b=app.querySelector("[data-bm-clear]");
          if(c&&b){b.hidden=true;c.hidden=false;}
        }
        return;
      }
      if(ev.target.closest("[data-bm-clear-no]")){
        var app2=document.querySelector("[data-bm-app]");
        if(app2){
          var c2=app2.querySelector("[data-bm-confirm]");
          var b2=app2.querySelector("[data-bm-clear]");
          if(c2&&b2){c2.hidden=true;b2.hidden=false;}
        }
        return;
      }
      if(ev.target.closest("[data-bm-clear-yes]")){
        save([]);
        activeFilter="";
        syncAll();
      }
    });
    window.addEventListener("storage",function(ev){if(ev.key===KEY)syncAll()});
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();

/* Christmas theme toggle (draft 2026-12-24): header button, visible only 24-26 December (html[data-xmas-season]).
   Choice is stored per year in localStorage "tr:xmas:<year>" so it never carries over to next year. */
(function(){
  function now(){return new Date()}
  function season(d){return d.getMonth()===11&&d.getDate()>=24&&d.getDate()<=26}
  function key(d){return "tr:xmas:"+d.getFullYear()}
  function pref(d){try{return localStorage.getItem(key(d))}catch(e){return null}}
  function isOn(){var d=now();return season(d)&&pref(d)!=="off"}
  function apply(){
    var d=now(),root=document.documentElement,on=isOn();
    if(season(d))root.setAttribute("data-xmas-season","1");else root.removeAttribute("data-xmas-season");
    root.setAttribute("data-christmas",on?"on":"off");
    document.querySelectorAll("[data-xmas-toggle]").forEach(function(btn){
      btn.setAttribute("aria-pressed",on?"true":"false");
      btn.setAttribute("aria-label",on?"Christmas theme: on. Turn off":"Christmas theme: off. Turn on");
      btn.setAttribute("title",on?"Christmas theme: on (click to turn off)":"Christmas theme: off (click to turn on)");
    });
  }
  function init(){
    apply();
    document.querySelectorAll("[data-xmas-toggle]").forEach(function(btn){
      btn.addEventListener("click",function(){
        var d=now();if(!season(d))return;
        var next=isOn()?"off":"on";
        try{localStorage.setItem(key(d),next)}catch(e){}
        apply();
      });
    });
    window.addEventListener("storage",function(ev){if(!ev.key||ev.key.indexOf("tr:xmas:")===0)apply()});
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();

/* Hub pages (/guides/, /recipes/, /tools/): shared topic-cluster filter (draft/hub-cluster-filters).
   Chips carry data-hub-topic; items carry data-hub-clusters. Supports ?topic= and #topic= for shared views.
   Uses data-hub-hide (not [hidden]) so the older level/category filters on the same page keep working alongside. */
(function () {
  var box = document.querySelector("[data-hub-filter]");
  if (!box) return;
  var chips = Array.prototype.slice.call(box.querySelectorAll("button[data-hub-topic]"));
  var items = Array.prototype.slice.call(document.querySelectorAll("[data-hub-item]"));
  var count = box.querySelector("[data-hub-count]");
  var noun = box.getAttribute("data-hub-noun") || "items";
  var groups = Array.prototype.slice.call(document.querySelectorAll("main section"));
  function valid(t) { return chips.some(function (c) { return c.getAttribute("data-hub-topic") === t; }); }
  function fromUrl() {
    var q = new URLSearchParams(location.search).get("topic");
    var h = /^#topic=([a-z0-9-]+)$/.exec(location.hash);
    var t = q || (h && h[1]) || "all";
    return valid(t) ? t : "all";
  }
  function label(t) {
    var c = chips.filter(function (x) { return x.getAttribute("data-hub-topic") === t; })[0];
    return c ? c.firstChild.textContent.trim() : t;
  }
  function apply(t) {
    chips.forEach(function (c) {
      var on = c.getAttribute("data-hub-topic") === t;
      c.classList.toggle("on", on);
      c.setAttribute("aria-pressed", on ? "true" : "false");
    });
    var keys = {};
    items.forEach(function (el) {
      var cl = (el.getAttribute("data-hub-clusters") || "").split(/\s+/);
      var show = t === "all" || cl.indexOf(t) >= 0;
      if (show) el.removeAttribute("data-hub-hide"); else el.setAttribute("data-hub-hide", "");
      if (show) keys[el.getAttribute("data-hub-key")] = 1;
    });
    groups.forEach(function (s) {
      var own = s.querySelectorAll("[data-hub-item]");
      if (!own.length) return;
      var any = Array.prototype.some.call(own, function (el) { return !el.hasAttribute("data-hub-hide"); });
      if (any) s.removeAttribute("data-hub-hide"); else s.setAttribute("data-hub-hide", "");
    });
    var n = Object.keys(keys).length;
    if (count) count.textContent = t === "all" ? "Showing all " + n + " " + noun : "Showing " + n + " " + noun + " in " + label(t);
  }
  function setUrl(t) {
    try {
      var u = new URL(location.href);
      if (t === "all") u.searchParams.delete("topic"); else u.searchParams.set("topic", t);
      if (/^#topic=/.test(u.hash)) u.hash = "";
      history.replaceState(null, "", u.pathname + u.search + u.hash);
    } catch (e) {}
  }
  box.addEventListener("click", function (ev) {
    var b = ev.target.closest("button[data-hub-topic]");
    if (!b) return;
    var t = b.getAttribute("data-hub-topic");
    apply(t);
    setUrl(t);
  });
  window.addEventListener("popstate", function () { apply(fromUrl()); });
  window.addEventListener("hashchange", function () { if (/^#topic=/.test(location.hash)) apply(fromUrl()); });
  apply(fromUrl());
})();
